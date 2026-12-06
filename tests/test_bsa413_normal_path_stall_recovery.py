"""BSA413: historical idle-success reproduction and adverse architecture controls."""
from __future__ import annotations

import unittest

from app_generator.runtime.v3_autonomous_development_stall_recovery import (
    evaluate_continuation, SIGNATURE,
)

HEAD = "b" * 40


def run(previous=None, count=105, author=False, receipt=None):
    return evaluate_continuation(
        previous=previous or {}, verified_count=count,
        current_main=HEAD, academic_evidence_verified=True,
        author_configured=author, verified_worker_start=receipt,
    )


class BSA413NormalPathStallTests(unittest.TestCase):
    def test_previous_successful_idle_ticks_become_explicit_blocker(self):
        # Real BSA400 reported signed=105, no start, zero recorded blockers.
        historical = {
            "status": "BSA400_SIGNED_ORIGINAL_SOURCE_TASKS_REVERIFIED_NO_CREATIVE_WORKER",
            "scientificAccepted": 105, "nextCreativeCodeWorkerStarted": False,
            "isolatedBlockers": [],
        }
        outcome = run(historical)
        self.assertEqual(outcome["status"], "BSA413_UNRESOLVED_CREATIVE_WORKER_ABSENT")
        self.assertEqual(outcome["architecturalBlocker"]["signature"], SIGNATURE)
        self.assertEqual(outcome["noScienceGainCycles"], 1)
        self.assertFalse(outcome["workerStarted"])
        self.assertEqual(outcome["newAcademicAdmissions"], 0)

    def test_fabricated_worker_config_does_not_start_science(self):
        false_ack = {
            "independentlyVerified": True, "workerKind": "REVIEWED_NON_CODEX_SOURCE_PROOF_AUTHOR",
            "currentMainSha": HEAD, "scientificPredecessorCount": 105,
            "processId": 1234, "liveProcessObserved": True,
        }
        out = run({"scientificAccepted": 105}, author=True, receipt=false_ack)
        self.assertFalse(out["workerStarted"])
        self.assertEqual(out["nextSourceProofJobState"], "BLOCKED_MISSING_AUTHORIZED_CODE_AUTHOR")
        self.assertIsNotNone(out["architecturalBlocker"])
        self.assertEqual(out["paidProviderCalls"], 0)

    def test_repeated_no_gain_escalates_architecture_not_retries(self):
        p = {"scientificAccepted": 105, "noScienceGainCycles": 4}
        v5 = run(p)
        self.assertTrue(v5["stalled"])
        self.assertFalse(v5["architecturalEscalationRequired"])
        p["noScienceGainCycles"] = v5["noScienceGainCycles"]
        v6 = run(p)
        self.assertTrue(v6["architecturalEscalationRequired"])
        self.assertEqual(v6["architecturalBlocker"]["retryDisposition"],
                         "DO_NOT_REPEAT_SOURCE_FREE_TICK_AS_A_CREATIVE_REPAIR")
        self.assertFalse(v6["workerStarted"])

    def test_progress_resets_no_gain_counter(self):
        p = {"scientificAccepted": 105, "noScienceGainCycles": 99}
        advanced = run(p, count=106)
        self.assertEqual(advanced["noScienceGainCycles"], 0)
        self.assertTrue(advanced["academicAcceptanceAdvanced"])
        self.assertEqual(advanced["verifiedHighWater"], 106)
        self.assertFalse(advanced["workerStarted"])

    def test_source_not_independent_does_not_report_signed_advance(self):
        p = {"scientificAccepted": 105}
        out = evaluate_continuation(
            previous=p, verified_count=105, current_main=HEAD,
            academic_evidence_verified=False)
        self.assertEqual(out["status"], "BSA413_SOURCE_RECEIPTS_NOT_INDEPENDENTLY_VERIFIED")
        self.assertEqual(out["newAcademicAdmissions"], 0)
        self.assertFalse(out["workerStarted"])

    def test_rollback_and_malformed_counter_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "ROLLBACK"):
            run({"scientificAccepted": 106}, count=105)
        with self.assertRaisesRegex(ValueError, "STALL_COUNTER"):
            run({"scientificAccepted": 105, "noScienceGainCycles": -1})
        with self.assertRaisesRegex(ValueError, "PROGRESS_OR_MAIN"):
            evaluate_continuation(previous={}, verified_count=True,
                                  current_main=HEAD, academic_evidence_verified=True)

    def test_complete_429_cannot_claim_missing_author_blocker(self):
        out=run({"scientificAccepted": 429}, count=429)
        self.assertEqual(out["status"], "BSA413_ALL_SCIENCE_TASKS_VERIFIED")
        self.assertIsNone(out["architecturalBlocker"])
        self.assertFalse(out["workerStarted"])


if __name__ == "__main__":
    unittest.main()
