"""BSA468 adversarial tests for MAW-style finite recovery (no live effects)."""
from copy import deepcopy
import unittest

from app_generator.runtime.bsa468_recovery_graph import (
    STAGES, RecoveryHold, choose_safe_lane, finite_bootstrap, graph_order,
)


def identity():
    return {
        "project": "tlyoon/brilliant.org-style-learning-apps",
        "task": "BSA468-source-bound-bootstrap",
        "mainSha": "a" * 40,
        "sourceSha256": "b" * 64,
        "academicCount": 106,
        "academicAdmissionsAuthorized": False,
        "studentPublicationAuthorized": False,
    }


def task(name, *, state="READY", depends=None, action="RUN_OFFLINE_QA", evidence=None):
    return {"id": name, "state": state, "dependsOn": depends or [],
            "action": action, "evidenceSha256": evidence or "1" * 64}


def observer(held="PR_REVIEW", state="MISSING_PERMISSION"):
    def step(stage):
        if stage == held:
            return {"state": state, "reason": "REQUIRES_EXACT_OWNER_RELEASE"}
        return {"state": "VERIFIED", "receiptSha256": "0" * 64}
    return step


class BSA468RecoveryTests(unittest.TestCase):
    def test_bootstrap_runs_before_uninstalled_controller(self):
        called = []
        def readback(stage):
            called.append(stage)
            return observer()(stage)
        result = finite_bootstrap(identity(), readback)
        self.assertEqual(called, list(STAGES[:4]))
        self.assertEqual(result["phase"], "DEPENDENCY_HELD")
        self.assertFalse(result["protectedMainIntegrated"])
        self.assertFalse(result["actualDistinctDispatchWitness"])

    def test_all_stages_need_live_readback_even_if_prior_verified(self):
        first = finite_bootstrap(identity(), observer())
        called = []
        def readback(stage):
            called.append(stage)
            return observer()(stage)
        new = finite_bootstrap(identity(), readback, prior=first)
        self.assertEqual(called, list(STAGES[:4]))
        self.assertEqual(new["unchangedCycles"], 1)

    def test_repeated_no_progress_escalates_architecture_not_codex(self):
        a = finite_bootstrap(identity(), observer())
        b = finite_bootstrap(identity(), observer(), prior=a)
        c = finite_bootstrap(identity(), observer(), prior=b)
        self.assertEqual(c["phase"], "ARCHITECTURAL_ESCALATION_NOT_ANOTHER_IDENTICAL_RETRY")
        self.assertEqual(c["unchangedCycles"], 2)
        self.assertFalse(c["codexInvoked"])
        self.assertEqual(c["newProviderCalls"], 0)

    def test_progress_resets_cycle_count(self):
        a = finite_bootstrap(identity(), observer())
        b = finite_bootstrap(identity(), observer(held="EXACT_CI", state="PENDING_CI"), prior=a)
        self.assertEqual(b["unchangedCycles"], 0)
        self.assertEqual(b["rows"][-1]["stage"], "EXACT_CI")

    def test_real_distinct_dispatch_requires_all_prior_evidence(self):
        a = finite_bootstrap(identity(), observer(held="DISTINCT_DISPATCH", state="READY"))
        self.assertFalse(a["actualDistinctDispatchWitness"])
        b = finite_bootstrap(identity(), observer(held="NEVER"))
        self.assertTrue(b["actualDistinctDispatchWitness"])
        self.assertTrue(b["protectedMainIntegrated"])
        self.assertEqual(b["phase"], "CYCLE_CLOSED")

    def test_independent_safe_task_continues_despite_release_hold(self):
        tasks = [task("academic", state="BLOCKED"),
                 task("local", action="RUN_OFFLINE_QA")]
        a = finite_bootstrap(identity(), observer(), independent_tasks=tasks)
        self.assertEqual(a["nextSafeLane"]["taskId"], "local")
        self.assertEqual(a["nextSafeLane"]["status"], "BSA468_DISTINCT_LOCAL_LANE_READY")

    def test_dependency_graph_rejects_actual_cycle(self):
        with self.assertRaisesRegex(RecoveryHold, "CIRCULAR"):
            graph_order([task("a", depends=["b"]), task("b", depends=["a"])])

    def test_stage_dependencies_are_not_fake_completion(self):
        a = choose_safe_lane([task("review", state="BLOCKED"),
                              task("merge", depends=["review"])])
        self.assertEqual(a["status"], "BSA468_AWAIT_VERIFIED_DISTINCT_WORK")

    def test_unknown_dependency_rejected(self):
        with self.assertRaisesRegex(RecoveryHold, "MISSING_DEPENDENCY"):
            graph_order([task("child", depends=["not_registered"])])

    def test_duplicate_task_rejected(self):
        with self.assertRaisesRegex(RecoveryHold, "DUPLICATE"):
            graph_order([task("dup"), task("dup")])

    def test_never_invoke_untrusted_command_or_codex(self):
        for action in ("CODEX", "GH_PR_MERGE", "CALL_GEMINI", "SEND_BROWSER", "DELETE_FILES"):
            with self.subTest(action=action):
                result = choose_safe_lane([task("novel", action=action)])
                self.assertEqual(result["status"], "BSA468_AWAIT_VERIFIED_DISTINCT_WORK")
                self.assertFalse(result["authorizesEffect"])

    def test_safe_lane_needs_exact_evidence_hash(self):
        result = choose_safe_lane([task("qa", evidence="forged")])
        self.assertEqual(result["status"], "BSA468_AWAIT_VERIFIED_DISTINCT_WORK")

    def test_no_unpinned_source_or_wrong_project(self):
        for key, bad in (("project", "attacker/repo"),
                         ("mainSha", "garbage"),
                         ("sourceSha256", "x" * 64)):
            candidate = identity()
            candidate[key] = bad
            with self.subTest(key=key), self.assertRaises(RecoveryHold):
                finite_bootstrap(candidate, observer())

    def test_no_academic_signing_or_publication(self):
        for key in ("academicAdmissionsAuthorized", "studentPublicationAuthorized"):
            candidate = identity()
            candidate[key] = True
            with self.subTest(key=key), self.assertRaises(RecoveryHold):
                finite_bootstrap(candidate, observer())
        def bad(stage):
            return {"state": "VERIFIED", "receiptSha256": "0" * 64,
                    "academicAdmissions": 1}
        with self.assertRaisesRegex(RecoveryHold, "CANNOT_ADMIT"):
            finite_bootstrap(identity(), bad)

    def test_verified_stage_cannot_be_based_on_boolean_or_unsigned_claim(self):
        for outcome in ({"state": "VERIFIED"}, {"state": "VERIFIED", "receiptSha256": "xyz"},
                        {"state": "APPROVED"}, {"state": True}, {"state": []}):
            with self.subTest(value=outcome), self.assertRaises(RecoveryHold):
                finite_bootstrap(identity(), lambda stage: outcome)

    def test_old_main_checkpoint_cannot_be_replayed(self):
        first = finite_bootstrap(identity(), observer())
        changed = identity()
        changed["mainSha"] = "d" * 40
        with self.assertRaisesRegex(RecoveryHold, "OLD_CASE"):
            finite_bootstrap(changed, observer(), prior=first)

    def test_task_graph_bounded_and_not_user_built_commands(self):
        with self.assertRaisesRegex(RecoveryHold, "UNBOUNDED"):
            graph_order([task("a" + str(i)) for i in range(65)])
        with self.assertRaises(RecoveryHold):
            graph_order([task("good", depends=["good", "good"])])

    def test_uncertain_merge_effect_is_not_replayed(self):
        result = finite_bootstrap(identity(), observer(held="PROTECTED_MERGE", state="UNCERTAIN_EFFECT"))
        self.assertEqual(result["phase"], "READBACK_ORIGINAL_EFFECT_NO_REPLAY")
        self.assertFalse(result["protectedMainIntegrated"])

    def test_source_ready_does_not_depend_on_supervisor(self):
        result = finite_bootstrap(identity(), observer(held="INDEPENDENT_QA", state="READY"))
        self.assertEqual(result["phase"], "INDEPENDENT_PREINSTALL_WORK_READY")
        self.assertEqual(result["rows"][-1]["stage"], "INDEPENDENT_QA")

    def test_receipt_is_canonical_and_deterministic(self):
        a = finite_bootstrap(identity(), observer())
        b = finite_bootstrap(deepcopy(identity()), observer())
        self.assertEqual(a["receiptSha256"], b["receiptSha256"])


if __name__ == "__main__":
    unittest.main()
