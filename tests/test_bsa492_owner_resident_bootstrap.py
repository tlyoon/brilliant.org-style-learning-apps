"""BSA492 adversarial regressions: never launch a real model or owner task."""
from __future__ import annotations

from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch
import os
import subprocess
import unittest

from scripts import bosla_bsa492_owner_resident_bootstrap as boot

HEAD = "a" * 40
CASE = "b" * 64

MASTER = {
    "contractVerificationMode": "BSA485_GOOGLE_ADC_LIVE_AUTHENTICATED_MASTER",
    "remoteFreshnessVerifiedThisCycle": True,
    "transportAuthenticated": True,
}
PREFLIGHT = {
    "status": "BSA488_NO_SEND_HOST_OBSERVED",
    "sourceMainSha": HEAD, "noSendInputDesktopObserved": True,
    "independentWitnessVerified": False, "modelSendAuthorized": False,
    "modelRequests": 0,
}
HANDOFF = {
    "status": "BSA489_EXISTING_HANDOFF_REUSED",
    "modelRequests": 0, "newCodeWorkerStarted": False,
    "newAcademicAdmissions": 0,
}
SCOPE = {
    "l3SourceDevelopmentAuthorized": True,
    "l2CodexAllowed": False,
    "protectedMergeAuthorized": False,
    "academicAdmissionAuthorized": False,
}


class OwnerResidentBootstrapTests(TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "source"
        self.root.mkdir()
        self.state = Path(self.temp.name) / "private"
        self.state.mkdir()
        self.exe = Path(self.temp.name) / "pythonw.exe"
        self.exe.write_bytes(b"test binary only")
        (self.root / "scripts").mkdir()
        (self.root / "scripts" / "bosla_bsa491_independent_l3_resident.py").write_text(
            "not executed", encoding="utf-8")

    def checked(self, *, master=None, preflight=None, handoff=None,
                postmerge="BSA475_CURRENT_SOURCE_READY", scope=None,
                git=None, dirty=""):
        from scripts import bosla_portable_development_governor as gov
        from scripts import bosla_bsa483_engineering_role_gate as role
        from scripts import bosla_bsa490_independent_l3_executor as consumer
        source = {"mainSha": HEAD, "localSha": HEAD, "branch": "main"}
        with (patch.object(role, "verified_source_scope",
                           return_value=SCOPE if scope is None else scope),
              patch.object(gov, "git_reconcile",
                           return_value=source if git is None else git),
              patch.object(gov, "_call", return_value=dirty),
              patch.object(consumer, "original_request", return_value=(
                  {"caseSha256": CASE, "newProviderCalls": 0,
                   "studentPublicationAuthorized": False},
                  {"newAcademicAdmissions": 0}))):
            return boot.verify_source_bound_activation(
                root=self.root, owner_state=self.state,
                master=MASTER if master is None else master,
                preflight=PREFLIGHT if preflight is None else preflight,
                handoff=HANDOFF if handoff is None else handoff,
                postmerge=postmerge)

    def test_true_protected_source_and_l3_role_qualify_only_for_start(self):
        # These are injected source facts, not an observed model Send.
        # The normal BSA492 code reopens these facts independently.
        from scripts import bosla_bsa483_engineering_role_gate as role
        with patch.object(role, "MASTER_STATUS", MASTER["contractVerificationMode"]):
            self.assertEqual(self.checked(), HEAD)

    def test_fresh_master_and_real_no_send_are_required(self):
        from scripts import bosla_bsa483_engineering_role_gate as role
        with patch.object(role, "MASTER_STATUS", MASTER["contractVerificationMode"]):
            variants = (
                {"master": {**MASTER, "transportAuthenticated": False}},
                {"master": {**MASTER, "remoteFreshnessVerifiedThisCycle": False}},
                {"preflight": {**PREFLIGHT, "independentWitnessVerified": True}},
                {"preflight": {**PREFLIGHT, "modelSendAuthorized": True}},
                {"preflight": {**PREFLIGHT, "noSendInputDesktopObserved": False}},
                {"preflight": {**PREFLIGHT, "sourceMainSha": "f" * 40}},
                {"handoff": {**HANDOFF, "newCodeWorkerStarted": True}},
                {"handoff": {**HANDOFF, "status": "BSA489_HANDOFF_HELD"}},
            )
            for row in variants:
                with self.subTest(row=row):
                    with self.assertRaises(boot.ResidentBootstrapHold):
                        self.checked(**row)

    def test_verified_old_codex_deferral_preserves_resident_restart(self):
        from scripts import bosla_bsa483_engineering_role_gate as role
        from scripts import bosla_bsa493_historical_uncertain_codex_recovery as historic
        from app_generator.runtime import bsa465_conditional_codex_invocation as gate
        evidence = {
            "status": "BSA493_AGED_UNCERTAIN_CODEX_DEFERRED_NO_RESEND",
            "caseSha256": CASE, "sourceMainSha": HEAD,
            "mayReplayOriginalCase": False,
            "originalOutcomeStillUncertain": True,
            "newModelRequests": 0,
        }
        handed = {
            **HANDOFF, "status": "BSA489_PRIOR_CODEX_CLAIM_DEFERRED_NO_RESEND",
            "caseSha256": CASE, "reconciliationSha256": gate.sha(evidence),
            "mayReplayOriginalCase": False,
        }
        with (patch.object(role, "MASTER_STATUS",
                           MASTER["contractVerificationMode"]),
              patch.object(historic, "inspect", return_value=evidence)):
            self.assertEqual(self.checked(handoff=handed), HEAD)
            # Incorrect "safe retry" or altered original claim cannot allow
            # the owner scheduler to start a worker on forged evidence.
            for fake in (
                {**handed, "mayReplayOriginalCase": True},
                {**handed, "reconciliationSha256": "0" * 64},
                {**handed, "caseSha256": "e" * 64},
            ):
                with self.assertRaises(boot.ResidentBootstrapHold):
                    self.checked(handoff=fake)

    def test_stale_main_dirty_or_unreviewed_role_hold(self):
        from scripts import bosla_bsa483_engineering_role_gate as role
        with patch.object(role, "MASTER_STATUS", MASTER["contractVerificationMode"]):
            for row in (
                {"git": {"mainSha": HEAD, "localSha": "f"*40, "branch": "main"}},
                {"dirty": " M scripts/bosla_bsa400_continuation_supervisor.py"},
                {"scope": {**SCOPE, "l2CodexAllowed": True}},
                {"scope": {**SCOPE, "l3SourceDevelopmentAuthorized": False}},
                {"postmerge": "BSA475_PROTECTED_MAIN_REFRESHED"},
                {"postmerge": "BSA475_RECOVERY_HELD_NO_UNSAFE_RETRY"},
            ):
                with self.subTest(row=row):
                    with self.assertRaises(boot.ResidentBootstrapHold):
                        self.checked(**row)

    def test_native_windowless_single_start_after_every_gate(self):
        observed = []
        def spawn(*args, **kwargs):
            observed.append((args, kwargs))
            return SimpleNamespace(pid=321123, poll=lambda: None)
        with (patch.object(boot, "verify_source_bound_activation", return_value=HEAD),
              patch.object(boot, "no_console_subprocess_kwargs",
                           return_value={"creationflags": 0x08000000,
                                         "startupinfo": "HIDDEN"})):
            out = boot.ensure_resident(
                root=self.root, owner_state=self.state,
                master=MASTER, preflight=PREFLIGHT, handoff=HANDOFF,
                postmerge="BSA475_CURRENT_SOURCE_READY",
                executable=str(self.exe), platform="nt",
                inventory=lambda r, e: ("USM\\tlyoon", []), popen=spawn)
        self.assertEqual(out["status"],
                         "BSA492_OWNER_L3_STARTED_PENDING_RUNTIME_VERIFICATION")
        self.assertEqual(out["pid"], 321123)
        self.assertFalse(out["newCodeWorkerStarted"])
        self.assertEqual(out["modelRequests"], 0)
        self.assertEqual(out["newScheduledTasks"], 0)
        self.assertEqual(len(observed), 1)
        args, kwargs = observed[0]
        self.assertEqual(args[0], [str(self.exe), *boot.ARGS])
        self.assertFalse(kwargs["shell"])
        self.assertEqual(kwargs["creationflags"], 0x08000000)
        self.assertIs(kwargs["stdin"], subprocess.DEVNULL)
        self.assertIs(kwargs["stdout"], subprocess.DEVNULL)
        self.assertIs(kwargs["stderr"], subprocess.DEVNULL)
        self.assertEqual(kwargs["cwd"], str(self.root))
        self.assertEqual(kwargs["env"]["PYTHONDONTWRITEBYTECODE"], "1")

    def test_owner_resident_already_alive_is_not_restarted(self):
        with patch.object(boot, "verify_source_bound_activation", return_value=HEAD):
            out = boot.ensure_resident(
                root=self.root, owner_state=self.state,
                master=MASTER, preflight=PREFLIGHT, handoff=HANDOFF,
                postmerge="BSA475_CURRENT_SOURCE_READY",
                executable=str(self.exe), platform="nt",
                inventory=lambda r, e: ("USM\\tlyoon",
                                          [SimpleNamespace(pid=1001)]),
                popen=lambda *a, **kw: self.fail("duplicate launch"))
        self.assertEqual(out["status"], "BSA492_OWNER_L3_RESIDENT_ALREADY_ACTIVE")
        self.assertFalse(out["newCodeWorkerStarted"])

    def test_child_exits_or_start_fails_without_faking_progress(self):
        with (patch.object(boot, "verify_source_bound_activation", return_value=HEAD),
              patch.object(boot, "no_console_subprocess_kwargs",
                           return_value={"creationflags": 0x08000000})):
            for child in (SimpleNamespace(pid=1000, poll=lambda: 3),
                          SimpleNamespace(pid=0, poll=lambda: None)):
                with self.subTest(child=child):
                    with self.assertRaisesRegex(
                            boot.ResidentBootstrapHold, "NOT_LIVE"):
                        boot.ensure_resident(
                            root=self.root, owner_state=self.state,
                            master=MASTER, preflight=PREFLIGHT,
                            handoff=HANDOFF,
                            postmerge="BSA475_CURRENT_SOURCE_READY",
                            executable=str(self.exe), platform="nt",
                            inventory=lambda r, e: ("USM\\tlyoon", []),
                            popen=lambda *a, **k: child)

    def test_never_uses_console_python_or_cross_platform_fallback(self):
        for exe, platform in (("python.exe", "nt"),
                              ("pythonw.exe", "posix")):
            with self.subTest(exe=exe, platform=platform):
                with self.assertRaisesRegex(
                        boot.ResidentBootstrapHold, "PINNED_PYTHONW"):
                    boot.ensure_resident(
                        root=self.root, owner_state=self.state,
                        master=MASTER, preflight=PREFLIGHT,
                        handoff=HANDOFF, postmerge="BSA475_CURRENT_SOURCE_READY",
                        executable=str(self.exe.with_name(exe)),
                        platform=platform, popen=lambda *a, **k: self.fail())

    def test_live_desktop_commander_sandbox_cannot_impersonate_owner(self):
        if os.name != "nt":
            self.skipTest("Windows SID test requires a real Windows host")
        # On Dell-115 this test is run by CodexSandboxOnline, while root/exe
        # belong to USM\\tlyoon. It MUST hold without a Popen.
        actual = Path.home() / "BoslaDevelopment" / "bsa400-executor-main"
        pyw = Path.home() / "AppData" / "Local" / "miniconda3" / "pythonw.exe"
        if actual.exists() and pyw.exists():
            with self.assertRaisesRegex(
                    boot.ResidentBootstrapHold, "SID_MISMATCH"):
                boot._real_owner_and_processes(root=actual, executable=pyw)

    def test_existing_bsa449_schedule_is_only_installation_hook(self):
        source = (Path(__file__).resolve().parents[1] /
                  "scripts/bosla_bsa449_windowless_supervisor.py").read_text("utf8")
        self.assertIn("native_owner_entry", source)
        self.assertIn("ownerL3ResidentRecovery", source)
        self.assertIn("ensure_resident(", source)
        self.assertIn("native_live_master", source)
        self.assertNotIn("Register-ScheduledTask", source)
        module_source = Path(boot.__file__).read_text("utf8")
        self.assertNotIn("schtasks.exe", module_source)
        self.assertNotIn("shell=True", module_source)
        self.assertNotIn("Start-Process", module_source)
        self.assertNotIn("Startup\\", module_source)


if __name__ == "__main__":
    unittest.main()
