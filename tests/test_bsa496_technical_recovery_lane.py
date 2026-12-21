"""BSA496: independently evidenced technical tasks, no academic replay."""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from app_generator.runtime import bsa465_conditional_codex_invocation as gate
from scripts import bosla_bsa496_technical_recovery_lane as technical
from scripts import bosla_bsa494_cross_revision_task_reconciliation as cross
from scripts import bosla_bsa465_conditional_codex_worker as worker

MAIN = "2" * 40
GOOD = SimpleNamespace(returncode=0, stderr="Ran 8 tests in 0.1s\n\nOK\n")
FAILED = SimpleNamespace(returncode=1, stderr="Ran 8 tests in 0.1s\n\nFAILED (failures=1)\n")
ERROR = SimpleNamespace(returncode=1, stderr="Ran 1 test in 0.1s\n\nFAILED (errors=1)\n")


class TechnicalRecoveryTests(TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "repo"
        self.owner = Path(self.temp.name) / "owner"
        self.state = self.owner / "BoslaBSA400"
        (self.root / "tests").mkdir(parents=True)
        self.state.mkdir(parents=True)
        for test in technical.PROBES.values():
            (self.root / "tests" / test).write_text("# reviewed test suite\n")
        self.calls = []

    def run_probe(self, outcomes, main=MAIN, count=106, verify=lambda: True):
        outcomes = iter(outcomes)
        def runner(argv, **kwargs):
            self.calls.append((argv, kwargs))
            return next(outcomes)
        return technical.discover(root=self.root, state_dir=self.state,
            main=main, count=count, verify_head=verify, runner=runner)

    def cases(self):
        return [technical._read(p) for p in sorted(
            (self.state / "bsa460-recovery-cases").glob("case-*.json"))]

    def test_two_distinct_verified_regressions_no_academic_identity(self):
        out = self.run_probe([FAILED, FAILED])
        self.assertEqual(out["newCases"], 2)
        self.assertFalse(out["newCodeWorkerStarted"])
        self.assertEqual(out["newModelRequests"], 0)
        first, second = self.cases()
        self.assertFalse(cross._semantic_match(first, second))
        for row in (first, second):
            self.assertIsNone(row["originalSourceSha256"])
            self.assertIsNone(row["frozenCandidateSha256"])
            technical.reopen_case(self.owner, row)
            self.assertFalse(cross._semantic_match(
                row, {"canonicalTaskId": "a" * 64}))
        self.assertEqual(len(self.calls), 2)
        self.assertEqual(self.calls[0][0][-3:], ["tests", "-p", list(technical.PROBES.values())[0]])

    def test_repeat_same_head_never_reexecutes_or_recreates_case(self):
        self.run_probe([FAILED, GOOD])
        old = self.cases()
        result = self.run_probe([])
        self.assertEqual(self.cases(), old)
        self.assertEqual(result["newCases"], 0)
        self.assertEqual(len(self.calls), 2)

    def test_changed_head_never_changes_semantic_identity(self):
        self.run_probe([FAILED, GOOD])
        before = self.cases()[0]
        self.run_probe([FAILED, GOOD], main="3" * 40, count=107)
        after = next(row for row in self.cases() if row["currentProtectedMainSha"] == "3"*40)
        self.assertTrue(cross._semantic_match(before, after))
        self.assertNotEqual(gate.sha(before), gate.sha(after))

    def test_clean_and_environment_error_do_not_invent_a_task(self):
        result = self.run_probe([GOOD, ERROR])
        self.assertEqual(result["newCases"], 0)
        self.assertEqual(self.cases(), [])
        self.assertEqual(result["checks"][1]["status"], "UNVERIFIED")

    def test_no_tests_run_is_not_pass_or_repair(self):
        result = self.run_probe([SimpleNamespace(returncode=0, stderr="Ran 0 tests in 0.0s\nOK"), GOOD])
        self.assertEqual(result["checks"][0]["status"], "UNVERIFIED")
        self.assertFalse(self.cases())

    def test_forged_technical_case_with_academic_source_rejected(self):
        self.run_probe([FAILED, GOOD])
        row = self.cases()[0]
        row["originalSourceSha256"] = "a" * 64
        with self.assertRaisesRegex(ValueError, "UNVERIFIED_TECHNICAL"):
            technical.validate_case(row)

    def test_missing_original_terminal_cannot_be_dispatched(self):
        self.run_probe([FAILED, GOOD])
        row = self.cases()[0]
        folder = self.owner / "BoslaBSA496" / MAIN
        (folder / (row["observedRootCause"] + "-terminal.json")).unlink()
        with self.assertRaises(ValueError):
            technical.reopen_case(self.owner, row)

    def test_tampered_evidence_and_identity_rejected(self):
        self.run_probe([FAILED, GOOD])
        row = self.cases()[0]
        row["canonicalTaskId"] = "b"*64
        with self.assertRaises(ValueError):
            technical.reopen_case(self.owner, row)
        row = self.cases()[0]
        row["technicalRegressionEvidence"]["failureCount"] = 2
        with self.assertRaises(ValueError):
            technical.reopen_case(self.owner, row)

    def test_main_drift_stops_after_probe_and_intent_not_replayed(self):
        checks = iter([True, False])
        with self.assertRaisesRegex(ValueError, "SOURCE_DRIFT"):
            self.run_probe([FAILED], verify=lambda: next(checks))
        self.assertFalse(self.cases())
        again = self.run_probe([GOOD])
        self.assertEqual(again["checks"][0]["status"], "INTERRUPTED_NO_REPEAT")
        self.assertFalse(self.cases())

    def test_cross_domain_id_collision_rejected(self):
        self.run_probe([FAILED, GOOD])
        row = self.cases()[0]
        with self.assertRaisesRegex(cross.CrossRevisionHold, "CROSS_DOMAIN"):
            cross._semantic_match(row, {"canonicalTaskId": row["canonicalTaskId"]})

    def test_explicit_technical_prompt_binds_allowlisted_probe(self):
        self.run_probe([FAILED, GOOD])
        row = self.cases()[0]
        decision = {"sourceMainSha": MAIN, "caseSha256": gate.sha(row),
                    "issue": row["observedRootCause"],
                    "technicalCaseKind": technical.KIND,
                    "technicalProbePath": row["technicalRegressionEvidence"]["testPath"],
                    "technicalTaskId": row["canonicalTaskId"]}
        text = worker._safe_prompt(decision)
        self.assertIn("NOT the A107 task", text)
        self.assertIn(decision["technicalProbePath"], text)
        decision["technicalProbePath"] = "../private.txt"
        with self.assertRaises(worker.CodexLaunchHold):
            worker._safe_prompt(decision)

    def test_native_case_gate_reopens_real_technical_receipt(self):
        self.run_probe([FAILED, GOOD])
        row = self.cases()[0]
        sha = gate.sha(row)
        repair = {"caseSha256": sha, "casePath": str(self.state /
                  "bsa460-recovery-cases" / ("case-" + sha + ".json")),
                  "engineeringTaskPrepared": True, "dependencyClass": row["dependencyClass"],
                  "newAcademicAdmissions": 0, "studentPublicationAuthorized": False}
        self.assertEqual(gate._verified_case(self.state, repair, MAIN, 106), row)
        (self.owner / "BoslaBSA496" / MAIN /
            (row["observedRootCause"] + "-terminal.json")).unlink()
        with self.assertRaises(gate.ConditionalCodexHold):
            gate._verified_case(self.state, repair, MAIN, 106)

    def test_independent_selection_with_no_academic_case_and_one_handoff(self):
        from scripts import bosla_bsa489_engineering_handoff as handoff
        self.run_probe([FAILED, FAILED])
        def git_read(argv, **kwargs):
            relative = argv[-1].split(":", 1)[1]
            return SimpleNamespace(returncode=0, stdout=(self.root / relative).read_text())
        def decide(repair):
            return {"sourceMainSha": MAIN, "caseSha256": repair["caseSha256"],
                    "status": gate.STATUS_DISABLED, "codexLaunchPerformed": False,
                    "newAcademicAdmissions": 0, "studentPublicationAuthorized": False}
        with patch.object(technical, "run_captured_without_console", git_read):
            chosen, info = technical.select_without_academic_case(
                root=self.root, state_dir=self.state, main=MAIN, count=106,
                plan={}, decide=decide, read=lambda p, **kw: technical._read(p))
            self.assertEqual(info["status"], "BSA496_VERIFIED_TECHNICAL_CASE_SELECTED")
            proposal = {"status": "BSA482_L1_SOURCE_BOUND_TASK_SELECTED",
                        "sourceMainSha": MAIN, "decision": chosen}
            first = handoff.prepare(selected=proposal, state_dir=self.state, owner_state=self.owner)
            self.assertEqual(first["status"], "BSA489_SOURCE_BOUND_HANDOFF_CREATED")
            again, _ = technical.select_without_academic_case(
                root=self.root, state_dir=self.state, main=MAIN, count=106,
                plan={}, decide=decide, read=lambda p, **kw: technical._read(p))
            self.assertEqual(again["caseSha256"], chosen["caseSha256"])
            second = handoff.prepare(selected=proposal, state_dir=self.state, owner_state=self.owner)
            self.assertEqual(second["status"], "BSA489_EXISTING_HANDOFF_REUSED")
            self.assertEqual(len(list((self.owner / "BoslaBSA489" / "requests").glob("*.json"))), 1)
            self.assertFalse(second["newCodeWorkerStarted"])

    def test_technical_case_git_provenance_mismatch_is_held(self):
        self.run_probe([FAILED, GOOD])
        row = self.cases()[0]
        with patch.object(technical, "run_captured_without_console",
                          return_value=SimpleNamespace(returncode=0, stdout="tampered")):
            with self.assertRaisesRegex(ValueError, "HISTORICAL_PROBE_SOURCE_CHANGED"):
                technical.reopen_case(self.owner, row, self.root)

    def test_technical_global_claim_stable_across_heads_preserves_legacy_ref(self):
        import json
        from scripts import bosla_bsa490_independent_l3_executor as executor
        seen = []
        def run(argv, **kwargs):
            ref = next(x[4:] for x in argv if x.startswith("ref="))
            sha = next(x[4:] for x in argv if x.startswith("sha="))
            if ref in seen:
                return SimpleNamespace(returncode=1, stdout="")
            seen.append(ref)
            return SimpleNamespace(returncode=0, stdout=json.dumps(
                {"ref": ref, "object": {"sha": sha}}))
        stable = technical.task_id(next(iter(technical.PROBES)))
        with patch.object(executor.shutil, "which", return_value="/git/gh"):
            executor.atomic_global_claim(root=self.root, case_sha="1"*64, main_sha=MAIN,
                                         stable_technical_task=stable, runner=run)
            with self.assertRaisesRegex(executor.L3ConsumeHold, "ALREADY_EXISTS"):
                executor.atomic_global_claim(root=self.root, case_sha="2"*64, main_sha="3"*40,
                                             stable_technical_task=stable, runner=run)
            executor.atomic_global_claim(root=self.root, case_sha="3"*64, main_sha=MAIN,
                                         runner=run)
        self.assertEqual(seen, ["refs/heads/bosla-l3-tech-claim-" + stable,
                                "refs/heads/bosla-l3-claim-" + "3"*64])

    def test_probe_summary_integrity_rejects_false_passes(self):
        def assess(code, stderr):
            return technical._probe(
                self.root, next(iter(technical.PROBES.values())),
                lambda *a, **kw: SimpleNamespace(returncode=code, stderr=stderr))
        cases = [
            (0, "Ran 8 tests in 0.1s\nOK (skipped=8)\n"),
            (0, "Ran 8 tests in 0.1s\nFAILED (failures=1)\n"),
            (0, "Ran 8 tests in 0.1s\n"),
            (0, "Ran 8 tests in 0.1s\nOK\nFAILED (failures=1)\n"),
            (0, "Ran 8 tests in 0.1s\nRan 1 test in 0.1s\nOK\n"),
            (0, "Ran 8 tests in 0.1s\nOK (skipped=9)\n"),
            (0, "ERROR: fixture\nRan 8 tests in 0.1s\nOK\n"),
            (0, "FAIL: fixture\nRan 8 tests in 0.1s\nOK\n"),
            (0, "Ran 8 tests in 0.1s\nOK\ntrailing contradictory content\n"),
            (1, "Ran 1 test in 0.1s\nFAILED (failures=2)\n"),
            (1, "Ran 8 tests in 0.1s\nFAILED (failures=4, skipped=5)\n"),
            (1, "Ran 8 tests in 0.1s\nOK\n"),
            (1, "Ran 8 tests in 0.1s\nFAILED (errors=1)\n"),
            (0, None),
        ]
        for code, summary in cases:
            with self.subTest(code=code, summary=summary):
                self.assertEqual(assess(code, summary), ("UNVERIFIED", 0))
        self.assertEqual(assess(0, "Ran 8 tests in 0.1s\nOK\n"), ("PASSED", 0))
        self.assertEqual(assess(0, "Ran 8 tests in 0.1s\nOK (skipped=7)\n"),
                         ("PASSED", 0))
        self.assertEqual(assess(1, "Ran 8 tests in 0.1s\nFAILED (failures=2, skipped=6)\n"),
                         ("ASSERTION_FAILED", 2))

    def test_bsa498_seed_observes_actual_corrected_classifier(self):
        from scripts import bosla_bsa498_verified_engineering_backlog as backlog
        entry = {"kind": "PROBE_SUMMARY_INTEGRITY", "sourcePath": backlog.SEED_SOURCE,
                 "testPath": backlog.SEED_TEST, "priority": 10}
        root = Path(technical.__file__).resolve().parents[1]
        observation = backlog._observe(entry, (root / backlog.SEED_SOURCE).read_bytes(), root)
        self.assertEqual(observation, {"genuinePass": "PASSED", "allSkipped": "UNVERIFIED",
                                       "contradictory": "UNVERIFIED"})
        self.assertEqual(backlog._assessment(entry, observation), "SATISFIED")
