"""BSA409 real single native process; no Windows or ChatGPT schedules."""
from __future__ import annotations

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from scripts import bosla_bsa409_unscheduled_driver as worker
from scripts import bosla_portable_development_governor as governor

_FEATURE="a"*40
_MAIN="b"*40


class BSA409NativeNoScheduleContract(TestCase):
    def test_end_to_end_source_two_real_receipts_guarded_main_refresh_order(self):
        with TemporaryDirectory() as td:
            root=Path(td)
            events=[]
            def execute(*a,**k):
                events.append(a[1])
            with (patch.object(worker.governor,"bootstrap",return_value={
                      "git":{"branch":"feature/bsa409-serway-accessibility",
                             "localSha":_FEATURE,"mainSha":_MAIN}}),
                  patch.object(worker,"_hosted_ci",side_effect=
                               lambda **kw:events.append("CI_GREEN")),
                  patch.object(worker,"_command",side_effect=execute),
                  patch.object(worker,"read_long_horizon_development",
                               side_effect=[
                                   {"gitHead":_MAIN},
                                   {"gitHead":_FEATURE,
                                    "signedV36ReceiptSha256":"4"*64}]),
                  patch.object(worker,"reconcile_independent_science",
                               return_value={
                                   "status":"BSA303_SIGNED_SCIENTIFIC_PROGRESS_RECONCILED",
                                   "acceptedCount":101}),
                  patch.object(worker,"_refresh_main_checkout",
                               return_value=_MAIN)):
                result=worker.run_once(
                    root=root,private=root/"owner",
                    master=root/"master.md",live_sha="5"*64,
                    live_revision="live-revision",
                    source=root/"original.pdf",
                    candidate=root/"frozen.json",
                    reviewed_pr=255,reviewed_head=_FEATURE,
                    checkout=root/"main",state_dir=root/"state")
            self.assertEqual(events,[
                "CI_GREEN",
                "scripts.bosla_portable_sourcefree_v36",
                "scripts.bosla_bsa409_accessibility_admission",
                "scripts.bosla_portable_main_integrator",
            ])
            self.assertEqual(result["academicAccepted"],101)
            self.assertEqual(result["academicRemaining"],328)
            self.assertFalse(result["newScheduledTaskCreated"])
            self.assertTrue(result["quarantinedPrerequisiteUnmodified"])
            self.assertFalse(result["generalCreativeCodeAuthorAvailable"])
            self.assertTrue((root/"state"/"last.json").is_file())

    def test_without_live_master_stop_before_mutation(self):
        with TemporaryDirectory() as td:
            root=Path(td)
            with (patch.object(worker.governor,"bootstrap",
                  side_effect=governor.GateStop(
                      "BSA396_LIVE_AUTHENTICATED_MASTER_REQUIRED")),
                  patch.object(worker,"_command") as command):
                with self.assertRaises(governor.GateStop):
                    worker.run_once(
                        root=root,private=root/"owner",
                        master=root/"master.md",live_sha="5"*64,
                        live_revision="not-fresh",
                        source=root/"original.pdf",
                        candidate=root/"frozen.json",
                        reviewed_pr=255,reviewed_head=_FEATURE,
                        checkout=root/"main",state_dir=root/"state")
                command.assert_not_called()

    def test_unreviewed_commands_or_models_cannot_execute(self):
        for cmd in ("scripts.codex","scripts.paid_gemini",
                    "scripts.unreviewed_pdf_ocr"):
            with self.subTest(command=cmd):
                with self.assertRaisesRegex(worker.UnsafeStop,"UNREVIEWED"):
                    worker._command(Path("."),cmd,[],5)

    def test_no_new_chatgpt_or_windows_schedule_api_and_singleflight(self):
        import inspect
        source=inspect.getsource(worker)
        for banned in ("Register-ScheduledTask","schtasks /create",
                       "New-ScheduledTask","mcp__Automations__create",
                       "CodexClient","OpenAI(","GeminiClient"):
            self.assertNotIn(banned,source)
        with TemporaryDirectory() as td:
            lock=Path(td)/"singleflight.lock"
            with worker._singleflight(lock):
                with self.assertRaisesRegex(RuntimeError,"ANOTHER_SUPERVISOR"):
                    with worker._singleflight(lock):
                        pass
