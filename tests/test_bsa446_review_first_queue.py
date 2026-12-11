"""Adversarial, filesystem-isolated tests for BSA446 review-first queue."""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

from app_generator.runtime.v3_noncodex_browser_science_worker import (
    SourceBoundJob,
)
from app_generator.validation import bsa446_review_first_queue as review
from app_generator.validation.full_semantic_proof_queue import _digest as package_digest


def digest(data):
    return sha256(data).hexdigest()


class ReviewFirstQueueTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.state = root / "state"
        self.state.mkdir()
        self.source = root / "source.pdf"
        self.candidate = root / "candidate.json"
        self.source.write_bytes(b"Original instructor source mock (fixture only)")
        self.candidate.write_text(json.dumps({
            "activities": [{"id": "act-int-01-test",
                            "prompt": {"en": "momentum vector",
                                       "ms": "momentum vektor",
                                       "zh": "动量矢量"}}]},
            ensure_ascii=False), encoding="utf8")
        self.source_sha = digest(self.source.read_bytes())
        self.candidate_sha = digest(self.candidate.read_bytes())
        self.task_id = "a" * 64
        self.old_head = "b" * 40
        self.main_head = "c" * 40
        self.row = {
            "taskId": self.task_id,
            "activityId": "act-int-01-test",
            "surfacePath": "prompt",
            "surfaceSha256": "d" * 64,
            "kind": "COMPLETE_SCIENTIFIC_MEANING",
        }
        self.queue = {
            "status": "BSA411_VERIFIED_SIGNED_EXCLUSION_PENDING_SCIENCE_PROOF",
            "sourceSha256": self.source_sha,
            "frozenPackageSha256": package_digest(
                json.loads(self.candidate.read_text(encoding="utf8"))),
            "independentScienceProofStillRequired": True,
            "newAcademicAdmissions": 0,
            "academicAcceptanceAdvanced": False,
            "signedAcademicCount": 106,
            "pendingAcademicCount": 323,
            "eligibleTasks": [self.row],
            "firstEligible": [self.row],
            "eligibleNotYetIndependentlyProven": 1,
            "quarantinedCount": 322,
        }
        self.job = SourceBoundJob(
            task_id=self.task_id,
            base_head=self.old_head,
            source_sha=self.source_sha, candidate_sha=self.candidate_sha,
            signed_count=106,
            activity_id=self.row["activityId"],
            kind=self.row["kind"],
            surface_path=self.row["surfacePath"],
            surface_sha=self.row["surfaceSha256"],
        )
        self.model_sha = "f" * 64
        self.receipt = {
            "jobIdentity": self.job.identity,
            "job": self.job.as_dict(),
            "status": "PROPOSAL_QUARANTINED",
            "replyConfirmed": True,
            "modelReplySha256": self.model_sha,
        }
        self.code = "# original instructor PDF has not been supplied\nLANG='?????????'\n"
        self.test_code = "def test_one():\n    assert 1 + 1 == 2\n"
        self.quarantine = {
            "status": "QUARANTINED_UNTRUSTED_CODE",
            "jobIdentity": self.job.identity,
            "job": self.job.as_dict(),
            "modelReplySha256": self.model_sha,
            "scientificAcceptanceAdvanced": False,
            "publicationAuthorized": False,
            "files": [
                {"path": "app_generator/validation/bsa415_fixture.py",
                 "content": self.code, "sha256": digest(self.code.encode())},
                {"path": "tests/test_bsa415_fixture.py",
                 "content": self.test_code,
                 "sha256": digest(self.test_code.encode())},
            ],
        }
        self.save()

    def save(self):
        (self.state / ("attempt-" + self.job.identity + ".json")).write_text(
            json.dumps(self.receipt), encoding="utf8")
        (self.state / ("quarantine-" + self.job.identity + ".json")).write_text(
            json.dumps(self.quarantine), encoding="utf8")

    def scan(self):
        return review.inspect_review_backlog(
            queue=self.queue, state=self.state,
            source_pdf=self.source, candidate_path=self.candidate,
            main_head=self.main_head,
            expected_candidate_sha=self.candidate_sha)

    def test_detects_read_only_review_first_and_encoding_error(self):
        result = self.scan()
        self.assertEqual(result["reviewPending"], 1)
        self.assertEqual(result["verifiedScientificAcceptedBefore"], 106)
        self.assertEqual(result["newAcademicAdmissions"], 0)
        self.assertFalse(result["rawModelCodeExecuted"])
        self.assertFalse(result["automaticGithubMerge"])
        packet = result["reviewPackets"][0]
        self.assertEqual(packet["originalSendHead"], self.old_head)
        self.assertEqual(
            packet["scientificReviewDisposition"],
            "NEEDS_SOURCE_OR_ENCODING_REMEDIATION")
        self.assertIn(
            {"code": "MODEL_SOURCE_ENCODING_REVIEW_REQUIRED"},
            packet["warnings"])
        self.assertIn(
            {"code": "MODEL_ORIGINAL_PDF_NOT_INSPECTED"}, packet["warnings"])

    def test_different_main_does_not_replay_model_send(self):
        self.main_head = "e" * 40
        self.assertEqual(self.scan()["reviewPending"], 1)
        self.assertEqual(self.scan()["reviewPackets"][0]["originalSendHead"],
                         self.old_head)

    def test_unconfirmed_send_is_not_assigned_to_scientific_reviewer(self):
        self.receipt["status"] = "SEND_OUTCOME_UNCERTAIN"
        self.receipt["replyConfirmed"] = False
        self.save()
        report = self.scan()
        self.assertEqual(report["reviewPending"], 0)
        self.assertEqual(report["ambiguousSendCount"], 1)

    def test_raw_code_not_executed_even_if_adversarial(self):
        # Top-level side effects would explode if anyone executed the code.
        self.code = "raise RuntimeError('MUST NEVER EXECUTE MODEL CODE')\n"
        self.quarantine["files"][0]["content"] = self.code
        self.quarantine["files"][0]["sha256"] = digest(self.code.encode())
        self.save()
        self.assertEqual(
            self.scan()["reviewPackets"][0]["scientificReviewDisposition"],
            "READY_FOR_EXTERNAL_INDEPENDENT_REVIEW")

    def test_failed_sha_for_original_pdf_never_passes(self):
        self.source.write_bytes(b"tampered")
        with self.assertRaisesRegex(
                review.ReviewQueueHold,
                "BSA446_ORIGINAL_SOURCE_OR_CANDIDATE_HASH_MISMATCH"):
            self.scan()

    def test_failed_sha_for_frozen_candidate_never_passes(self):
        self.candidate.write_text('{"activities":[]}', encoding="utf8")
        with self.assertRaisesRegex(
                review.ReviewQueueHold,
                "BSA446_ORIGINAL_SOURCE_OR_CANDIDATE_HASH_MISMATCH"):
            self.scan()

    def test_altered_original_task_source_rejected(self):
        self.receipt["job"]["surfaceSha256"] = "9" * 64
        self.save()
        with self.assertRaises(review.ReviewQueueHold):
            self.scan()

    def test_changed_model_file_rejected(self):
        self.quarantine["files"][0]["content"] += "\npass\n"
        self.save()
        with self.assertRaisesRegex(review.ReviewQueueHold,
                                    "BSA446_QUARANTINE_FILE_DIGEST_OR_SIZE"):
            self.scan()

    def test_forged_quarantine_model_reply_rejected(self):
        self.quarantine["modelReplySha256"] = "9" * 64
        self.save()
        with self.assertRaisesRegex(
                review.ReviewQueueHold,
                "BSA446_QUARANTINE_ORIGINAL_RECEIPT_MISMATCH"):
            self.scan()

    def test_missing_quarantine_blocks(self):
        (self.state / (
            "quarantine-" + self.job.identity + ".json")).unlink()
        with self.assertRaises(review.ReviewQueueHold):
            self.scan()

    def test_bad_original_candidate_surface_blocks(self):
        self.row["activityId"] = "act-missing"
        self.queue["firstEligible"] = [self.row]
        with self.assertRaises(review.ReviewQueueHold):
            self.scan()

    def test_current_head_and_previous_send_are_distinct(self):
        self.assertNotEqual(self.main_head, self.old_head)
        self.assertEqual(self.scan()["reviewPending"], 1)

    def test_python_syntax_error_never_ready(self):
        self.quarantine["files"][0]["content"] = "def broken(:\n"
        self.quarantine["files"][0]["sha256"] = digest(
            self.quarantine["files"][0]["content"].encode())
        self.save()
        with self.assertRaisesRegex(
                review.ReviewQueueHold, "BSA446_QUARANTINE_SYNTAX_INVALID"):
            self.scan()

    def test_more_than_five_hundred_history_records_fails_closed(self):
        for i in range(501):
            (self.state / ("attempt-" + f"{i:064x}" + ".json")).write_text(
                "{}", encoding="utf8")
        with self.assertRaisesRegex(
                review.ReviewQueueHold,
                "BSA446_UNBOUNDED_PRIOR_MODEL_ATTEMPTS"):
            self.scan()


class NormalPathReviewGateTest(unittest.TestCase):
    def gate(self, review_record):
        from scripts.bosla_bsa400_continuation_supervisor import (
            _review_first_requires_external_completion)
        return _review_first_requires_external_completion(review_record)

    def test_current_review_backlog_prevents_new_model_worker(self):
        self.assertTrue(self.gate({"reviewFirst": {
            "status": review.STATUS, "reviewPending": 91,
            "newAcademicAdmissions": 0, "publicationAuthorized": False}}))

    def test_empty_independently_verified_queue_allows_existing_dispatch(self):
        self.assertFalse(self.gate({"reviewFirst": {
            "status": review.STATUS, "reviewPending": 0,
            "newAcademicAdmissions": 0, "publicationAuthorized": False}}))

    def test_unverified_review_precheck_never_allows_new_send(self):
        self.assertTrue(self.gate({"reviewFirst": {
            "status": "BSA446_REVIEW_INVENTORY_PRECHECK_UNCONFIRMED",
            "newAcademicAdmissions": 0, "publicationAuthorized": False}}))

    def test_no_audit_in_old_synthetic_controller_is_back_compatible(self):
        self.assertFalse(self.gate({"scientificAccepted": 106}))

    def test_refuses_any_science_signing_from_review_inventory(self):
        from scripts.bosla_bsa400_continuation_supervisor import Hold
        with self.assertRaises(Hold):
            self.gate({"reviewFirst": {
                "status": review.STATUS, "reviewPending": 1,
                "newAcademicAdmissions": 1, "publicationAuthorized": False}})

    def test_refuses_invalid_review_queue_count(self):
        from scripts.bosla_bsa400_continuation_supervisor import Hold
        for value in (-1, True, "91", 430):
            with self.subTest(value=value), self.assertRaises(Hold):
                self.gate({"reviewFirst": {
                    "status": review.STATUS, "reviewPending": value,
                    "newAcademicAdmissions": 0,
                    "publicationAuthorized": False}})


class ScheduledControllerIntegrationTest(unittest.TestCase):
    def test_review_backlog_reaches_real_main_gate_without_broker_spawn(self):
        """No synthetic HMAC signed by the test; all privileged APIs mocked."""
        from unittest.mock import patch
        from scripts import bosla_bsa400_continuation_supervisor as controller
        from scripts import bosla_bsa443_reviewed_integration_broker as integration
        from scripts import bosla_bsa444_general_reviewed_integration as standing
        from scripts import bosla_bsa431_existing_task_author_broker as broker
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp)
            audit = {
                "currentMainSha": "a" * 40,
                "completedUtc": "2026-12-11T00:00:00+00:00",
                "scientificAccepted": 106,
                "scienceEvidence": {"independentlyAccepted": 106},
                "newAcademicAdmissions": 0,
                "publicationAuthorized": False,
                "reviewFirst": {
                    "status": review.STATUS,
                    "reviewPending": 91,
                    "newAcademicAdmissions": 0,
                    "publicationAuthorized": False,
                },
            }
            controller._write(state / "last-completed.json", audit)
            with (patch.object(controller, "STATE_DIR", state),
                  patch.object(controller, "run_once", return_value=dict(audit)),
                  patch.object(standing, "recover_pending",
                               return_value={"status": "NO_PENDING_MERGE"}),
                  patch.object(integration, "recover_prior_merge",
                               return_value={"status": "NO_PENDING_MERGE"}),
                  patch.object(integration, "reconcile",
                               return_value={"status":
                                    "BSA443_ALL_EXACT_REPAIRS_ALREADY_INTEGRATED"}),
                  patch.object(standing, "reconcile",
                               return_value={"status":
                                    "BSA444_NO_INDEPENDENTLY_APPROVED_ELIGIBLE_CODE_PR"}),
                  patch.object(broker, "reconcile") as spawn):
                self.assertEqual(controller.main(["--once"]), 3)
                spawn.assert_not_called()
            recorded = controller._read(state / "last-completed.json")
            self.assertEqual(recorded["scientificAccepted"], 106)
            self.assertEqual(recorded["newAcademicAdmissions"], 0)
            self.assertTrue(recorded["reviewFirst"]["newCreativeWorkerLaunchDeferred"])


if __name__ == "__main__":
    unittest.main()
