"""BSA447 reviewed-source-rule registry adversarial dispatch tests."""
from __future__ import annotations

from dataclasses import replace
from pathlib import Path
import tempfile
import unittest

from app_generator.validation import bsa447_reviewed_source_rule_registry as registry
from app_generator.validation.bsa447_a107_original_source_prompt import (
    TASK_ID, ACTIVITY, KIND, SURFACE, SURFACE_SHA,
)
from app_generator.validation.section91_formal_physics import (
    _SOURCE_SHA as SOURCE_SHA, _CANDIDATE_SHA as CANDIDATE_SHA,
)


class SourceRuleRegistryTest(unittest.TestCase):
    def setUp(self):
        self.queue = {
            "status": "BSA411_VERIFIED_SIGNED_EXCLUSION_PENDING_SCIENCE_PROOF",
            "sourceSha256": SOURCE_SHA,
            "signedAcademicCount": 106,
            "pendingAcademicCount": 323,
            "quarantinedCount": 322,
            "eligibleNotYetIndependentlyProven": 1,
            "eligibleTasks": [
                {"taskId": TASK_ID, "activityId": ACTIVITY,
                 "kind": KIND, "surfacePath": SURFACE,
                 "surfaceSha256": SURFACE_SHA},
            ],
            "newAcademicAdmissions": 0,
            "academicAcceptanceAdvanced": False,
            "independentScienceProofStillRequired": True,
        }
        self.counter = 0
        def stub(*, source_pdf, candidate_path):
            self.counter += 1
            return {
                "taskId": TASK_ID, "activityId": ACTIVITY,
                "kind": KIND, "surfacePath": SURFACE,
                "surfaceSha256": SURFACE_SHA,
                "sourceSha256": SOURCE_SHA,
                "candidateSha256": CANDIDATE_SHA,
                "status": "UNADMITTED_FIXTURE_PROOF",
                "academicTaskAccepted": False,
                "newAcademicAdmissions": 0,
                "publicationAuthorized": False,
            }
        self.stub = stub

    def scan_registry(self, rules):
        return registry.run_next_source_rule(
            source_queue=self.queue,
            source_pdf=Path("source.pdf"),
            candidate_path=Path("candidate.json"),
            rules=rules)

    def rule(self, **overrides):
        r = registry.SourceProofRule(TASK_ID, ACTIVITY, KIND, SURFACE, self.stub)
        return replace(r, **overrides)

    def test_registration_does_not_sign_or_mutate_source(self):
        outcome = self.scan_registry((self.rule(),))
        self.assertEqual(outcome["taskId"], TASK_ID)
        self.assertEqual(outcome["newAcademicAdmissions"], 0)
        self.assertFalse(outcome["publicationAuthorized"])
        self.assertTrue(outcome["requiresIndependentAcademicReview"])
        self.assertEqual(self.counter, 1)

    def test_unregistered_tasks_return_explicit_no_proof(self):
        other = self.rule(task_id="f" * 64)
        outcome = self.scan_registry((other,))
        self.assertEqual(outcome["status"],
                         "BSA447_NO_REGISTERED_SOURCE_PROOF_RULE_FOR_ELIGIBLE_TASK")
        self.assertEqual(self.counter, 0)

    def test_wrong_task_kind_and_surface_are_never_relabelled(self):
        for overrides in ({"kind": "FAKE"},
                          {"surface_path": "answerLogic"},
                          {"activity_id": "act-fake"}):
            with self.subTest(overrides=overrides), self.assertRaises(
                    registry.SourceProofRegistryHold):
                self.scan_registry((self.rule(**overrides),))

    def test_duplicate_rule_identifiers_fail_closed(self):
        with self.assertRaisesRegex(
                registry.SourceProofRegistryHold,
                "BSA447_UNREVIEWED_PROOF_RULE"):
            self.scan_registry((self.rule(), self.rule()))

    def test_untrusted_source_queue_is_rejected(self):
        for changes in (
            {"status": "REVIEW_READY"},
            {"newAcademicAdmissions": 1},
            {"independentScienceProofStillRequired": False},
            {"eligibleNotYetIndependentlyProven": 0},
            {"academicAcceptanceAdvanced": True},
        ):
            with self.subTest(changes=changes):
                self.queue.update(changes)
                with self.assertRaises(registry.SourceProofRegistryHold):
                    self.scan_registry((self.rule(),))
                self.setUp()

    def test_self_signing_fake_verifier_is_rejected(self):
        def compromised(*, source_pdf, candidate_path):
            result = self.stub(source_pdf=source_pdf,
                               candidate_path=candidate_path)
            result["academicTaskAccepted"] = True
            result["newAcademicAdmissions"] = 1
            return result
        with self.assertRaisesRegex(
                registry.SourceProofRegistryHold,
                "BSA447_PROOF_RULE_NOT_SOURCE_BOUND"):
            self.scan_registry((self.rule(verifier=compromised),))

    def test_verifier_cannot_return_foreign_source_hash(self):
        def compromised(*, source_pdf, candidate_path):
            result = self.stub(source_pdf=source_pdf,
                               candidate_path=candidate_path)
            result["sourceSha256"] = "0" * 64
            return result
        with self.assertRaises(registry.SourceProofRegistryHold):
            self.scan_registry((self.rule(verifier=compromised),))

    def test_real_registered_rule_rejects_fake_source_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "source.pdf"
            candidate = Path(tmp) / "candidate.json"
            source.write_bytes(b"fake pdf")
            candidate.write_bytes(b"{}")
            with self.assertRaises(ValueError):
                registry.run_next_source_rule(
                    source_queue=self.queue, source_pdf=source,
                    candidate_path=candidate)

    def test_no_runtime_dynamic_plugins(self):
        self.assertEqual(registry.RULES[0].task_id, TASK_ID)
        self.assertTrue(all(callable(r.verifier) for r in registry.RULES))
        self.assertGreaterEqual(len(registry.RULES), 2)


if __name__ == "__main__":
    unittest.main()
