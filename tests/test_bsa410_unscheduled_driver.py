"""BSA410 native source-specific continuation, never a new scheduled task."""
from __future__ import annotations

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from scripts import bosla_bsa410_unscheduled_driver as driver
from scripts import bosla_portable_development_governor as governor

_HEAD="a"*40
_MAIN="b"*40


class BSA410UnscheduledNativeContract(TestCase):
    def test_exact_ci_source_three_receipts_protected_main_refresh(self):
        with TemporaryDirectory() as td:
            root=Path(td)
            steps=[]
            with (patch.object(driver.governor,"bootstrap",return_value={
                    "git":{"branch":"feature/bsa410-serway-full-science-reviewed",
                           "localSha":_HEAD,"mainSha":_MAIN}}),
                  patch.object(driver,"_hosted_ci",side_effect=lambda **kw:
                               steps.append("CI_GREEN")),
                  patch.object(driver,"_command",side_effect=lambda *a,**kw:
                               steps.append(a[1])),
                  patch.object(driver,"read_long_horizon_development",
                               side_effect=[
                                   {"gitHead":_MAIN},
                                   {"gitHead":_HEAD,
                                    "signedV36ReceiptSha256":"3"*64}]),
                  patch.object(driver,"reconcile_independent_science",
                               return_value={
                                   "status":"BSA303_SIGNED_SCIENTIFIC_PROGRESS_RECONCILED",
                                   "acceptedCount":104}),
                  patch.object(driver,"_refresh_main_checkout",
                               return_value=_MAIN)):
                result=driver.run_once(
                    root=root,private=root/"private",
                    master=root/"master",live_sha="7"*64,
                    live_revision="fresh",source=root/"original.pdf",
                    candidate=root/"frozen.json",
                    reviewed_pr=256,reviewed_head=_HEAD,
                    checkout=root/"main",state_dir=root/"state",
                    ci_wait_seconds=60)
            self.assertEqual(steps,[
                "CI_GREEN",
                "scripts.bosla_portable_sourcefree_v36",
                "scripts.bosla_bsa410_full_hint_admission",
                "scripts.bosla_portable_main_integrator",
            ])
            self.assertEqual(result["academicAccepted"],104)
            self.assertEqual(result["academicRemaining"],325)
            self.assertTrue(result["quarantinedPrerequisiteUnmodified"])
            self.assertFalse(result["newScheduledTaskCreated"])
            self.assertFalse(result["generalCreativeCodeAuthorAvailable"])
            self.assertTrue((root/"state"/"last.json").exists())

    def test_missing_live_contract_denies_all_source_or_main_mutation(self):
        with TemporaryDirectory() as td:
            root=Path(td)
            with (patch.object(driver.governor,"bootstrap",
                  side_effect=governor.GateStop("LIVE_MASTER_SHA_CHANGED")),
                  patch.object(driver,"_command") as command):
                with self.assertRaises(governor.GateStop):
                    driver.run_once(
                        root=root,private=root/"owner",master=root/"master",
                        live_sha="7"*64,live_revision="not-live",
                        source=root/"source.pdf",
                        candidate=root/"frozen.json",
                        reviewed_pr=256,reviewed_head=_HEAD,
                        checkout=root/"main",state_dir=root/"state")
                command.assert_not_called()

    def test_unreviewed_provider_or_codex_execution_is_rejected(self):
        for module in ("scripts.codex", "scripts.paid_model",
                       "scripts.unreviewed_course_publication"):
            with self.subTest(module=module):
                with self.assertRaisesRegex(driver.UnsafeStop,"UNREVIEWED"):
                    driver._command(Path("."),module,[],1)

    def test_reviewed_pr_number_bound_and_exact_singleflight(self):
        with TemporaryDirectory() as td:
            root=Path(td)
            with self.assertRaisesRegex(driver.UnsafeStop,"UNSAFE"):
                driver.run_once(
                    root=root,private=root/"owner",master=root/"master",
                    live_sha="7"*64,live_revision="not-live",
                    source=root/"source.pdf",candidate=root/"frozen.json",
                    reviewed_pr=1000000,reviewed_head=_HEAD,
                    checkout=root/"main",state_dir=root/"state")
            lock=root/"one.lock"
            with driver._singleflight(lock):
                with self.assertRaisesRegex(RuntimeError,"ANOTHER_SUPERVISOR"):
                    with driver._singleflight(lock):
                        pass

    def test_no_new_windows_or_chatgpt_scheduler_or_paid_model(self):
        import inspect
        source=inspect.getsource(driver)
        for forbidden in ("Register-ScheduledTask","schtasks /create",
                          "New-ScheduledTask","mcp__Automations__create",
                          "CodexClient","GeminiClient","OpenAI("):
            self.assertNotIn(forbidden,source)
