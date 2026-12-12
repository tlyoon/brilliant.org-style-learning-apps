"""BSA460: historical BSA446/BSA459 failure, general fault, no-replay tests."""
from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import bosla_bsa460_automatic_registered_repair as repair

HEAD = "a" * 40
TASK = "b" * 64
PROOF = "c" * 64


def report():
    return {
        "status": "BSA459_REVIEW_CONSUMER_READY_REVIEWER_UNPROVISIONED",
        "currentMainSha": HEAD,
        "scientificAccepted": 106, "noScienceGainCycles": 389,
        "newAcademicAdmissions": 0, "publicationAuthorized": False,
        "scienceEvidence": {
            "independentlyAccepted": 106, "newAcademicAdmissions": 0,
            "publicationAuthorized": False,
        },
        "reviewFirst": {
            "status": "BSA446_REVIEW_BACKLOG_UNADMITTED",
            "reviewPending": 91, "newAcademicAdmissions": 0,
            "publicationAuthorized": False,
        },
        "completionFirst": {
            "status": "BSA447_REVIEW_REQUIRED_SOURCE_PROOF_IS_REAL",
            "taskId": TASK, "sourceEvidenceSha256": PROOF,
            "verifiedScientificAcceptedBefore": 106,
            "newAcademicAdmissions": 0, "publicationAuthorized": False,
        },
        "scientificReviewConsumer": {
            "status": "BSA459_INDEPENDENT_REVIEWER_NOT_PROVISIONED",
            "canonicalTaskId": TASK,
            "verifiedScientificAcceptedBefore": 106,
            "newAcademicAdmissions": 0,
            "academicAcceptedByConsumer": False,
            "studentPublicationAuthorized": False,
            "rawModelCodeExecuted": False,
            "externalScienceReviewAuthenticated": False,
            "verifiedExternalActorId": None,
            "authenticatedReviewEvidenceSha256": None,
        },
        "isolatedBlockers": [
            {"lane": "independentScientificReviewAndAdmission",
             "errorClass": "BSA459_GENUINE_INDEPENDENT_REVIEWER_NOT_PROVISIONED"}],
    }


class RegisteredStructuralRepairTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.state_dir = Path(tmp.name) / "owner-state"
        self.state_dir.mkdir()
        self.root = Path(__file__).resolve().parents[1]
        self.live = report()

    def run_case(self):
        return repair.reconcile(
            root=self.root, state_dir=self.state_dir, report=self.live)

    def test_existing_bsa459_handler_is_really_discoverable(self):
        repair._registry_verified(self.root)

    def test_normal_unprovisioned_case_is_created_once_then_no_replay(self):
        first = self.run_case()
        self.assertTrue(first["newRecoveryCaseCreated"])
        self.assertTrue(first["normalRegisteredHandlerExecuted"])
        self.assertEqual(first["dependencyClass"],
                         "EXTERNAL_AUTHORIZATION_REQUIRED")
        self.assertFalse(first["engineeringTaskPrepared"])
        self.assertEqual(first["newAcademicAdmissions"], 0)
        target = Path(first["casePath"])
        self.assertTrue(target.is_file())
        before_mtime = target.stat().st_mtime_ns
        second = self.run_case()
        self.assertEqual(second["caseSha256"], first["caseSha256"])
        self.assertFalse(second["newRecoveryCaseCreated"])
        self.assertTrue(second["sameBlockerNotReplayed"])
        self.assertEqual(target.stat().st_mtime_ns, before_mtime)

    def test_historical_106_frontier_and_source_context_are_preserved(self):
        receipt = self.run_case()
        case = json.loads(Path(receipt["casePath"]).read_text())
        self.assertEqual(case["academicAcceptedBefore"], 106)
        self.assertEqual(case["reviewPending"], 91)
        self.assertEqual(case["originalSourceSha256"], repair.source.SOURCE_SHA)
        self.assertEqual(case["frozenCandidateSha256"], repair.source.CANDIDATE_SHA)
        self.assertEqual(case["canonicalTaskId"], TASK)
        self.assertEqual(case["sourceProofEvidenceSha256"], PROOF)
        self.assertFalse(case["independentAcademicApprovalByThisMechanism"])
        self.assertFalse(case["externalReviewerProvisionedByThisMechanism"])
        self.assertFalse(case["externalAcademicSignerAuthorizedByThisMechanism"])
        self.assertFalse(case["rawModelCodeMayExecute"])
        self.assertFalse(case["studentPublicationAuthorized"])

    def test_real_external_receipt_missing_creates_distinct_case(self):
        old = self.run_case()
        self.live["scientificReviewConsumer"]["status"] = (
            "BSA459_AUTHENTIC_REVIEWER_EVIDENCE_NOT_RECEIVED")
        new = self.run_case()
        self.assertNotEqual(old["caseSha256"], new["caseSha256"])
        self.assertEqual(new["dependencyClass"], "EXTERNAL_EVIDENCE_REQUIRED")
        self.assertTrue(new["newRecoveryCaseCreated"])

    def test_authenticated_review_transitions_only_to_separate_signer(self):
        self.live["scientificReviewConsumer"].update(
            status="BSA459_AUTHENTIC_SCIENCE_REVIEW_READY_FOR_SEPARATE_SIGN_ONCE",
            externalScienceReviewAuthenticated=True,
            verifiedExternalActorId="independent-fixture",
            authenticatedReviewEvidenceSha256="e" * 64)
        result = self.run_case()
        self.assertEqual(result["dependencyClass"], "EXTERNAL_SIGNER_REQUIRED")
        self.assertEqual(result["newAcademicAdmissions"], 0)
        self.assertTrue(result["normalRegisteredHandlerExecuted"])
        self.assertFalse(result["externalReviewOrSignerAutoForged"])
        self.assertFalse(result["newCodeAuthorStarted"])

    def test_forged_authenticity_flag_cannot_skip_external_review(self):
        self.live["scientificReviewConsumer"]["externalScienceReviewAuthenticated"] = True
        with self.assertRaisesRegex(repair.RecoveryHold, "AUTHENTICITY_CONTRADICTED"):
            self.run_case()

    def test_claimed_review_without_signed_evidence_sha_cannot_route_signer(self):
        self.live["scientificReviewConsumer"].update(
            status="BSA459_AUTHENTIC_SCIENCE_REVIEW_READY_FOR_SEPARATE_SIGN_ONCE",
            externalScienceReviewAuthenticated=True,
            verifiedExternalActorId="reviewer", authenticatedReviewEvidenceSha256=None)
        with self.assertRaises(repair.RecoveryHold):
            self.run_case()

    def test_tampered_persistent_case_blocks_instead_of_erasing_evidence(self):
        first = self.run_case()
        p = Path(first["casePath"])
        p.write_text('{"status":"fake"}')
        with self.assertRaisesRegex(repair.RecoveryHold, "CASE_TAMPERED"):
            self.run_case()

    def test_missing_review_consumer_is_an_engineering_repair_not_auto_review(self):
        del self.live["scientificReviewConsumer"]
        result = self.run_case()
        self.assertTrue(result["engineeringTaskPrepared"])
        self.assertEqual(result["cause"], "BSA446_REVIEW_CONSUMER_NOT_EXECUTED")
        self.assertFalse(result["normalRegisteredHandlerExecuted"])
        self.assertEqual(result["newAcademicAdmissions"], 0)
        self.assertTrue(result["architecturalEscalationRequired"])

    def test_real_bsa459_integrity_exception_makes_one_code_repair_case(self):
        # The real BSA459 exception packet has no signed count or reviewer
        # identity. It must create a bounded engineering case, not recurse
        # into another generic untrusted-reviewer hold or sign 107.
        self.live["scientificReviewConsumer"] = {
            "status": "BSA459_REVIEW_CONSUMER_INTEGRITY_HELD",
            "failureCode": "BSA459_UNREVIEWED_OR_MODIFIED_TRUST_ROOT",
            "newAcademicAdmissions": 0,
            "academicAcceptedByConsumer": False,
            "studentPublicationAuthorized": False,
        }
        first = self.run_case()
        self.assertTrue(first["engineeringTaskPrepared"])
        self.assertFalse(first["normalRegisteredHandlerExecuted"])
        self.assertEqual(first["dependencyClass"], "ENGINEERING_TRIAGE_REQUIRED")
        case = json.loads(Path(first["casePath"]).read_text())
        self.assertEqual(case["reviewConsumerFailureCode"],
                         "BSA459_UNREVIEWED_OR_MODIFIED_TRUST_ROOT")
        self.assertEqual(case["newAcademicAdmissions"], 0)
        second = self.run_case()
        self.assertFalse(second["newRecoveryCaseCreated"])

    def test_failed_reviewer_consumer_claiming_authentic_pass_is_rejected(self):
        self.live["scientificReviewConsumer"] = {
            "status": "BSA459_REVIEW_CONSUMER_INTEGRITY_HELD",
            "failureCode": "BSA459_MALFORMED_TRUST",
            "newAcademicAdmissions": 0,
            "academicAcceptedByConsumer": False,
            "studentPublicationAuthorized": False,
            "externalScienceReviewAuthenticated": True,
        }
        with self.assertRaisesRegex(repair.RecoveryHold,
                                    "UNTRUSTED_FAILED_CONSUMER"):
            self.run_case()

    def test_corrupt_academic_frontier_never_rewrites_high_water(self):
        for bad in (105, 107, True, "106"):
            with self.subTest(bad=bad):
                self.live["scientificAccepted"] = bad
                with self.assertRaises(repair.RecoveryHold):
                    self.run_case()
        self.assertEqual(len(list((self.state_dir / repair.CASE_ROOT).glob("*.json")))
                         if (self.state_dir / repair.CASE_ROOT).exists()
                         else 0, 0)

    def test_source_proof_changed_creates_distinct_source_bound_case(self):
        earlier = self.run_case()
        self.live["completionFirst"]["sourceEvidenceSha256"] = "d" * 64
        later = self.run_case()
        self.assertNotEqual(earlier["caseSha256"], later["caseSha256"])

    def test_advanced_main_does_not_stale_replay_old_case(self):
        earlier = self.run_case()
        self.live["currentMainSha"] = "f" * 40
        later = self.run_case()
        self.assertNotEqual(earlier["caseSha256"], later["caseSha256"])
        self.assertTrue(later["newRecoveryCaseCreated"])

    def test_no_backlog_means_no_case_and_no_spurious_work(self):
        self.live["reviewFirst"]["reviewPending"] = 0
        del self.live["scientificReviewConsumer"]
        result = self.run_case()
        self.assertEqual(result["status"], "BSA460_NO_REGISTERED_REPAIR_ACTION_NEEDED")
        self.assertFalse(result["newRecoveryCaseCreated"])
        self.assertFalse((self.state_dir / repair.CASE_ROOT).exists())

    def test_science_count_falsified_by_reviewer_claim_blocks(self):
        self.live["scientificReviewConsumer"]["newAcademicAdmissions"] = 1
        with self.assertRaisesRegex(repair.RecoveryHold, "UNTRUSTED_ACADEMIC"):
            self.run_case()

    def test_mismatched_reviewer_task_never_inherits_original_proof(self):
        self.live["scientificReviewConsumer"]["canonicalTaskId"] = "d" * 64
        with self.assertRaisesRegex(repair.RecoveryHold, "TASK_SCOPE"):
            self.run_case()

    def test_unrecognized_science_consumer_never_authorizes_anything(self):
        self.live["scientificReviewConsumer"]["status"] = "MODEL_CLAIMS_PASS"
        with self.assertRaisesRegex(repair.RecoveryHold, "UNKNOWN_CONSUMER"):
            self.run_case()

    def test_no_science_backlog_but_other_real_lane_error_is_handed_off(self):
        self.live.pop("reviewFirst")
        self.live.pop("completionFirst")
        self.live.pop("scientificReviewConsumer")
        self.live["isolatedBlockers"] = [
            {"lane": "githubPRInventory", "errorClass": "GITHUB_PR_AUDIT_ERROR"}]
        item = self.run_case()
        self.assertTrue(item["engineeringTaskPrepared"])
        self.assertEqual(item["dependencyClass"], "ENGINEERING_TRIAGE_REQUIRED")
        case = json.loads(Path(item["casePath"]).read_text())
        self.assertEqual(case["otherLaneBlockers"][0]["lane"], "githubPRInventory")
        self.assertIsNone(case["registeredIncidentId"])
        self.assertFalse(case["normalHandlerExecutionVerified"])

    def test_generic_blocker_reuses_historical_handler_identity_without_execution(self):
        self.live.pop("reviewFirst")
        self.live.pop("completionFirst")
        self.live.pop("scientificReviewConsumer")
        self.live["isolatedBlockers"] = [
            {"lane": "oldReviewRecovery", "errorClass": repair.HANDLER_ID}]
        out = self.run_case()
        self.assertIn(repair.HANDLER_ID, out["historicalRegisteredRemedyIds"])
        self.assertFalse(out["normalRegisteredHandlerExecuted"])
        self.assertTrue(out["engineeringTaskPrepared"])
        case = json.loads(Path(out["casePath"]).read_text())
        self.assertTrue(case["historicalHandlerDiscoveryIsNotExecution"])
        self.assertEqual(case["newAcademicAdmissions"], 0)

    def test_untrusted_other_lane_error_does_not_generate_fake_repair(self):
        self.live.pop("reviewFirst")
        self.live.pop("completionFirst")
        self.live.pop("scientificReviewConsumer")
        self.live["isolatedBlockers"] = [{"lane": "x", "errorClass": ""}]
        with self.assertRaisesRegex(repair.RecoveryHold, "NOT_GROUNDED"):
            self.run_case()

    def test_recovery_case_directory_symlink_not_followed(self):
        with tempfile.TemporaryDirectory() as target:
            try:
                (self.state_dir / repair.CASE_ROOT).symlink_to(
                    Path(target), target_is_directory=True)
            except (OSError, NotImplementedError):
                self.skipTest("Windows identity disallows symlinks")
            with self.assertRaisesRegex(repair.RecoveryHold, "UNSAFE_RECOVERY_CASE"):
                self.run_case()

    def test_live_normal_controller_has_actual_routing_call(self):
        from scripts import bosla_bsa400_continuation_supervisor as controller
        live_code = Path(controller.__file__).read_text(encoding="utf8")
        self.assertIn("repair460.reconcile(", live_code)
        self.assertIn("consumer.inspect_review_consumer(", live_code)
        self.assertIn("BSA460_REGISTERED_ROUTER_INTEGRITY_HELD", live_code)


if __name__ == "__main__":
    unittest.main()
