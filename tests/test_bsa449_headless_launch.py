"""Adversarial BSA449 quiet-desktop launch and receipt tests.

These are static + injected tests. Actual Windows foreground/focus behavior
must still be independently tested on each authorized owner-occupied PC.
"""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from app_generator.runtime import bsa449_headless_launch as quiet
from scripts import bosla_bsa449_windowless_supervisor as entry


class FakeStartupInfo:
    def __init__(self):
        self.dwFlags = 0
        self.wShowWindow = 99


class FakeWindowsSubprocess:
    CREATE_NO_WINDOW = 0x08000000
    STARTUPINFO = FakeStartupInfo
    STARTF_USESHOWWINDOW = 0x00000001
    SW_HIDE = 0
    DEVNULL = subprocess.DEVNULL


class HeadlessLauncherTests(unittest.TestCase):
    def test_bsa449_windows_flags_hide_descendant_console(self):
        kwargs = quiet.no_console_subprocess_kwargs(
            platform="nt", api=FakeWindowsSubprocess)
        self.assertEqual(kwargs["creationflags"],
                         FakeWindowsSubprocess.CREATE_NO_WINDOW)
        self.assertEqual(kwargs["startupinfo"].dwFlags, 1)
        self.assertEqual(kwargs["startupinfo"].wShowWindow, 0)
        self.assertNotIn("shell", kwargs)

    def test_bsa449_non_windows_has_no_windows_specific_flags(self):
        self.assertEqual(
            quiet.no_console_subprocess_kwargs(platform="posix"), {})

    def test_bsa449_missing_create_no_window_flag_fails_closed(self):
        class Broken(FakeWindowsSubprocess):
            CREATE_NO_WINDOW = 0
        with self.assertRaisesRegex(quiet.HeadlessLaunchHold,
                                    "CONSOLE_SUPPRESSION_UNAVAILABLE"):
            quiet.no_console_subprocess_kwargs(platform="nt", api=Broken)

    def test_bsa449_missing_startupinfo_fails_closed(self):
        class Broken(FakeWindowsSubprocess):
            STARTUPINFO = None
        with self.assertRaisesRegex(quiet.HeadlessLaunchHold,
                                    "CONSOLE_SUPPRESSION_UNAVAILABLE"):
            quiet.no_console_subprocess_kwargs(platform="nt", api=Broken)

    def test_bsa449_pythonw_child_replaced_by_paired_console_interpreter(self):
        exe = quiet.console_python_for_captured_child(
            "C:/conda/pythonw.exe", platform="nt",
            exists=lambda p: p.name == "python.exe")
        self.assertEqual(Path(exe).name.lower(), "python.exe")
        self.assertEqual(Path(exe).parent, Path("C:/conda"))

    def test_bsa449_missing_paired_python_never_unsafe_fallback(self):
        with self.assertRaisesRegex(quiet.HeadlessLaunchHold,
                                    "COMPANION_PYTHON_NOT_FOUND"):
            quiet.console_python_for_captured_child(
                "C:/conda/pythonw.exe", platform="nt", exists=lambda _: False)

    def test_bsa449_non_gui_interpreter_is_not_modified(self):
        self.assertEqual(
            quiet.console_python_for_captured_child(
                "C:/conda/python.exe", platform="nt"), "C:/conda/python.exe")

    def test_bsa449_bounded_capture_forces_no_shell_and_no_console(self):
        received = {}
        def runner(*args, **kwargs):
            received.update(kwargs)
            received["argv"] = args[0]
            return subprocess.CompletedProcess(args[0], 0, "ok", "")
        with tempfile.TemporaryDirectory() as td:
            result = quiet.run_captured_without_console(
                ["git", "status", "--porcelain"],
                cwd=Path(td), timeout=35, runner=runner, platform="nt",
                api=FakeWindowsSubprocess)
        self.assertEqual(result.returncode, 0)
        self.assertFalse(received["shell"])
        self.assertTrue(received["capture_output"])
        self.assertIs(received["stdin"], subprocess.DEVNULL)
        self.assertEqual(received["creationflags"], 0x08000000)
        self.assertEqual(received["timeout"], 35)

    def test_bsa449_rejects_invalid_commands_before_invoking_any_runner(self):
        def forbidden(*args, **kwargs):
            raise AssertionError("must not launch")
        with tempfile.TemporaryDirectory() as td:
            for argv in ([], ["git", ""], "git status", ["git", 1]):
                with self.subTest(argv=argv):
                    with self.assertRaises(quiet.HeadlessLaunchHold):
                        quiet.run_captured_without_console(
                            argv, cwd=Path(td), runner=forbidden)

    def test_bsa449_rejects_missing_timeout_and_working_directory(self):
        def forbidden(*args, **kwargs):
            raise AssertionError("must not launch")
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaisesRegex(quiet.HeadlessLaunchHold, "TIMEOUT"):
                quiet.run_captured_without_console(
                    ["git"], cwd=Path(td), timeout=0, runner=forbidden)
            with self.assertRaisesRegex(quiet.HeadlessLaunchHold, "DIRECTORY"):
                quiet.run_captured_without_console(
                    ["git"], cwd=Path(td) / "missing", runner=forbidden)

    def test_bsa449_entry_rejects_python_exe_and_unreviewed_arguments(self):
        with tempfile.TemporaryDirectory() as td:
            for exe, args in (
                ("C:/conda/python.exe", ["--once"]),
                ("C:/conda/pythonw.exe", ["--loop"]),
                ("C:/conda/pythonw.exe", ["--once", "--publish"]),
            ):
                with self.subTest(exe=exe, args=args):
                    with self.assertRaises(quiet.HeadlessLaunchHold):
                        entry.run_once(args, platform="nt", executable=exe,
                                       state=Path(td))

    def test_bsa449_entry_writes_atomics_with_genuine_child_exit(self):
        with tempfile.TemporaryDirectory() as td:
            seen = []
            def controller(args):
                seen.append(args)
                print("controller-under-test")
                return 3
            rc = entry.run_once(
                ["--once"], platform="nt", executable="C:/conda/pythonw.exe",
                state=Path(td), controller_main=controller)
            self.assertEqual(rc, 3)
            self.assertEqual(seen, [["--once"]])
            rec = json.loads((Path(td) / "last.json").read_text("utf-8"))
            self.assertEqual(rec["status"], "BSA449_CONTROLLER_REVIEW_HOLD")
            self.assertEqual(rec["exitCode"], 3)
            self.assertFalse(rec["academicAcceptanceAdvancedByLauncher"])
            self.assertFalse(rec["publicationAuthorizedByLauncher"])
            self.assertFalse(rec["headlessRuntimeVerificationClaimed"])
            self.assertEqual(
                rec["controllerSourceSha256"],
                sha256(entry.CONTROLLER.read_bytes()).hexdigest())
            log = (Path(td) / entry.LOG_NAME).read_text("utf-8")
            self.assertIn("controller-under-test", log)
            self.assertIn("BSA449 finished", log)

    def test_bsa449_entry_catches_exceptions_into_log_and_failure_receipt(self):
        with tempfile.TemporaryDirectory() as td:
            def fail(args):
                raise RuntimeError("injected-fault")
            rc = entry.run_once(
                ["--once"], platform="nt", executable="C:/conda/pythonw.exe",
                state=Path(td), controller_main=fail)
            self.assertEqual(rc, 70)
            rec = json.loads((Path(td) / "last.json").read_text("utf-8"))
            self.assertEqual(rec["status"], "BSA449_CONTROLLER_FAILED_OR_HELD")
            self.assertEqual(rec["exitCode"], 70)
            self.assertIn("injected-fault", (Path(td) / entry.LOG_NAME).read_text("utf-8"))

    def test_bsa449_untrusted_controller_exit_does_not_become_success(self):
        with tempfile.TemporaryDirectory() as td:
            rc = entry.run_once(
                ["--once"], platform="nt", executable="C:/conda/pythonw.exe",
                state=Path(td), controller_main=lambda args: "success")
            self.assertEqual(rc, 70)

    def test_bsa449_symlinked_log_is_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "target.txt").write_text("private", encoding="utf-8")
            try:
                (root / entry.LOG_NAME).symlink_to(root / "target.txt")
            except (OSError, NotImplementedError):
                self.skipTest("Windows symlink privilege unavailable")
            with self.assertRaisesRegex(quiet.HeadlessLaunchHold, "UNSAFE_LOG_PATH"):
                entry.run_once(
                    ["--once"], platform="nt", executable="C:/conda/pythonw.exe",
                    state=root, controller_main=lambda args: 0)
            self.assertEqual((root / "target.txt").read_text("utf-8"), "private")

    def test_bsa449_existing_BSA400_and_governor_use_guarded_child_helper(self):
        root = Path(__file__).resolve().parents[1]
        controller = (root / "scripts/bosla_bsa400_continuation_supervisor.py").read_text("utf-8")
        governor = (root / "scripts/bosla_portable_development_governor.py").read_text("utf-8")
        self.assertIn("run_captured_without_console(", controller)
        self.assertIn("console_python_for_captured_child(sys.executable)", controller)
        self.assertIn("run_captured_without_console(argv, cwd=cwd, timeout=timeout)", governor)
        self.assertIn("CREATE_NO_WINDOW", quiet.__doc__ or "")

    def test_bsa449_same_parent_does_not_spawn_consoles_on_fake_run(self):
        with tempfile.TemporaryDirectory() as td:
            with patch("subprocess.Popen", side_effect=AssertionError("no direct Popen expected")):
                self.assertEqual(
                    entry.run_once(["--once"], platform="nt",
                                   executable="C:/conda/pythonw.exe",
                                   state=Path(td), controller_main=lambda _: 0), 0)


if __name__ == "__main__":
    unittest.main()
