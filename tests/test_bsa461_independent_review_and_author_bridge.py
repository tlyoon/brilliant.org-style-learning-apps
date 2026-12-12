"""BSA461 fault-injection: true source-bound external-review preparation, NO fake reviewer."""
from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from app_generator.validation.bsa450_detached_review_admission import admission_subject
from scripts import bosla_bsa461_independent_review_and_author_bridge as bridge

MAIN = "b" * 40
SCIENCE = 106


def actual_shape():
    task = bridge.original.TASK_ID
    return {
        "currentMainSha": MAIN,
        "scientificAccepted": 106, "newAcademicAdmissions": 0,
        "publicationAuthorized": False,
        "scienceEvidence": {
            "independentlyAccepted": 106,
            "newAcademicAdmissions": 0,
            "publicationAuthorized": False,
        },
        "reviewFirst": {"reviewPending": 91},
        "completionFirst": {
            "status": "BSA447_REVIEW_REQUIRED_SOURCE_PROOF_IS_REAL",
            "taskId": task,
            "sourceEvidenceSha256": bridge.original.EXPECTED_SOURCE_PROOF,
        },
        "scientificReviewConsumer": {
            "status": "BSA459_INDEPENDENT_REVIEWER_NOT_PROVISIONED",
            "canonicalTaskId": task, "newAcademicAdmissions": 0,
            "studentPublicationAuthorized": False,
        },
    }


class AuthoritativeReviewRequestTests(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.temp = Path(t.name)
        self.private = self.temp / "private"
        self.source = self.temp / "original.pdf"
        self.candidate = self.temp / "candidate.json"
        self.state = self.temp / "state"
        self.owner = self.temp / "owner"
        self.owner.mkdir()
        self.source.write_bytes(b"source-fixture-not-a-real-textbook")
        self.candidate.write_bytes(b"candidate-fixture")
        self.root = Path(__file__).resolve().parents[1]
        self.controller = actual_shape()
        self.subject_calls = 0
        self.roster = {"ownerProvisioned": False}

    def subject(self, *, source_pdf, candidate, private, reviewed_code_head):
        self.subject_calls += 1
        return admission_subject(
            source_sha=bridge.original.SOURCE_SHA,
            candidate_sha=bridge.original.CANDIDATE_SHA,
            task_id=bridge.original.TASK_ID,
            evidence_sha=bridge.original.EXPECTED_SOURCE_PROOF,
            source_passage_sha="a"*64, signed_before=106,
            reviewed_code_head=reviewed_code_head)

    def evaluate(self):
        # Test fixtures simulate only deterministic data; production
        # must reopen actual Serway PDF and A106 in BSA451.
        with (patch.object(bridge.consumer, "reviewed_trust",
                           return_value=self.roster),
              patch.object(bridge, "file_sha", side_effect=self.fake_sha)):
            return bridge.reconcile(
                root=self.root, state_dir=self.state,
                owner_state=self.owner, controller=self.controller,
                source_pdf=self.source, candidate=self.candidate,
                private=self.private, current_main_sha=self.controller["currentMainSha"],
                subject_provider=self.subject)

    def fake_sha(self, path):
        if path == self.source:
            return bridge.original.SOURCE_SHA
        if path == self.candidate:
            return bridge.original.CANDIDATE_SHA
        # Private immutable packet must be hashed for real.
        return __import__("hashlib").sha256(path.read_bytes()).hexdigest()

    def test_source_bound_review_request_created_once_then_reused(self):
        first = self.evaluate()
        self.assertEqual(first["status"],
                         "BSA461_EXACT_SOURCE_EXTERNAL_REVIEW_REQUEST_READY")
        self.assertTrue(first["newRequestCreated"])
        self.assertFalse(first["genuineReviewerProvisioned"])
        self.assertFalse(first["newCodeDevelopmentWorkerStarted"])
        self.assertEqual(self.subject_calls, 1)
        path = Path(first["privateRequestPath"])
        self.assertTrue(path.is_file())
        first_mtime = path.stat().st_mtime_ns
        second = self.evaluate()
        self.assertEqual(first["privateRequestSha256"],
                         second["privateRequestSha256"])
        self.assertFalse(second["newRequestCreated"])
        self.assertTrue(second["sameRequestNotReplayed"])
        self.assertEqual(self.subject_calls, 1)
        self.assertEqual(path.stat().st_mtime_ns, first_mtime)
        self.assertEqual(len(list(self.state.glob("review-request-*.json"))), 1)

    def test_private_packet_does_not_claim_reviewer_or_contain_source_text(self):
        result = self.evaluate()
        payload = json.loads(Path(result["privateRequestPath"]).read_text())
        self.assertEqual(payload["subject"]["signedBefore"], 106)
        self.assertEqual(payload["subject"]["signedAfterRequested"], 107)
        self.assertEqual(payload["subject"]["reviewedCodeHead"], MAIN)
        self.assertFalse(payload["externalReviewerPublicKeyOwnerApproved"])
        self.assertFalse(payload["modelOrReviewerApprovalClaimed"])
        self.assertFalse(payload["privateKeyOrAccessTokenIncluded"])
        self.assertFalse(payload["sourceTextOrPdfIncluded"])
        self.assertFalse(payload["studentPublicationAuthorized"])
        self.assertEqual(payload["newAcademicAdmissions"], 0)

    def test_tampered_stored_review_request_fails_closed(self):
        packet = Path(self.evaluate()["privateRequestPath"])
        packet.write_text('{"approved":true}', encoding="utf8")
        with self.assertRaises(bridge.ProvisionHold):
            self.evaluate()

    def test_original_source_or_candidate_hash_changed_is_held(self):
        with patch.object(bridge.consumer, "reviewed_trust",
                          return_value=self.roster):
            with self.assertRaisesRegex(bridge.ProvisionHold, "SOURCE_OR_FROZEN"):
                bridge.reconcile(
                    root=self.root, state_dir=self.state, owner_state=self.owner,
                    controller=self.controller, source_pdf=self.source,
                    candidate=self.candidate, private=self.private,
                    current_main_sha=MAIN, subject_provider=self.subject)

    def test_falsified_107_or_counter_is_not_bootstrapped(self):
        for invalid in (105, 107, True, "106"):
            with self.subTest(invalid=invalid):
                self.controller["scientificAccepted"] = invalid
                with self.assertRaisesRegex(bridge.ProvisionHold, "PREDECESSOR"):
                    self.evaluate()

    def test_spoofed_source_bound_task_is_rejected(self):
        self.controller["completionFirst"]["taskId"] = "c"*64
        with self.assertRaisesRegex(bridge.ProvisionHold, "REVIEW_QUEUE"):
            self.evaluate()

    def test_model_self_review_flag_does_not_substitute_for_bsa459(self):
        self.controller["scientificReviewConsumer"]["status"] = "MODEL_SAYS_PASS"
        with self.assertRaisesRegex(bridge.ProvisionHold, "REVIEW_QUEUE"):
            self.evaluate()

    def test_invalid_source_passage_proof_is_held(self):
        def corrupt(**kwargs):
            item = self.subject(**kwargs)
            item["originalPdfPassageSha256"] = "invalid"
            return item
        with (patch.object(bridge.consumer, "reviewed_trust",
                           return_value=self.roster),
              patch.object(bridge, "file_sha", side_effect=self.fake_sha)):
            with self.assertRaisesRegex(bridge.ProvisionHold, "SOURCE_SUBJECT"):
                bridge.reconcile(
                    root=self.root, state_dir=self.state, owner_state=self.owner,
                    controller=self.controller, source_pdf=self.source,
                    candidate=self.candidate, private=self.private,
                    current_main_sha=MAIN, subject_provider=corrupt)

    def test_reviewer_roster_and_consumer_status_must_agree(self):
        self.roster["ownerProvisioned"] = True
        with self.assertRaisesRegex(bridge.ProvisionHold, "CONTRADICT"):
            self.evaluate()

    def test_separate_reviewer_signed_receipt_missing_does_not_send(self):
        self.controller["scientificReviewConsumer"]["status"] = (
            "BSA459_AUTHENTIC_REVIEWER_EVIDENCE_NOT_RECEIVED")
        self.roster["ownerProvisioned"] = True
        out = self.evaluate()
        self.assertEqual(out["status"], "BSA461_AWAITING_INDEPENDENT_SIGNED_REVIEW")
        self.assertFalse(out["newCodeDevelopmentWorkerStarted"])
        self.assertFalse(self.state.exists())

    def test_genuine_review_status_only_routes_to_distinct_owner_signer(self):
        self.controller["scientificReviewConsumer"]["status"] = (
            "BSA459_AUTHENTIC_SCIENCE_REVIEW_READY_FOR_SEPARATE_SIGN_ONCE")
        self.roster.update({
            "ownerProvisioned": True,
            "sourceProducerId": bridge.consumer.PRODUCER,
            "sourceSha256": bridge.original.SOURCE_SHA,
            "candidateSha256": bridge.original.CANDIDATE_SHA,
            "separatePrivateSignerRequired": True,
            "reviewedCodeHead": MAIN,
            "scienceReviewerPublicKeys": {"external-reviewer": "3" * 64},
        })
        self.controller["scientificReviewConsumer"].update({
            "externalScienceReviewAuthenticated": True,
            "verifiedExternalActorId": "external-reviewer",
            "verifiedScientificAcceptedBefore": 106,
            "authenticatedReviewEvidenceSha256": "4" * 64,
        })
        out = self.evaluate()
        self.assertEqual(out["automaticAuthorityRecovery"]["status"],
                         "BSA463_AUTHENTIC_REVIEW_PRIVATE_SIGNER_ACTION_PREPARED")
        self.assertFalse(out["automaticAuthorityRecovery"]["signerAutoUsedOrCreated"])
        self.assertEqual(out["status"],
                         "BSA461_AUTHENTIC_REVIEW_READY_FOR_DISTINCT_PRIVATE_SIGNER")
        self.assertEqual(out["newAcademicAdmissions"], 0)
        self.assertFalse(out["ownerSignerAutoCreated"])

    def test_protected_main_change_creates_new_exact_subject(self):
        earlier = self.evaluate()
        self.controller["currentMainSha"] = "f"*40
        later = self.evaluate()
        self.assertTrue(later["newRequestCreated"])
        self.assertNotEqual(earlier["privateRequestSha256"],
                            later["privateRequestSha256"])
        self.assertEqual(self.subject_calls, 2)

    def test_duplicate_private_request_symlink_blocks(self):
        try:
            self.state.symlink_to(self.owner, target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest("Windows symlinks restricted")
        with self.assertRaisesRegex(bridge.ProvisionHold, "UNSAFE_PRIVATE_STATE"):
            self.evaluate()

    def test_code_worker_old_pid_and_expired_main_do_not_count(self):
        branch = self.owner / "BoslaBSA431"
        branch.mkdir()
        (branch / "last.json").write_text(json.dumps({
            "currentMain": "f"*40, "existingPid": 98765,
            "status": "BSA431_EXISTING_AUTHOR_PROCESS_VERIFIED",
            "masterAttestationExpiresUtc": "2026-12-01T01:00:00+00:00",
        }))
        result = self.evaluate()["creativeAuthorCapability"]
        self.assertEqual(result["status"], "BSA461_STALE_CODE_AUTHOR_MAIN_OR_LEASE")
        self.assertFalse(result["workerStartVerified"])

    def test_matching_worker_process_is_still_not_proof_of_safe_browser(self):
        worker = self.owner / "BoslaBSA431"
        worker.mkdir()
        (worker / "last.json").write_text(json.dumps({
            "currentMain": MAIN, "existingPid": 98765,
            "status": "BSA431_EXISTING_AUTHOR_PROCESS_VERIFIED",
            "masterAttestationExpiresUtc": "2026-12-13T01:00:00+00:00",
        }))
        info = bridge.creative_worker_capability(
            controller_main=MAIN, owner_state=self.owner,
            observed_processes=[{
                "pid": 98765, "live": True, "module": bridge._AUTHOR_MODULE}])
        self.assertIn("BROWSER_AUTH_UNVERIFIED", info["status"])
        self.assertFalse(info["workerStartVerified"])
        self.assertFalse(info["nonDisruptiveCreativeSendAllowed"])

    def test_registered_repair_460_and_reviewer_459_remain_normal_path(self):
        from scripts import bosla_bsa400_continuation_supervisor as controller
        src = Path(controller.__file__).read_text(encoding="utf8")
        self.assertIn("consumer.inspect_review_consumer(", src)
        self.assertIn("repair460.reconcile(", src)
        self.assertIn("provision.reconcile(", src)
        self.assertFalse(hasattr(bridge, "sign_owner"))
        self.assertFalse(hasattr(bridge, "create_reviewer_private_key"))

    def test_production_has_no_fake_subject_provider_override(self):
        from scripts import bosla_bsa400_continuation_supervisor as controller
        src = Path(controller.__file__).read_text(encoding="utf8")
        anchor = src[src.index("provision.reconcile("):]
        self.assertNotIn("subject_provider=", anchor[:400])

    def test_untrusted_reviewer_counts_or_student_publication_cannot_pass(self):
        self.controller["scientificReviewConsumer"]["newAcademicAdmissions"] = 1
        with self.assertRaisesRegex(bridge.ProvisionHold, "REVIEW_QUEUE"):
            self.evaluate()
        self.controller["scientificReviewConsumer"]["newAcademicAdmissions"] = 0
        self.controller["publicationAuthorized"] = True
        with self.assertRaisesRegex(bridge.ProvisionHold, "PREDECESSOR"):
            self.evaluate()


if __name__ == "__main__":
    unittest.main()
