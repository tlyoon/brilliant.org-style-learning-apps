"""BSA488 hostile evidence tests; never send a model or launch a desktop probe."""
from __future__ import annotations

from pathlib import Path
from unittest import TestCase
import unittest

from scripts import bosla_bsa488_quiet_host_witness as probe

MAIN = "a" * 40
BIN = "b" * 64
OBS = {
    "observerPid": 103, "observerConsole": 0,
    "nestedPid": 104, "nestedReturnedPid": 104,
    "nestedConsole": 0, "nestedExit": 0,
    "foregroundBefore": 22, "foregroundAfter": 22,
    "focusChanged": False, "consolePopupObserved": False,
    "stderrEmpty": True, "nestedOutputLines": 1,
}


class QuietHostWitnessTests(TestCase):
    def good(self, **kwargs):
        return probe.validate_observation(
            kwargs.get("record", OBS), baseline_hwnd=kwargs.get("baseline_hwnd", 22),
            owner_pid=kwargs.get("owner_pid", 101),
            main_sha=kwargs.get("main_sha", MAIN),
            executable_sha_before=kwargs.get("before", BIN),
            executable_sha_after=kwargs.get("after", BIN))

    def test_separately_observed_native_probe_has_limited_authority(self):
        out = self.good()
        self.assertTrue(out["physicalOccupiedDesktopTestPassed"])
        self.assertTrue(out["nestedChildProcessNoConsoleVerified"])
        self.assertTrue(out["independentWitnessVerified"])
        self.assertEqual(out["attestationKind"],
                         "BSA488_SEPARATE_PROCESS_NATIVE_WINDOWS_QUIET_PROBE")
        self.assertFalse(out["studentPublicationAuthorized"])
        self.assertEqual(out["newAcademicAdmissions"], 0)
        self.assertEqual(out["newModelRequests"], 0)
        self.assertEqual(out["sourceMainSha"], MAIN)

    def test_wrong_head_or_changed_binary_fails_closed(self):
        for kw in ({"main_sha": "a"*39}, {"main_sha": "z"*40},
                   {"after": "c"*64}, {"before": "x"*64},
                   {"baseline_hwnd": 0}):
            with self.subTest(kw=kw):
                with self.assertRaises(probe.QuietHostHold):
                    self.good(**kw)

    def test_independent_process_identity_is_required(self):
        for key, value in (
            ("observerPid", 101), ("observerPid", 104),
            ("nestedPid", 101), ("observerPid", 0),
            ("nestedPid", -3), ("nestedReturnedPid", 9999),
        ):
            with self.subTest(key=key, value=value):
                with self.assertRaises(probe.QuietHostHold):
                    self.good(record={**OBS, key: value})

    def test_no_real_console_or_foreground_change_is_ever_accepted(self):
        cases = [
            ("observerConsole", 1), ("nestedConsole", 1),
            ("nestedExit", 1), ("foregroundBefore", 21),
            ("foregroundAfter", 23), ("focusChanged", True),
            ("consolePopupObserved", True), ("stderrEmpty", False),
            ("nestedOutputLines", 2),
        ]
        for key, value in cases:
            with self.subTest(key=key, value=value):
                with self.assertRaises(probe.QuietHostHold):
                    self.good(record={**OBS, key: value})

    def test_missing_or_type_coerced_result_fails_closed(self):
        for key in OBS:
            data = dict(OBS)
            del data[key]
            with self.subTest(missing=key):
                with self.assertRaises(probe.QuietHostHold):
                    self.good(record=data)
        for key, value in (
            ("focusChanged", 0), ("consolePopupObserved", 0),
            ("stderrEmpty", 1), ("observerPid", True),
            ("nestedPid", True), ("observerConsole", False),
            ("nestedConsole", False),
        ):
            with self.subTest(key=key, value=value):
                with self.assertRaises(probe.QuietHostHold):
                    self.good(record={**OBS, key: value})

    def test_probe_requires_owner_session_and_paired_gui_subsystem(self):
        # The Linux CI/desktop sandbox cannot certify the user's Windows
        # foreground/focus and must not run the native witness automatically.
        if probe.os.name != "nt":
            with self.assertRaisesRegex(probe.QuietHostHold,
                                        "NATIVE_PYTHONW_OWNER_SESSION_REQUIRED"):
                probe.probe(root=Path.cwd())

    def test_source_disallows_scheduler_model_and_unsafe_fallback(self):
        source = Path(probe.__file__).read_text(encoding="utf-8")
        self.assertIn("CREATE_NO_WINDOW", source)
        self.assertIn("subprocess.Popen(", source)
        self.assertIn("shell=False", source)
        self.assertIn("GetForegroundWindow", source)
        self.assertIn("GetLastInputInfo", source)
        self.assertIn("GetConsoleWindow", source)
        self.assertNotIn("shell=True", source)
        self.assertNotIn("Register-ScheduledTask", source)
        self.assertNotIn("codex exec", source)
        self.assertNotIn("from scripts.bosla_bsa400_continuation_supervisor", source)


if __name__ == "__main__":
    unittest.main()
