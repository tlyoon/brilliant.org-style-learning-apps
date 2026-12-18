"""BSA495 scans genuine durable cases without renaming old A107 or sending."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

from app_generator.runtime import bsa465_conditional_codex_invocation as gate
from scripts import bosla_bsa495_successor_recovery as recovery


class BSA495SuccessorTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.state = self.root / "BoslaBSA400"
        self.cases = self.state / gate.PROTECTED_CASE_DIR
        self.cases.mkdir(parents=True)
        self.main = "a" * 40
        self.report = {"currentMainSha": self.main, "scientificAccepted": 106,
                       "newAcademicAdmissions": 0, "publicationAuthorized": False}
        self.old = self.case("b" * 64, "c" * 64)
        self.fact = {"status": "SAME", "canonicalTaskId": "b" * 64,
                     "mayReplayOriginalCase": False,
                     "maySelectDifferentSourceBoundTask": True}
        self.plan = {"status": gate.STATUS_UNCERTAIN,
                     "nextAction": "RECONCILE_PREVIOUS_REVISION_SAME_CANONICAL_TASK",
                     "sourceMainSha": self.main, "caseSha256": self.old,
                     "canonicalTaskId": "b" * 64}
        self.receipt = (self.root / "BoslaBSA494" / "reconciled" /
                        ("task-" + self.old + ".json"))
        self.receipt.parent.mkdir(parents=True)
        self.receipt.write_text(json.dumps(self.fact))
        self.disjoint = set()
        self.read_count = 106
        self.decisions = []

    def case(self, task, source, **overrides):
        case = {"schemaVersion": 1, "currentProtectedMainSha": self.main,
                "academicAcceptedBefore": 106, "newAcademicAdmissions": 0,
                "studentPublicationAuthorized": False, "rawModelCodeMayExecute": False,
                "newProviderCalls": 0, "requiresNewSourceCodePR": True,
                "dependencyClass": "ENGINEERING_REPAIR_REQUIRED",
                "observedRootCause": "ORIGINAL_HANDLER_UNRESOLVED",
                "normalHandlerExecutionVerified": True,
                "historicalRegisteredRemedyIds": [],
                "canonicalTaskId": task, "originalSourceSha256": source,
                **overrides}
        digest = gate.sha(case)
        (self.cases / ("case-" + digest + ".json")).write_text(json.dumps(case))
        return digest

    def inspect(self, **kw):
        if kw["case_sha"] == self.old:
            return dict(self.fact)
        return {"status": "DISTINCT" if kw["case_sha"] in self.disjoint else "SAME"}

    def decide(self, report):
        digest = report["automaticStructuralRepair"]["caseSha256"]
        self.decisions.append(digest)
        return {"status": gate.STATUS_DISABLED, "caseSha256": digest,
                "sourceMainSha": self.main, "codexLaunchPerformed": False,
                "newAcademicAdmissions": 0, "studentPublicationAuthorized": False}

    def read(self, path, limit):
        if path.is_symlink() or not 0 < path.stat().st_size <= limit:
            raise ValueError("UNSAFE")
        return json.loads(path.read_text())

    def run_scan(self):
        return recovery.find_successor(
            root=self.root, state_dir=self.state, report=self.report, plan=self.plan,
            decide=self.decide, read=self.read,
            cross=SimpleNamespace(SAME_TASK="SAME", DISTINCT_OK="DISTINCT",
                                  inspect=self.inspect),
            signed_read=lambda p: {"verifiedCount": self.read_count})

    def test_historical_same_task_preserved_when_no_distinct_case(self):
        selected, info = self.run_scan()
        self.assertEqual(selected, self.plan)
        self.assertEqual(info["status"], "BSA495_NO_DISTINCT_VERIFIED_SUCCESSOR")
        self.assertEqual(self.decisions, [])

    def test_distinct_verified_existing_case_routes_to_real_selector(self):
        new = self.case("d" * 64, "e" * 64)
        self.disjoint.add(new)
        selected, info = self.run_scan()
        self.assertEqual(selected["caseSha256"], new)
        self.assertEqual(info["status"], "BSA495_DISTINCT_SUCCESSOR_SELECTED")
        self.assertEqual(self.decisions, [new])
        self.assertFalse(info["newCodeWorkerStarted"])
        self.assertEqual(info["newModelRequests"], 0)

    def test_renamed_same_source_never_reaches_selector(self):
        self.case("d" * 64, "c" * 64)
        self.run_scan()
        self.assertEqual(self.decisions, [])

    def test_missing_original_deferral_still_reconciles_first(self):
        self.receipt.unlink()
        selected, info = self.run_scan()
        self.assertEqual(selected, self.plan)
        self.assertEqual(info["status"], "BSA495_COMPLETE_ORIGINAL_NO_REPLAY_RECONCILIATION")

    def test_tampered_original_quarantine_fails_closed(self):
        self.receipt.write_text(json.dumps({**self.fact, "mayReplayOriginalCase": True}))
        with self.assertRaisesRegex(ValueError, "PROOF_CHANGED"):
            self.run_scan()

    def test_signed_frontier_change_fails_closed(self):
        self.read_count = 107
        with self.assertRaisesRegex(ValueError, "FRONTIER_CHANGED"):
            self.run_scan()

    def test_multiple_disjoint_cases_select_only_one_deterministically(self):
        self.disjoint.add(self.case("d" * 64, "e" * 64))
        self.disjoint.add(self.case("f" * 64, "9" * 64))
        selected, info = self.run_scan()
        self.assertEqual(selected["caseSha256"], min(self.disjoint))
        self.assertEqual(info["status"], "BSA495_DISTINCT_SUCCESSOR_SELECTED")
        self.assertEqual(info["verifiedDistinctCandidates"], 2)
        self.assertEqual(self.run_scan()[0], selected)

    def test_existing_handoff_prevents_competing_case(self):
        new = self.case("d" * 64, "e" * 64)
        self.disjoint.add(new)
        folder = self.root / "BoslaBSA489" / "requests"
        folder.mkdir(parents=True)
        request = {"protectedMainSha": self.main, "caseSha256": self.old}
        (folder / ("request-" + gate.sha(request) + ".json")).write_text(json.dumps(request))
        selected, info = self.run_scan()
        self.assertEqual(selected, self.plan)
        self.assertEqual(self.decisions, [])


if __name__ == "__main__":
    unittest.main()
