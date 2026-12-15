"""Historical regression: an exhausted repair must not be selected forever."""
from __future__ import annotations
import unittest
from pathlib import Path
from unittest.mock import patch
from datetime import datetime, timezone

from app_generator.runtime import bsa465_conditional_codex_invocation as selector
from scripts import bosla_bsa482_acyclic_engineering as bootstrap


class BSA482AcyclicRepairTests(unittest.TestCase):
    def setUp(self):
        self.main = "a" * 40
        self.case_sha = "b" * 64
        self.repair = {
            "caseSha256": self.case_sha,
            "engineeringTaskPrepared": True,
            "cause": "AUTHORIZED_A107_GEMINI_SOURCE_REVIEW_TRANSPORT_MISSING",
            "normalRegisteredHandlerExecuted": True,
            "dependencyClass": "ENGINEERING_REPAIR_REQUIRED",
            "newAcademicAdmissions": 0,
            "studentPublicationAuthorized": False,
        }
        self.case = {
            "historicalRegisteredRemedyIds": ["BSA-20261212-459"],
            "normalHandlerExecutionVerified": True,
            "requiresNewSourceCodePR": True,
            "registeredIncidentId": "BSA-20261212-459",
            "observedRootCause": self.repair["cause"],
        }
        self.report = {
            "currentMainSha": self.main, "scientificAccepted": 106,
            "newAcademicAdmissions": 0, "publicationAuthorized": False,
            "automaticStructuralRepair": self.repair,
        }

    def _decide(self, project=None, owner=None, attestation=None):
        with patch.object(selector, "reviewed_policy", return_value={
                "enabled": False, "maxLaunchesPerMalaysiaDay": 0,
                "maxAttemptsPerIssuePerMalaysiaDay": 0}), patch.object(
                selector, "_verified_case", return_value=self.case):
            return selector.inspect(root=Path("/tmp"), owner_state=Path("/tmp"),
                state_dir=Path("/tmp"), report=self.report, previous={},
                project_policy=project or {"codexAllowed": False},
                owner_authorization=owner or {"codexAllowed": False},
                master_attestation=attestation or {}, now=datetime.now(timezone.utc),
                open_prs=[])

    def test_exhausted_registered_handler_does_not_loop_back_to_known_remedy(self):
        outcome = self._decide()
        self.assertEqual(outcome["status"], selector.STATUS_DISABLED)
        self.assertEqual(outcome["caseSha256"], self.case_sha)
        self.assertFalse(outcome["codexLaunchPerformed"])

    def test_unexecuted_historical_handler_is_still_reused(self):
        self.case["normalHandlerExecutionVerified"] = False
        self.assertEqual(self._decide()["status"], selector.STATUS_KNOWN)

    def test_case_without_new_source_pr_is_known_remedy(self):
        self.case["requiresNewSourceCodePR"] = False
        self.assertEqual(self._decide()["status"], selector.STATUS_KNOWN)

    def test_different_root_cause_does_not_claim_exhaustion(self):
        self.repair["cause"] = "OTHER"
        self.assertEqual(self._decide()["status"], selector.STATUS_KNOWN)

    def test_no_auto_launch_even_when_case_is_actionable(self):
        actual = self._decide(project={"codexAllowed": True},
                owner={"codexAllowed": True},
                attestation={"contractVerificationMode": "WITHIN_RECENT_LIVE_ATTESTATION_WINDOW",
                             "remoteFreshnessVerifiedThisCycle": True})
        self.assertEqual(actual["status"], selector.STATUS_DISABLED)
        self.assertEqual(actual["newCodexCalls"], 0)

    def test_l1_rejects_stale_main_independently_of_l2(self):
        with self.assertRaisesRegex(ValueError, "BSA482_STALE"):
            bootstrap.select(root=Path("/tmp"), state_dir=Path("/tmp"),
                             report=self.report, current_main_sha="c"*40)

    def test_l1_does_not_import_bsa400_or_launch_model(self):
        with patch.object(bootstrap.governor, "git_reconcile",
                          return_value={"localSha": self.main, "mainSha": self.main,
                                        "branch": "main"}):
            result = bootstrap.precycle(root=Path("/tmp"), state_dir=Path("/tmp/absent"))
        self.assertFalse(result["newCodeWorkerStarted"])
        self.assertFalse(result["codexInvoked"])
        self.assertIn("BSA482_", result["reason"])

    def test_l1_recovers_independently_without_running_l2(self):
        import json
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as tmp:
            state = Path(tmp)
            folder = state / "bsa460-recovery-cases"
            folder.mkdir()
            case = {
                "currentProtectedMainSha": self.main,
                "academicAcceptedBefore": 106,
                "dependencyClass": "ENGINEERING_REPAIR_REQUIRED",
                "requiresNewSourceCodePR": True,
                "normalHandlerExecutionVerified": True,
                "newAcademicAdmissions": 0,
                "studentPublicationAuthorized": False,
                "rawModelCodeMayExecute": False,
                "observedRootCause": self.repair["cause"],
            }
            h = selector.sha(case)
            (folder / ("case-" + h + ".json")).write_text(
                json.dumps(case), encoding="utf8")
            with patch("scripts.bosla_bsa411_unsigned_science_preflight."
                       "independently_reopen_latest_signed_stage",
                       return_value={"verifiedCount": 106, "sourceHead": "c"*40}):
                found = bootstrap.recover_without_l2(
                    state_dir=state, main_sha=self.main, private=state)
            self.assertTrue(found["recoveredIndependentlyOfL2"])
            self.assertEqual(found["automaticStructuralRepair"]["caseSha256"], h)
            self.assertEqual(found["scientificAccepted"], 106)

    def test_l1_rejects_ambiguous_current_cases_without_looping(self):
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as tmp:
            path = Path(tmp)
            (path / "bsa460-recovery-cases").mkdir()
            with patch("scripts.bosla_bsa411_unsigned_science_preflight."
                       "independently_reopen_latest_signed_stage",
                       return_value={"verifiedCount": 106, "sourceHead": "c"*40}):
                with self.assertRaisesRegex(ValueError, "CASE_COUNT_0"):
                    bootstrap.recover_without_l2(
                        state_dir=path, main_sha=self.main, private=path)

    def test_l1_source_contains_standalone_entry_and_no_bsa400_import(self):
        from pathlib import Path
        module = Path(bootstrap.__file__).read_text(encoding="utf8")
        self.assertIn("def main(argv:", module)
        self.assertNotIn("from scripts.bosla_bsa400_continuation_supervisor import", module)

    def test_l1_engineering_decision_precedes_refresh_for_independent_lanes(self):
        entry = (Path(__file__).resolve().parents[1] /
                 "scripts/bosla_bsa449_windowless_supervisor.py").read_text(encoding="utf8")
        self.assertLess(entry.index("record[\"independentEngineeringBootstrap\"]"),
                        entry.index("recovery = postmerge_precycle("))

    def test_l1_source_failure_does_not_block_bsa475_recovery(self):
        entry = (Path(__file__).resolve().parents[1] /
                 "scripts/bosla_bsa449_windowless_supervisor.py").read_text(
                     encoding="utf8")
        self.assertIn("BSA482_L1_UNAVAILABLE_OTHER_LANES_CONTINUE", entry)
        self.assertLess(entry.index("BSA482_L1_UNAVAILABLE_OTHER_LANES_CONTINUE"),
                        entry.index("recovery = postmerge_precycle("))

    def test_l1_real_invocation_preserves_mocked_bsa449_injections(self):
        import inspect
        source = inspect.getsource(bootstrap.governor.git_reconcile)
        self.assertIn("git", source)
        entry = (Path(__file__).resolve().parents[1] /
                 "scripts/bosla_bsa449_windowless_supervisor.py").read_text(encoding="utf8")
        self.assertIn("if controller_main is None and postmerge_precycle is None:", entry)


if __name__ == "__main__":
    unittest.main()
