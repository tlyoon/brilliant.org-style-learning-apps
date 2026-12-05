"""BSA408 native no-schedule science continuation with exact source/CI gates."""
from __future__ import annotations
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from scripts import bosla_bsa408_unscheduled_driver as w
from scripts import bosla_portable_development_governor as g

HEAD="a"*40
MAIN="b"*40


class BSA408NoScheduledTaskDriver(TestCase):
    def test_genuine_bounded_four_task_process_orders_verification_and_merge(self):
        with TemporaryDirectory() as td:
            root=Path(td)
            events=[]
            def run(*args,**kwargs):
                events.append(args[1])
            with (patch.object(w.governor,"bootstrap",return_value={
                    "git":{"branch":"feature/bsa408-serway-feedback-meaning",
                           "localSha":HEAD,"mainSha":MAIN}}),
                  patch.object(w,"_hosted_ci",side_effect=lambda **kw:
                               events.append("EXACT_CI_GREEN")),
                  patch.object(w,"_reviewed_command",side_effect=run),
                  patch.object(w,"read_long_horizon_development",
                    side_effect=[{"gitHead":MAIN},
                                 {"gitHead":HEAD,
                                  "signedV36ReceiptSha256":"1"*64}]),
                  patch.object(w,"reconcile_independent_science",
                               return_value={
                                 "status":"BSA303_SIGNED_SCIENTIFIC_PROGRESS_RECONCILED",
                                 "acceptedCount":99,
                               }),
                  patch.object(w,"_refresh_main_checkout",return_value=MAIN)):
                out=w.run_once(
                    root=root,private=root/"owner",master=root/"master",
                    live_sha="c"*64,live_revision="date",
                    source=root/"source.pdf",
                    candidate=root/"candidate.json",
                    reviewed_pr=254,reviewed_head=HEAD,
                    checkout=root/"owner-main",state_dir=root/"state",
                    ci_wait_seconds=60)
            self.assertEqual(events,[
                "EXACT_CI_GREEN",
                "scripts.bosla_portable_sourcefree_v36",
                "scripts.bosla_bsa408_feedback_admission",
                "scripts.bosla_portable_main_integrator"])
            self.assertEqual(out["academicAccepted"],99)
            self.assertEqual(out["academicRemaining"],330)
            self.assertFalse(out["newScheduledTaskCreated"])
            self.assertFalse(out["generalCreativeCodeAuthorAvailable"])
            self.assertTrue((root/"state"/"last.json").exists())

    def test_changed_or_unverified_master_stops_before_any_source_mutation(self):
        with TemporaryDirectory() as td:
            root=Path(td)
            with (patch.object(w.governor,"bootstrap",
                 side_effect=g.GateStop("AUTHENTICATED_LIVE_DRIVE_REQUIRED")),
                  patch.object(w,"_reviewed_command") as go):
                with self.assertRaises(g.GateStop):
                    w.run_once(
                        root=root,private=root/"owner",master=root/"master",
                        live_sha="c"*64,live_revision="date",
                        source=root/"source.pdf",
                        candidate=root/"candidate.json",
                        reviewed_pr=254,reviewed_head=HEAD,
                        checkout=root/"owner-main",state_dir=root/"state")
                go.assert_not_called()

    def test_unreviewed_command_or_unexpected_source_cannot_execute(self):
        with self.assertRaisesRegex(w.UnsafeStop,"UNREVIEWED"):
            w._reviewed_command(Path("."),"scripts.codex",[],5)
        with self.assertRaisesRegex(w.UnsafeStop,"UNREVIEWED"):
            w._reviewed_command(Path("."),"scripts.paid_api",[],5)

    def test_no_windows_or_chatgpt_scheduled_tasks_or_provider_apis(self):
        import inspect
        source=inspect.getsource(w)
        for bad in ("Register-ScheduledTask","New-ScheduledTask",
                    "schtasks /create","mcp__Automations__create",
                    "OpenAI(","CodexClient","GeminiClient"):
            self.assertNotIn(bad,source)
        with TemporaryDirectory() as td:
            lock=Path(td)/"unique.lock"
            with w._singleflight(lock):
                with self.assertRaisesRegex(RuntimeError,"ANOTHER_SUPERVISOR"):
                    with w._singleflight(lock):
                        pass
