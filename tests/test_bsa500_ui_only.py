"""BSA500 UI-only engineering and temporary Codex pause regressions."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
import json

from app_generator.runtime import bsa500_ui_only as ui
from scripts import bosla_bsa498_verified_engineering_backlog as backlog

MAIN = "5" * 40
SEED = {"kind": "PROBE_SUMMARY_INTEGRITY", "sourcePath": backlog.SEED_SOURCE,
        "testPath": backlog.SEED_TEST, "priority": 10}
OPEN = {"genuinePass": "PASSED", "allSkipped": "PASSED", "contradictory": "PASSED"}


class UIOnlyTests(TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "repo"
        self.owner = Path(temp.name) / "owner"
        self.state = self.owner / "BoslaBSA400"
        self.state.mkdir(parents=True)
        self.marker = self.owner / ui.MARKER
        self.marker.parent.mkdir()
        for path, data in (
            (backlog.POLICY, json.dumps({**backlog.POLICY_FLAGS, "tasks": [SEED]})),
            (SEED["sourcePath"], "# reviewed source"),
            (SEED["testPath"], "# reviewed test"),
        ):
            p = self.root / path
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(data, encoding="utf8")
        git = patch.object(backlog, "_git_bytes",
                           side_effect=lambda root, main, path: (root / path).read_bytes())
        git.start()
        self.addCleanup(git.stop)
        observe = patch.object(backlog, "_observe", return_value=OPEN)
        observe.start()
        self.addCleanup(observe.stop)

    def pause(self):
        self.marker.write_text("owner has paused Codex", encoding="utf8")

    def prepare(self, prs=None, verify=lambda: True):
        return ui.prepare_reviewed_ui_handoff(
            root=self.root, state_dir=self.state, main=MAIN, count=106,
            open_prs=[] if prs is None else prs, verify_head=verify)

    def test_absence_preserves_old_permissions_but_any_marker_pauses(self):
        self.assertFalse(ui.codex_paused(self.owner))
        self.pause()
        self.assertTrue(ui.codex_paused(self.owner))
        self.marker.write_bytes(b"")
        self.assertTrue(ui.codex_paused(self.owner))
        self.marker.unlink()
        self.assertFalse(ui.codex_paused(self.owner))
        self.marker.mkdir()
        self.assertTrue(ui.codex_paused(self.owner))

    def test_marker_probe_failure_is_fail_closed(self):
        with patch.object(Path, "lstat", side_effect=PermissionError("unavailable")):
            self.assertTrue(ui.codex_paused(self.owner))

    def test_no_ui_context_when_not_paused(self):
        self.assertEqual(self.prepare()["reason"], "BSA500_UI_ONLY_MODE_NOT_ACTIVE")
        self.assertFalse((self.owner / "BoslaBSA500").exists())

    def test_paused_native_preflight_never_calls_version_probe(self):
        from scripts import bosla_bsa488_native_quiet_preflight as preflight
        self.pause()
        def forbidden(**kwargs):
            self.fail("Codex version probe called while paused")
        out = preflight.run_once(root=self.root, state=self.owner / "BoslaBSA488",
                                 master=None, probe_runner=forbidden)
        self.assertEqual(out["status"], ui.PAUSED)
        self.assertEqual(out["modelRequests"], 0)

    def test_paused_worker_rejects_before_any_model_or_reservation(self):
        from scripts import bosla_bsa465_conditional_codex_worker as worker
        from datetime import datetime, timezone
        self.pause()
        with self.assertRaisesRegex(worker.CodexLaunchHold, ui.PAUSED):
            worker.execute_once(
                decision_receipt={}, owner_state=self.owner, policy_root=self.root,
                authenticated_project_policy={}, authenticated_owner_scope={}, live_master={},
                protected_main_sha=MAIN, worktree=self.root, node=self.root / "node.exe",
                codex_js=self.root / "codex.js", expected_node_sha256="", expected_codex_sha256="",
                current_head_verified=False, clean_isolated_worktree_verified=False,
                global_claim_sha256="", global_claim_verified=False,
                quiet_host_attestation_sha256="", quiet_host_tested_on_this_head=False,
                now=datetime.now(timezone.utc), command_runner=lambda *a, **k: self.fail("Send"))
        self.assertFalse((self.owner / "BoslaBSA465").exists())

    def test_ui_context_is_immutable_non_executable_and_does_not_touch_old_claims(self):
        self.pause()
        prior = self.owner / "BoslaBSA465" / "claims" / "prior.json"
        prior.parent.mkdir(parents=True)
        prior.write_bytes(b"old uncertain claim, preserve exactly")
        first = self.prepare()
        self.assertEqual(first["status"], "BSA500_UI_SOURCE_CONTEXT_CREATED")
        second = self.prepare()
        self.assertEqual(second["status"], "BSA500_UI_SOURCE_CONTEXT_REUSED")
        self.assertEqual(first["handoffSha256"], second["handoffSha256"])
        self.assertEqual(prior.read_bytes(), b"old uncertain claim, preserve exactly")
        path, = (self.owner / "BoslaBSA500" / "handoffs").glob("*.json")
        packet = json.loads(path.read_text())
        for field in ("modelSendAuthorized", "priorUncertainSendMayReplay",
                      "rawModelCodeMayExecute", "modelSelectionVerified"):
            self.assertIs(packet[field], False)
        self.assertIs(packet["requiresIndependentCIAndProtectedRelease"], True)
        self.assertEqual(packet["requiredReasoningEffort"], "high")
        self.assertEqual(first["newAcademicAdmissions"], 0)
        self.assertEqual(first["modelRequests"], 0)

    def test_ui_context_does_not_duplicate_pending_task_pr_or_accept_stale_head(self):
        self.pause()
        out = self.prepare(prs=[{"title": "Repair " + backlog.task_id(SEED)}])
        self.assertEqual(out["status"], "BSA500_UI_NO_OPEN_OBJECTIVE_WITHOUT_PENDING_PR")
        self.assertFalse((self.owner / "BoslaBSA500").exists())
        with self.assertRaisesRegex(ValueError, "BSA500_UI_CONTEXT_UNVERIFIED"):
            self.prepare(verify=lambda: False)

    def test_existing_supervisor_and_resident_consumer_contain_pause_boundaries(self):
        paths = {
            "scripts/bosla_bsa449_windowless_supervisor.py": "codex_paused(directory.parent)",
            "scripts/bosla_bsa482_acyclic_engineering.py": "prepare_reviewed_ui_handoff(",
            "scripts/bosla_bsa490_independent_l3_executor.py": "codex_paused(owner_state)",
            "scripts/bosla_bsa488_native_quiet_preflight.py": "codex_paused(state.parent)",
        }
        root = Path(__file__).resolve().parents[1]
        for path, marker in paths.items():
            self.assertIn(marker, (root / path).read_text(encoding="utf8"))
