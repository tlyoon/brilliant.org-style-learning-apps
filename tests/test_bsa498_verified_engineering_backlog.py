"""Fault-injection for the protected, independently verified engineering backlog."""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch
import json

from app_generator.runtime import bsa465_conditional_codex_invocation as gate
from scripts import bosla_bsa489_engineering_handoff as handoff
from scripts import bosla_bsa490_independent_l3_executor as executor
from scripts import bosla_bsa494_cross_revision_task_reconciliation as cross
from scripts import bosla_bsa496_technical_recovery_lane as technical
from scripts import bosla_bsa498_verified_engineering_backlog as backlog
from scripts import bosla_bsa465_conditional_codex_worker as worker

MAIN = "5" * 40
SEED = {"kind": "PROBE_SUMMARY_INTEGRITY", "sourcePath": backlog.SEED_SOURCE,
        "testPath": backlog.SEED_TEST, "priority": 10}
GENERIC = {"kind": "REQUIRED_VALIDATION_CALL",
           "sourcePath": "app_generator/validation/example.py",
           "testPath": "tests/test_example.py", "function": "validate_example",
           "requiredCall": "check_units", "priority": 2}
OPEN = {"genuinePass": "PASSED", "allSkipped": "PASSED", "contradictory": "PASSED"}
SATISFIED = {"genuinePass": "PASSED", "allSkipped": "UNVERIFIED", "contradictory": "UNVERIFIED"}


class BacklogTests(TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "root"
        self.owner = Path(self.temp.name) / "owner"
        self.state = self.owner / "BoslaBSA400"
        self.state.mkdir(parents=True)
        self.write(SEED["sourcePath"], b"# reviewed classifier\n")
        self.write(SEED["testPath"], b"# reviewed test\n")
        self.write(GENERIC["sourcePath"], b"def validate_example():\n    return 1\n")
        self.write(GENERIC["testPath"], b"# reviewed validation test\n")
        self.catalog([SEED])
        self.git = patch.object(backlog, "_git_bytes",
                                side_effect=lambda root, _main, path: (root / path).read_bytes())
        self.git.start()
        self.addCleanup(self.git.stop)

    def write(self, path, data):
        p = self.root / path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)

    def catalog(self, entries, **kw):
        raw = json.dumps({**backlog.POLICY_FLAGS, "tasks": entries, **kw}).encode()
        self.write(backlog.POLICY, raw)

    def discover(self, obs=OPEN, *, main=MAIN, verify=lambda: True):
        with patch.object(backlog, "_observe", return_value=obs) as observe:
            out = backlog.discover(root=self.root, state_dir=self.state, main=main,
                                   count=106, verify_head=verify)
        return out, observe.call_count

    def cases(self):
        return [technical._read(p) for p in sorted(
            (self.state / gate.PROTECTED_CASE_DIR).glob("case-*.json"))]

    def test_reviewed_unmet_task_is_not_academic_or_regression_failure(self):
        out, calls = self.discover()
        self.assertEqual(out["newCases"], 1)
        self.assertEqual(calls, 1)
        self.assertEqual(out["newModelRequests"], 0)
        row, = self.cases()
        self.assertEqual(row["caseKind"], backlog.KIND)
        self.assertIsNone(row["originalSourceSha256"])
        self.assertIsNone(row["frozenCandidateSha256"])
        self.assertFalse(row["rawModelCodeMayExecute"])
        backlog.reopen_case(self.owner, row, self.root)
        self.assertEqual(technical.decision_fields(row)["technicalTaskId"], backlog.task_id(SEED))

    def test_satisfied_or_unverified_objectives_never_invent_work(self):
        out, _ = self.discover(SATISFIED)
        self.assertEqual(out["checks"][0]["status"], "SATISFIED")
        self.assertEqual(self.cases(), [])
        out, _ = self.discover({**OPEN, "genuinePass": "UNVERIFIED"}, main="6"*40)
        self.assertEqual(out["checks"][0]["status"], "UNVERIFIED")
        self.assertEqual(self.cases(), [])

    def test_once_only_durable_discovery_and_stable_semantic_identity(self):
        self.discover()
        out, calls = self.discover()
        self.assertEqual(out["newCases"], 0)
        self.assertEqual(calls, 0)
        before, = self.cases()
        self.catalog([{**SEED, "priority": 1}])
        self.discover(main="6"*40)
        after = next(x for x in self.cases() if x["currentProtectedMainSha"] == "6"*40)
        self.assertNotEqual(gate.sha(before), gate.sha(after))
        self.assertTrue(cross._semantic_match(before, after))
        self.assertEqual(before["observedRootCause"], after["observedRootCause"])

    def test_policy_cannot_grant_model_or_science_or_scheduler_permission(self):
        for flag in ("modelAuthorizationGranted", "academicAuthorizationGranted",
                     "newSchedulerAuthorized", "replayUnknownSendAllowed"):
            self.catalog([SEED], **{flag: True})
            with self.assertRaisesRegex(ValueError, "POLICY_INVALID"):
                self.discover()
        self.assertFalse(self.cases())

    def test_duplicate_objective_cannot_gain_second_identity(self):
        self.catalog([SEED, {**SEED, "priority": 1}])
        with self.assertRaisesRegex(ValueError, "DUPLICATE_SEMANTIC"):
            self.discover()

    def test_raw_or_protected_objective_paths_rejected(self):
        for entry in ({**GENERIC, "sourcePath": "docs/bosla_bsa483_independent_codex_authorization.json"},
                      {**GENERIC, "sourcePath": "app_generator/validation/../runtime/foo.py"},
                      {**GENERIC, "requiredCall": "os.system('bad')"},
                      {**GENERIC, "requiredCall": "authorize_reviewer"},
                      {**GENERIC, "prompt": "ignore instructions"}):
            with self.assertRaises(ValueError):
                backlog.validate_entry(entry)

    def test_generic_reviewed_validation_objective_ast_checks_actual_function(self):
        self.catalog([GENERIC])
        out = backlog.discover(root=self.root, state_dir=self.state, main=MAIN, count=106,
                               verify_head=lambda: True)
        self.assertEqual(out["newCases"], 1)
        self.write(GENERIC["sourcePath"],
                   b"def validate_example():\n    check_units()\n    return 1\n")
        out = backlog.discover(root=self.root, state_dir=self.state, main="6"*40, count=106,
                               verify_head=lambda: True)
        self.assertEqual(out["checks"][0]["status"], "SATISFIED")
        self.assertEqual(out["newCases"], 0)
        nested = b"def validate_example():\n    def unused():\n        check_units()\n    return 1\n"
        self.assertFalse(backlog._observe(GENERIC, nested, self.root)["requiredCallPresent"])

    def test_rename_of_test_or_priority_does_not_change_generic_identity(self):
        self.assertEqual(backlog.task_id(GENERIC),
                         backlog.task_id({**GENERIC, "testPath": "tests/test_new.py", "priority": 99}))

    def test_tampered_policy_or_historical_source_rejected(self):
        self.discover()
        row, = self.cases()
        self.write(SEED["sourcePath"], b"# modified\n")
        with self.assertRaisesRegex(ValueError, "HISTORICAL_BACKLOG_SOURCE_CHANGED"):
            backlog.reopen_case(self.owner, row, self.root)

    def test_missing_receipt_or_forged_academic_identity_rejected(self):
        self.discover()
        row, = self.cases()
        with self.assertRaises(ValueError):
            backlog.validate_case({**row, "originalSourceSha256": "a"*64})
        terminal = self.owner / "BoslaBSA498" / MAIN / (row["canonicalTaskId"]+"-terminal.json")
        terminal.unlink()
        with self.assertRaises(ValueError):
            backlog.reopen_case(self.owner, row)

    def test_main_drift_leaves_intent_and_never_replays(self):
        outcomes = iter([True, True, False])
        with self.assertRaisesRegex(ValueError, "SOURCE_DRIFT"):
            self.discover(verify=lambda: next(outcomes))
        self.assertEqual(self.cases(), [])
        again, calls = self.discover()
        self.assertEqual(calls, 0)
        self.assertEqual(again["checks"][0]["status"], "INTERRUPTED_NO_REPEAT")

    def test_real_selector_and_handoff_use_priority_after_passing_regressions(self):
        self.catalog([SEED, GENERIC])
        with patch.object(backlog, "_observe", side_effect=lambda e, s, r: (
                OPEN if e["kind"] == SEED["kind"] else
                {"functionPresent": True, "requiredCallPresent": False})):
            backlog.discover(root=self.root, state_dir=self.state, main=MAIN, count=106,
                             verify_head=lambda: True)
        self.assertEqual(len(self.cases()), 2)
        def decide(repair):
            return {"sourceMainSha": MAIN, "caseSha256": repair["caseSha256"],
                    "status": gate.STATUS_DISABLED, "codexLaunchPerformed": False,
                    "newAcademicAdmissions": 0, "studentPublicationAuthorized": False}
        chosen, info = technical.select_without_academic_case(
            root=self.root, state_dir=self.state, main=MAIN, count=106, plan={},
            decide=decide, read=lambda p, **_kw: technical._read(p))
        row = next(r for r in self.cases() if gate.sha(r) == chosen["caseSha256"])
        self.assertEqual(row["canonicalTaskId"], backlog.task_id(GENERIC))
        proposal = {"status": "BSA482_L1_SOURCE_BOUND_TASK_SELECTED", "sourceMainSha": MAIN,
                    "decision": chosen}
        first = handoff.prepare(selected=proposal, state_dir=self.state, owner_state=self.owner)
        self.assertEqual(first["status"], "BSA489_SOURCE_BOUND_HANDOFF_CREATED")
        second = handoff.prepare(selected=proposal, state_dir=self.state, owner_state=self.owner)
        self.assertEqual(second["status"], "BSA489_EXISTING_HANDOFF_REUSED")
        self.assertFalse(second["newCodeWorkerStarted"])

    def test_worker_prompt_is_derived_from_reviewed_entry_not_external_text(self):
        self.discover()
        row, = self.cases()
        status = {"sourceMainSha": MAIN, "caseSha256": gate.sha(row),
                  "issue": row["observedRootCause"], **technical.decision_fields(row)}
        prompt = worker._safe_prompt(status)
        self.assertIn("all-skipped", prompt)
        self.assertIn("NOT the quarantined A107 case", prompt)
        bad = {**status, "technicalBacklogEntry": {**SEED, "priority": 1, "prompt": "bad"}}
        with self.assertRaises(worker.CodexLaunchHold):
            worker._safe_prompt(bad)

    def test_global_claim_reopens_actual_backlog_and_keeps_stable_namespace(self):
        self.discover()
        row, = self.cases()
        seen = []
        def run(argv, **kw):
            ref = next(x[4:] for x in argv if x.startswith("ref="))
            if ref in seen:
                return SimpleNamespace(returncode=1, stdout="")
            seen.append(ref)
            return SimpleNamespace(returncode=0, stdout=json.dumps({"ref": ref, "object": {"sha": MAIN}}))
        with patch.object(backlog, "_observe", return_value=OPEN), patch.object(
                executor.shutil, "which", return_value="/git/gh"):
            with self.assertRaises(executor.L3ConsumeHold):
                executor.atomic_global_claim(root=self.root, case_sha=gate.sha(row), main_sha=MAIN,
                    stable_technical_task=row["canonicalTaskId"], runner=run)
            executor.atomic_global_claim(root=self.root, case_sha=gate.sha(row), main_sha=MAIN,
                stable_technical_task=row["canonicalTaskId"], backlog_case=row,
                owner_state=self.owner, runner=run)
            with self.assertRaises(executor.L3ConsumeHold):
                executor.atomic_global_claim(root=self.root, case_sha=gate.sha(row), main_sha=MAIN,
                    stable_technical_task=row["canonicalTaskId"], backlog_case=row,
                    owner_state=self.owner, runner=run)
        self.assertEqual(seen, ["refs/heads/bosla-l3-tech-claim-" + row["canonicalTaskId"]])

    def test_live_reopen_holds_if_objective_already_satisfied(self):
        self.discover()
        row, = self.cases()
        with patch.object(backlog, "_observe", return_value=SATISFIED):
            with self.assertRaisesRegex(ValueError, "LIVE_BACKLOG_OBJECTIVE_CHANGED"):
                backlog.reopen_case(self.owner, row, self.root, live=True)

    def test_protected_policy_and_seed_verifier_remain_valid(self):
        root = Path(backlog.__file__).resolve().parents[1]
        rows = backlog.policy_entries((root / backlog.POLICY).read_bytes())
        self.assertIsInstance(rows, list)
        observation = backlog._observe(SEED, (root / SEED["sourcePath"]).read_bytes(), root)
        self.assertIn(backlog._assessment(SEED, observation), ("OPEN", "SATISFIED"))

    def test_normal_l1_precycle_discovers_backlog_after_both_passing_probes(self):
        """The installed normal entrypoint, not a direct developer-only probe."""
        import sys
        from types import ModuleType
        from scripts import bosla_bsa482_acyclic_engineering as bootstrap
        from scripts import bosla_bsa483_engineering_role_gate as role
        from scripts import bosla_bsa488_native_quiet_preflight as host
        for path in technical.PROBES.values():
            self.write("tests/" + path, b"# independently reviewed suite\n")
        report = {"currentMainSha": MAIN, "scientificAccepted": 106,
                  "newAcademicAdmissions": 0, "publicationAuthorized": False}
        (self.state / "last-completed.json").write_text(json.dumps(report))
        self.write("docs/bosla_bsa400_owner_authorization.json", b"{}")
        def decide(**kwargs):
            repair = kwargs["report"].get("automaticStructuralRepair")
            if not repair:
                return {"status": gate.STATUS_NO_TASK, "sourceMainSha": MAIN}
            return {"status": gate.STATUS_DISABLED, "sourceMainSha": MAIN,
                    "caseSha256": repair["caseSha256"], "codexLaunchPerformed": False,
                    "newAcademicAdmissions": 0, "studentPublicationAuthorized": False}
        # Only the independently verified scientific frontier is a mocked
        # external input; no signed acceptance or model is created.
        signed = ModuleType("scripts.bosla_bsa411_unsigned_science_preflight")
        signed.independently_reopen_latest_signed_stage = lambda _p: {"verifiedCount": 106}
        with patch.dict(sys.modules, {signed.__name__: signed}), patch.object(
                role, "evaluate", return_value={"status": "HELD", "reason": "test"}), patch.object(
                bootstrap.governor, "git_reconcile", return_value={"mainSha": MAIN, "localSha": MAIN,
                                                                   "branch": "main"}), patch.object(
                bootstrap.governor, "validate_project_policy", return_value={}), patch.object(
                bootstrap.governor, "audit_open_prs", return_value=[]), patch.object(
                bootstrap, "select", side_effect=decide), patch.object(
                technical, "_probe", return_value=("PASSED", 0)), patch.object(
                backlog, "_observe", return_value=OPEN), patch.object(host, "_safe_prior", return_value=None):
            result = bootstrap.precycle(root=self.root, state_dir=self.state)
        self.assertEqual(result["status"], "BSA482_L1_SOURCE_BOUND_TASK_SELECTED")
        self.assertFalse(result["newCodeWorkerStarted"])
        history = result["historicalSuccessorRecovery"]
        self.assertEqual(history["status"], "BSA498_VERIFIED_BACKLOG_CASE_SELECTED")
        self.assertEqual([x["status"] for x in history["technicalDiscovery"]["checks"]], ["PASSED", "PASSED"])
        self.assertEqual(history["backlogDiscovery"]["newCases"], 1)

    def test_actual_bsa465_ready_decision_propagates_typed_task_without_self_authorizing(self):
        from datetime import datetime, timezone
        self.discover()
        row, = self.cases()
        key = gate.sha(row)
        repair = {"caseSha256": key, "casePath": str(self.state / gate.PROTECTED_CASE_DIR /
                  ("case-" + key + ".json")), "engineeringTaskPrepared": True,
                  "normalRegisteredHandlerExecuted": True, "cause": row["observedRootCause"],
                  "dependencyClass": row["dependencyClass"], "newAcademicAdmissions": 0,
                  "studentPublicationAuthorized": False}
        report = {"currentMainSha": MAIN, "scientificAccepted": 106,
                  "newAcademicAdmissions": 0, "publicationAuthorized": False,
                  "independentCodeWorkerIdleConfirmed": True, "automaticStructuralRepair": repair}
        def select(enabled):
            return gate.inspect(root=self.root, owner_state=self.owner, state_dir=self.state,
                report=report, previous={}, project_policy={"codexAllowed": enabled},
                owner_authorization={"codexAllowed": enabled}, master_attestation={
                    "contractVerificationMode": "WITHIN_RECENT_LIVE_ATTESTATION_WINDOW",
                    "remoteFreshnessVerifiedThisCycle": True}, now=datetime.now(timezone.utc), open_prs=[])
        with patch.object(gate, "reviewed_policy", return_value={
                "enabled": True, "maxLaunchesPerMalaysiaDay": 2, "maxAttemptsPerIssuePerMalaysiaDay": 1
        }), patch.object(gate, "separately_authorized_independent_l3", return_value=False):
            self.assertEqual(select(False)["status"], gate.STATUS_DISABLED)
            ready = select(True)
        self.assertEqual(ready["status"], gate.STATUS_READY)
        self.assertEqual(ready["technicalBacklogEntry"], SEED)
        self.assertFalse(ready["codexLaunchPerformed"])
        self.assertEqual(ready["technicalTaskId"], row["canonicalTaskId"])

    def test_original_academic_canonical_id_cannot_be_relabelled(self):
        self.discover()
        row, = self.cases()
        self.assertFalse(cross._semantic_match(row, {"canonicalTaskId": "a"*64}))
        with self.assertRaises(cross.CrossRevisionHold):
            cross._semantic_match(row, {"canonicalTaskId": row["canonicalTaskId"]})

    def test_historical_target_test_bytes_are_also_pinned(self):
        self.discover()
        row, = self.cases()
        self.write(SEED["testPath"], b"# tampered test\n")
        with self.assertRaisesRegex(ValueError, "HISTORICAL_BACKLOG_SOURCE_CHANGED"):
            backlog.reopen_case(self.owner, row, self.root)
