"""BSA459 adversarial external-review-consumer and real BSA400 dispatch tests.

All test signer keys are disposable fixtures. No production key, academic
receipt, original source, browser, provider, or GitHub merge is modified.
"""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

from app_generator.validation import bsa459_external_science_review_consumer as c
from app_generator.validation.bsa450_detached_review_admission import (
    SCIENCE_ASSERTIONS, STATUSES, admission_subject, canonical_bytes,
)


class ConsumerFaultTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.root = self.base / "repo"
        (self.root / "docs").mkdir(parents=True)
        self.inbox = self.base / "inbox"
        self.inbox.mkdir()
        self.master = "c" * 64
        (self.root / "docs/universal_master_source_pin.json").write_text(
            json.dumps({"verifiedSourceSha256": self.master}), encoding="utf8")
        self.key = Ed25519PrivateKey.generate()
        self.actor = "genuine-external-reviewer-fixture"
        self.producer = c.PRODUCER
        self.head = "b" * 40
        self.main = "d" * 40
        self.trust = {
            "schemaVersion": 1, "ownerProvisioned": False,
            "sourceProducerId": c.PRODUCER,
            "sourceSha256": c.source.SOURCE_SHA,
            "candidateSha256": c.source.CANDIDATE_SHA,
            "reviewedCodeHead": None,
            "scienceReviewerPublicKeys": {},
            "separatePrivateSignerRequired": True,
        }
        self.save_trust()
        self.audit = {
            "status": "BSA446_REVIEW_BACKLOG_UNADMITTED",
            "reviewPending": 91, "newAcademicAdmissions": 0,
            "publicationAuthorized": False,
        }
        self.completion = {
            "status": "BSA447_REVIEW_REQUIRED_SOURCE_PROOF_IS_REAL",
            "taskId": c.source.TASK_ID,
            "sourceEvidenceSha256": c.source.EXPECTED_SOURCE_PROOF,
            "verifiedScientificAcceptedBefore": 106,
        }
        self.subject = admission_subject(
            source_sha=c.source.SOURCE_SHA,
            candidate_sha=c.source.CANDIDATE_SHA,
            task_id=c.source.TASK_ID,
            evidence_sha=c.source.EXPECTED_SOURCE_PROOF,
            source_passage_sha="f" * 64,
            signed_before=106, reviewed_code_head=self.head)

    def save_trust(self):
        raw = (json.dumps(self.trust, sort_keys=True, indent=2) + "\n").encode()
        (self.root / c.TRUST_FILE).write_bytes(raw)
        (self.root / c.TRUST_PIN).write_text(
            json.dumps({
                "schemaVersion": 1,
                "rosterPath": c.TRUST_FILE.as_posix(),
                "sha256": sha256(raw).hexdigest(),
                "masterSha256": self.master,
            }), encoding="utf8")

    def authorize_fixture_reviewer(self):
        self.trust["ownerProvisioned"] = True
        self.trust["reviewedCodeHead"] = self.head
        self.trust["scienceReviewerPublicKeys"] = {
            self.actor: self.key.public_key().public_bytes(
                Encoding.Raw, PublicFormat.Raw).hex()}
        self.save_trust()

    def detached(self, **changes):
        body = {
            "schemaVersion": 1, "status": STATUSES["science"],
            "role": "science", "actorId": self.actor,
            "sourceProducerId": self.producer,
            "subject": self.subject,
            "assertions": SCIENCE_ASSERTIONS,
        }
        body.update(changes)
        return {"body": body,
                "signatureHex": self.key.sign(canonical_bytes(body)).hex()}

    def save_receipt(self, receipt):
        (self.inbox / ("signed-review-" + c.source.TASK_ID + ".json")).write_text(
            json.dumps(receipt), encoding="utf8")

    def inspect(self):
        return c.inspect_review_consumer(
            root=self.root, inbox=self.inbox,
            source_pdf=self.base / "original.pdf",
            candidate=self.base / "candidate.json",
            private=self.base / "private",
            current_main_sha=self.main,
            review_first=self.audit,
            completion_first=self.completion)

    def test_real_unprovisioned_route_is_precise_not_a_missing_consumer(self):
        with patch.object(c.source, "real_a107_review_subject",
                          side_effect=AssertionError("must not fake review")):
            report = self.inspect()
        self.assertEqual(
            report["status"], "BSA459_INDEPENDENT_REVIEWER_NOT_PROVISIONED")
        self.assertEqual(report["newAcademicAdmissions"], 0)
        self.assertFalse(report["externalScienceReviewAuthenticated"])
        self.assertTrue(report["ownerPrivateSignerStillRequired"])

    def test_missing_roster_never_bootstraps_from_a_model_claim(self):
        (self.root / c.TRUST_PIN).unlink()
        with self.assertRaisesRegex(c.ConsumerHold, "UNTRUSTED_REVIEW_EVIDENCE"):
            self.inspect()

    def test_tampered_key_file_with_old_pin_is_not_owner_approved(self):
        self.trust["ownerProvisioned"] = True
        (self.root / c.TRUST_FILE).write_text(json.dumps(self.trust))
        with self.assertRaisesRegex(c.ConsumerHold, "MODIFIED_TRUST_ROOT"):
            self.inspect()

    def test_unprovisioned_roster_cannot_contain_fake_owner_key(self):
        self.trust["scienceReviewerPublicKeys"] = {"impostor": "a" * 64}
        self.save_trust()
        with self.assertRaisesRegex(c.ConsumerHold, "INCONSISTENT_UNPROVISIONED"):
            self.inspect()

    def test_authorized_reviewer_no_receipt_is_bounded_wait_not_model_send(self):
        self.authorize_fixture_reviewer()
        with patch.object(c.source, "real_a107_review_subject",
                          side_effect=AssertionError("no receipt yet")):
            result = self.inspect()
        self.assertEqual(
            result["status"], "BSA459_AUTHENTIC_REVIEWER_EVIDENCE_NOT_RECEIVED")
        self.assertFalse(result["academicAcceptedByConsumer"])
        self.assertFalse(result["rawModelCodeExecuted"])

    def test_genuine_fixture_review_is_consumed_but_not_academically_signed(self):
        self.authorize_fixture_reviewer()
        self.save_receipt(self.detached())
        with (patch.object(c.source, "real_a107_review_subject",
                           return_value=dict(self.subject)) as reopen,
              patch.object(c.governor, "_call", return_value="") as ancestry):
            out = self.inspect()
        self.assertEqual(out["status"],
                         "BSA459_AUTHENTIC_SCIENCE_REVIEW_READY_FOR_SEPARATE_SIGN_ONCE")
        self.assertTrue(out["externalScienceReviewAuthenticated"])
        self.assertEqual(out["verifiedExternalActorId"], self.actor)
        self.assertFalse(out["academicAcceptedByConsumer"])
        self.assertEqual(out["verifiedScientificAcceptedBefore"], 106)
        self.assertEqual(out["newAcademicAdmissions"], 0)
        self.assertFalse(out["studentPublicationAuthorized"])
        self.assertEqual(reopen.call_count, 2)
        ancestry.assert_called_once_with(
            ["git", "merge-base", "--is-ancestor", self.head, self.main],
            cwd=self.root)

    def test_forged_or_stale_signature_rejected_not_accepted(self):
        self.authorize_fixture_reviewer()
        forged = self.detached()
        forged["signatureHex"] = "0" * 128
        self.save_receipt(forged)
        with patch.object(c.source, "real_a107_review_subject",
                          return_value=dict(self.subject)):
            with self.assertRaisesRegex(c.ConsumerHold, "SIGNATURE_INVALID"):
                self.inspect()

    def test_model_self_review_cannot_use_pinned_key(self):
        self.authorize_fixture_reviewer()
        signed = self.detached(actorId=self.producer)
        self.save_receipt(signed)
        with patch.object(c.source, "real_a107_review_subject",
                          return_value=dict(self.subject)):
            with self.assertRaisesRegex(c.ConsumerHold, "SIGNATURE_INVALID"):
                self.inspect()

    def test_another_task_or_source_cannot_inherit_valid_review(self):
        self.authorize_fixture_reviewer()
        self.save_receipt(self.detached())
        altered = dict(self.subject)
        altered["sourceSha256"] = "a" * 64
        with patch.object(c.source, "real_a107_review_subject",
                          return_value=altered):
            with self.assertRaisesRegex(c.ConsumerHold, "SOURCE_OR_SIGNED_FRONTIER"):
                self.inspect()

    def test_code_ancestry_failure_quarantines_signature(self):
        self.authorize_fixture_reviewer()
        self.save_receipt(self.detached())
        with (patch.object(c.source, "real_a107_review_subject",
                           return_value=dict(self.subject)),
              patch.object(c.governor, "_call",
                           side_effect=c.governor.GateStop(
                               "BSA459_NOT_ANCESTOR"))):
            with self.assertRaisesRegex(c.ConsumerHold, "NOT_PROVEN_IN_MAIN"):
                self.inspect()

    def test_changed_original_source_between_two_reads_is_rejected(self):
        self.authorize_fixture_reviewer()
        self.save_receipt(self.detached())
        subject_changed = dict(self.subject)
        subject_changed["originalPdfPassageSha256"] = "e" * 64
        with (patch.object(c.source, "real_a107_review_subject",
                           side_effect=[self.subject, subject_changed]),
              patch.object(c.governor, "_call", return_value="")):
            with self.assertRaisesRegex(c.ConsumerHold, "DURING_CONSUMPTION"):
                self.inspect()

    def test_symlinked_receipt_cannot_inject_untrusted_payload(self):
        self.authorize_fixture_reviewer()
        target = self.base / "fake.json"
        target.write_text(json.dumps(self.detached()), encoding="utf8")
        try:
            (self.inbox / ("signed-review-" + c.source.TASK_ID + ".json")).symlink_to(
                target)
        except (OSError, NotImplementedError):
            self.skipTest("symlink unavailable to this Windows identity")
        with self.assertRaisesRegex(c.ConsumerHold, "UNTRUSTED_REVIEW_EVIDENCE"):
            self.inspect()

    def test_missing_source_family_never_self_proves_another_task(self):
        self.completion["taskId"] = "e" * 64
        result = self.inspect()
        self.assertEqual(
            result["status"], "BSA459_UNREGISTERED_SOURCE_REVIEW_FAMILY")
        self.assertEqual(result["newAcademicAdmissions"], 0)

    def test_corrupt_queue_or_counter_cannot_be_reset_to_106(self):
        for changed in ({"reviewPending": True},
                        {"reviewPending": 0},
                        {"newAcademicAdmissions": 1},
                        {"publicationAuthorized": True}):
            with self.subTest(changed=changed):
                self.audit.update(changed)
                with self.assertRaisesRegex(c.ConsumerHold, "CONTROLLER_OR_SOURCE_PROOF"):
                    self.inspect()
                self.audit.update({
                    "reviewPending": 91, "newAcademicAdmissions": 0,
                    "publicationAuthorized": False})

    def test_wrong_or_missing_original_proof_never_admits(self):
        self.completion["sourceEvidenceSha256"] = "a" * 64
        out = self.inspect()
        self.assertEqual(out["status"],
                         "BSA459_UNREGISTERED_SOURCE_REVIEW_FAMILY")
        self.assertEqual(out["newAcademicAdmissions"], 0)

    def test_false_source_claim_from_model_is_never_external_review(self):
        self.authorize_fixture_reviewer()
        self.save_receipt({"approved": True, "model": "self",
                           "academicAccepted": 107})
        with patch.object(c.source, "real_a107_review_subject",
                          return_value=dict(self.subject)):
            with self.assertRaisesRegex(c.ConsumerHold, "SIGNATURE_INVALID"):
                self.inspect()


class NormalPathHistoricalRegression(unittest.TestCase):
    def test_bsa446_loop_has_concrete_review_consumer_entry(self):
        from scripts import bosla_bsa400_continuation_supervisor as b
        source_text = Path(b.__file__).read_text(encoding="utf8")
        self.assertIn("consumer.inspect_review_consumer(", source_text)
        self.assertIn("BSA459_GENUINE_INDEPENDENT_REVIEWER_NOT_PROVISIONED",
                      source_text)
        self.assertNotIn("BSA446_AUTHORIZED_REVIEW_CONSUMER_MISSING",
                         source_text)
        self.assertIn("BSA459_SEPARATE_AUTHENTIC_ACADEMIC_SIGNER_REQUIRED",
                      source_text)

    def test_no_consumer_can_implicitly_raise_106(self):
        self.assertIn("newAcademicAdmissions\": 0", Path(c.__file__).read_text())
        self.assertFalse(hasattr(c, "sign_science"))
        self.assertFalse(hasattr(c, "send_model_request"))


if __name__ == "__main__":
    unittest.main()
