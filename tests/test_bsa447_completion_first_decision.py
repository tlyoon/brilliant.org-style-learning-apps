"""BSA447 completion planner: signed-progress, recurrence, auth adversaries."""
from __future__ import annotations

import unittest

from app_generator.validation.bsa447_completion_first_decision import (
    CompletionPlanHold,
    choose_completion_action as plan,
    completion_scope,
)

SOURCE = "c" * 64
CANDIDATE = "d" * 64
A107 = "6" * 64
A108 = "7" * 64

BASE = dict(
    source_sha=SOURCE,
    candidate_sha=CANDIDATE,
    task_id=A107,
    signed_before=106,
    pending_count=323,
    source_reverified=True,
    source_proof_status="SOURCE_GROUNDED_UNADMITTED",
    source_proof_task_id=A107,
    independently_verified_review="NOT_REVIEWED",
    independently_verified_code="NOT_REVIEWED",
    exact_scope_admission_permission="NOT_AUTHORIZED",
    original_send_uncertain=True,
    review_backlog_count=91,
    repeated_no_gain_cycles=328,
)


class CompletionPolicyTest(unittest.TestCase):
    def do(self, **changes):
        return plan(**{**BASE, **changes})

    def test_real_106_backlog_requires_independent_reviewer_not_new_model(self):
        report = self.do()
        self.assertEqual(report["stage"], "INDEPENDENT_SCIENCE_REVIEW_UNAVAILABLE")
        self.assertFalse(report["mayLaunchNewModelProposal"])
        self.assertFalse(report["mayReplayUncertainSend"])
        self.assertTrue(report["noGainEscalation"])
        self.assertEqual(report["verifiedAcademicTasksAfter"], 106)

    def test_signed_progress_requires_explicit_independent_readback(self):
        with self.assertRaisesRegex(
                CompletionPlanHold, "BSA447_UNVERIFIED_SCIENCE_GAIN_CANNOT_COUNT"):
            self.do(signed_after=107, new_signed_task_id=A107,
                    receipt_independently_reverified=False)
        result = self.do(signed_after=107, new_signed_task_id=A107,
                         receipt_independently_reverified=True)
        self.assertEqual(result["stage"], "SIGNED_READBACK_SUCCEEDED")
        self.assertEqual(result["verifiedAcademicTasksAfter"], 107)
        self.assertEqual(result["newAcademicAdmissionsByPlanner"], 0)

    def test_science_task_cannot_gain_from_other_task_signing(self):
        with self.assertRaisesRegex(
                CompletionPlanHold, "BSA447_UNVERIFIED_SCIENCE_GAIN_CANNOT_COUNT"):
            self.do(signed_after=107, new_signed_task_id=A108,
                    receipt_independently_reverified=True)

    def test_missing_proof_prefers_source_family_not_chatgpt_proposal(self):
        result = self.do(source_proof_status="MISSING",
                         source_proof_task_id=None)
        self.assertEqual(result["stage"], "PROOF_FAMILY_MISSING")
        self.assertFalse(result["mayLaunchNewModelProposal"])

    def test_false_earlier_proof_cannot_be_relabelled(self):
        with self.assertRaisesRegex(
                CompletionPlanHold, "BSA447_OTHER_TASK_PROOF_CANNOT_RELABEL_TARGET"):
            self.do(source_proof_task_id=A108)

    def test_science_review_rejection_requires_targeted_repair(self):
        result = self.do(independently_verified_review="REJECTED")
        self.assertEqual(result["stage"], "INDEPENDENT_SCIENCE_REVIEW_REJECTED")

    def test_review_does_not_bypass_protected_code_approval(self):
        result = self.do(independently_verified_review="INDEPENDENTLY_APPROVED")
        self.assertEqual(result["stage"], "PROTECTED_CODE_REVIEW_UNAVAILABLE")
        self.assertFalse(result["mayMergeProtectedCodeDirectly"])

    def test_code_approval_does_not_bypass_science_signing_policy(self):
        result = self.do(
            independently_verified_review="INDEPENDENTLY_APPROVED",
            independently_verified_code="EXACT_HEAD_CI_AND_CORE_REVIEW_VERIFIED")
        self.assertEqual(result["stage"], "ADMISSION_PERMISSION_UNAVAILABLE")

    def test_all_advisory_flags_still_do_not_sign(self):
        result = self.do(
            independently_verified_review="INDEPENDENTLY_APPROVED",
            independently_verified_code="EXACT_HEAD_CI_AND_CORE_REVIEW_VERIFIED",
            exact_scope_admission_permission="EXPLICIT_EXACT_SCOPE_AUTHORIZED")
        self.assertEqual(result["stage"], "SIGNED_ACADEMIC_ADMISSION_PENDING")
        self.assertFalse(result["maySignScienceDirectly"])
        self.assertEqual(result["newAcademicAdmissionsByPlanner"], 0)

    def test_invalid_source_gates_cannot_be_overridden_by_any_approval(self):
        result = self.do(
            source_reverified=False,
            independently_verified_review="INDEPENDENTLY_APPROVED",
            independently_verified_code="EXACT_HEAD_CI_AND_CORE_REVIEW_VERIFIED",
            exact_scope_admission_permission="EXPLICIT_EXACT_SCOPE_AUTHORIZED")
        self.assertEqual(result["stage"], "SOURCE_INTEGRITY_HELD")

    def test_corrupted_proof_still_requires_repair_not_sign(self):
        result = self.do(source_proof_status="SOURCE_UNVERIFIED")
        self.assertEqual(result["stage"], "SOURCE_PROOF_INVALID")

    def test_no_false_reset_of_no_gain_for_code_or_model_work(self):
        for stage in ("NOT_REVIEWED", "INDEPENDENTLY_APPROVED"):
            with self.subTest(stage=stage):
                result = self.do(independently_verified_review=stage)
                self.assertEqual(result["noGainCycles"], 328)
                self.assertEqual(result["verifiedAcademicTasksAfter"], 106)

    def test_git_head_changes_do_not_change_immutable_scope(self):
        first = completion_scope(
            source_sha=SOURCE, candidate_sha=CANDIDATE,
            task_id=A107, signed_before=106)
        second = self.do()["completionScope"]
        self.assertEqual(first, second)

    def test_true_next_task_requires_source_scoped_new_frontier(self):
        result = self.do(
            task_id=A108, signed_before=107, pending_count=322,
            source_proof_task_id=A108, repeated_no_gain_cycles=0)
        self.assertEqual(result["verifiedAcademicTasksBefore"], 107)
        self.assertNotEqual(result["completionScope"], self.do()["completionScope"])

    def test_stale_readback_and_unsupported_counter_disallowed(self):
        with self.assertRaises(CompletionPlanHold):
            self.do(receipt_independently_reverified=True)
        with self.assertRaises(CompletionPlanHold):
            self.do(signed_after=109)
        with self.assertRaises(CompletionPlanHold):
            self.do(signed_after=105)
        with self.assertRaises(CompletionPlanHold):
            self.do(new_signed_task_id=A107)

    def test_invalid_backlog_or_untrusted_booleans_block(self):
        for override in (
            {"review_backlog_count": -1},
            {"review_backlog_count": 324},
            {"pending_count": 322},
            {"source_reverified": 1},
            {"signed_before": True},
            {"repeated_no_gain_cycles": -1},
            {"independently_verified_review": "AUTO_SELF_APPROVED"},
        ):
            with self.subTest(override=override), self.assertRaises(
                    CompletionPlanHold):
                self.do(**override)


if __name__ == "__main__":
    unittest.main()
