"""BSA471: guarded successor selection and stable recurrence fingerprint."""

import unittest

from app_generator.runtime import bsa468_recovery_graph as graph


IDENTITY = {
    "project": "tlyoon/brilliant.org-style-learning-apps",
    "task": "release",
    "mainSha": "a" * 40,
    "sourceSha256": "b" * 64,
    "academicCount": 106,
    "academicAdmissionsAuthorized": False,
    "studentPublicationAuthorized": False,
}


def task(name, state="READY", parents=()):
    return {
        "id": name,
        "state": state,
        "dependsOn": list(parents),
        "action": "SOURCE_AUDIT",
        "evidenceSha256": "c" * 64,
    }


class RecoverySchedulingTests(unittest.TestCase):
    def test_same_task_cannot_be_its_own_successor(self):
        result = graph.finite_bootstrap(
            IDENTITY, lambda _: {"state": "MISSING_PERMISSION"},
            independent_tasks=[task("release"), task("qa")])
        self.assertEqual(result["nextSafeLane"]["taskId"], "qa")
        self.assertFalse(result["actualDistinctDispatchWitness"])

    def test_transitive_dependency_cannot_be_independent(self):
        tasks = [
            task("child", parents=("mid",)),
            task("mid", "VERIFIED", ("release",)),
            task("release", "VERIFIED"),
            task("audit"),
        ]
        self.assertEqual(
            graph.choose_safe_lane(tasks, withheld="release")["taskId"],
            "audit")

    def test_other_work_does_not_reset_the_same_hold(self):
        prior = None
        for name in ("qa1", "qa2", "qa3"):
            prior = graph.finite_bootstrap(
                IDENTITY, lambda _: {"state": "MISSING_PERMISSION"},
                prior=prior, independent_tasks=[task(name)])
        self.assertEqual(
            prior["phase"],
            "ARCHITECTURAL_ESCALATION_NOT_ANOTHER_IDENTICAL_RETRY")
        self.assertEqual(prior["nextSafeLane"]["taskId"], "qa3")
        self.assertEqual(prior["newAcademicAdmissions"], 0)

    def test_readback_and_closure_keep_precedence(self):
        for state, phase in (
            ("UNCERTAIN_EFFECT", "READBACK_ORIGINAL_EFFECT_NO_REPLAY"),
            ("VERIFIED", "CYCLE_CLOSED"),
        ):
            with self.subTest(state=state):
                def observe(_):
                    return {"state": state, "receiptSha256": "d" * 64}

                prior = None
                for _ in range(3):
                    prior = graph.finite_bootstrap(
                        IDENTITY, observe, prior=prior)
                self.assertEqual(prior["phase"], phase)
                self.assertEqual(prior["newAcademicAdmissions"], 0)

    def test_direct_dependent_of_withheld_is_not_successor(self):
        tasks = [
            task("release", "VERIFIED"),
            task("qa_requires_release", parents=("release",)),
            task("unrelated"),
        ]
        result = graph.choose_safe_lane(tasks, withheld="release")
        self.assertEqual(result["taskId"], "unrelated")
        self.assertFalse(result["authorizesEffect"])

    def test_only_withheld_lane_has_no_effect_authority(self):
        result = graph.choose_safe_lane(
            [task("release")], withheld="release")
        self.assertEqual(
            result["status"], "BSA468_AWAIT_VERIFIED_DISTINCT_WORK")
        self.assertFalse(result["authorizesEffect"])

    def test_changed_identity_rejects_stale_recurrence_receipt(self):
        previous = graph.finite_bootstrap(
            IDENTITY, lambda _: {"state": "MISSING_PERMISSION"},
            independent_tasks=[task("qa")])
        changed = dict(IDENTITY, mainSha="f" * 40)
        with self.assertRaisesRegex(graph.RecoveryHold,
                                    "BSA468_OLD_CASE_OR_MAIN_REPLAY"):
            graph.finite_bootstrap(
                changed, lambda _: {"state": "MISSING_PERMISSION"},
                prior=previous, independent_tasks=[task("qa")])


if __name__ == "__main__":
    unittest.main()
