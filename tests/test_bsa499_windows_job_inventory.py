"""BSA499: source-free process containment and exit-race fault injection."""
import os
from pathlib import Path
import subprocess
import sys
import time
import unittest
from unittest.mock import Mock, patch

from app_generator.runtime import bsa499_windows_job_inventory as jobs
from scripts import bosla_bsa484_actual_input_desktop_witness as probe
from scripts import bosla_bsa490_monitored_first_send as send


class InventoryTests(unittest.TestCase):
    def test_fast_parent_exit_keeps_complete_kernel_accounting(self):
        inventory = jobs.Inventory(101)
        inventory.observe([102, 103])
        self.assertTrue(inventory.complete(3, 0))
        self.assertFalse(inventory.complete(3, 1))

    def test_missed_short_lived_child_is_not_a_pass(self):
        inventory = jobs.Inventory(101)
        inventory.observe([102])
        self.assertFalse(inventory.complete(3, 0))
        self.assertFalse(inventory.complete(1, 0))
        self.assertFalse(inventory.complete(True, 0))

    def test_duplicate_exit_notifications_never_inflate_accounting(self):
        inventory = jobs.Inventory(101)
        inventory.observe([101, 102, 102])
        self.assertTrue(inventory.complete(2, 0))
        self.assertFalse(inventory.complete(3, 0))
        with self.assertRaises(jobs.JobInventoryHold):
            inventory.observe([0])

    def test_bound_fail_closed(self):
        inventory = jobs.Inventory(1)
        with self.assertRaises(jobs.JobInventoryHold):
            inventory.observe(range(2, jobs.MAX_MEMBERS + 2))

    def launch(self, *, attach_error=False, resume_error=False, flags=0x08000000):
        events = []
        job = Mock()
        proc = Mock(pid=101, returncode=None)
        proc.poll.return_value = None
        def popen(_args, **kw):
            events.append(("create", kw["creationflags"]))
            return proc
        def attach(_proc):
            events.append("attach")
            if attach_error:
                raise jobs.JobInventoryHold("denied")
        def resume(process):
            events.append(("resume", process.pid))
            if resume_error:
                raise RuntimeError("denied")
        job.attach.side_effect = attach
        with patch.object(jobs.os, "name", "nt"), patch.object(
                jobs.subprocess, "CREATE_NO_WINDOW", 0x08000000, create=True):
            try:
                out = jobs.launch_contained(job, ["root"], popen=popen,
                                            resume=resume, shell=False,
                                            creationflags=flags)
            except jobs.JobInventoryHold:
                out = None
        return events, job, proc, out

    def test_root_waits_for_job_before_resume(self):
        events, job, proc, out = self.launch()
        self.assertEqual(events, [("create", 0x08000004), "attach", ("resume", 101)])
        self.assertIs(out, proc)
        job.close.assert_not_called()

    def test_attach_failure_kills_suspended_root_never_resumes(self):
        events, job, proc, out = self.launch(attach_error=True)
        self.assertEqual(events, [("create", 0x08000004), "attach"])
        self.assertIsNone(out)
        proc.kill.assert_called_once()
        job.close.assert_called_once()

    def test_resume_failure_kills_job_root_no_second_launch(self):
        events, job, proc, out = self.launch(resume_error=True)
        self.assertEqual(events, [("create", 0x08000004), "attach", ("resume", 101)])
        self.assertIsNone(out)
        proc.kill.assert_called_once()
        job.close.assert_called_once()

    def test_breakaway_and_missing_no_window_rejected_before_create(self):
        # CREATE_NEW_CONSOLE and DETACHED_PROCESS would override no-window.
        for flags in (0, 0x01000000 | 0x08000000, 0x08000010, 0x08000008):
            events, _job, _proc, out = self.launch(flags=flags)
            self.assertEqual(events, [])
            self.assertIsNone(out)

    def test_preflight_and_real_send_both_use_kernel_inventory(self):
        for module in (probe, send):
            src = Path(module.__file__).read_text(encoding="utf-8")
            self.assertIn("launch_contained(", src)
            self.assertIn("job.inventory.complete(total, active)", src)
            self.assertIn("job.close()", src)
            self.assertIn("focus_owners &", src)
            self.assertNotIn(".children(recursive=True)", src)


def actual_windows_short_lived_tree():
    """Hosted/native Windows: harmless root + child; no Codex, no Send."""
    job = jobs.WindowsJob()
    proc = None
    try:
        script = ("import os,subprocess,sys; "
                  "child=subprocess.check_output([sys.executable,'-c','import os; print(os.getpid())'], "
                  "creationflags=subprocess.CREATE_NO_WINDOW); "
                  "print(os.getpid()); print(child.decode().strip())")
        proc = jobs.launch_contained(
            job, [sys.executable, "-c", script], shell=False,
            creationflags=subprocess.CREATE_NO_WINDOW,
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        deadline = time.monotonic() + 12
        # Deliberately do not poll the root tree during the short child lifetime.
        proc.wait(timeout=10)
        while time.monotonic() < deadline:
            total, active = job.collect()
            if job.inventory.complete(total, active):
                # Windows hosted Python may include launcher/shim processes.
                # Independently check the actual parent and child reported PIDs
                # and all accounted job members, not a fixed process count.
                output, error = proc.communicate(timeout=3)
                reported = [int(row) for row in output.decode("ascii").splitlines()]
                if (total < 2 or proc.returncode != 0 or error or len(reported) != 2
                        or reported[0] == reported[1]
                        or not set(reported).issubset(job.inventory.seen)):
                    raise AssertionError((total, active, proc.returncode, reported))
                return
            time.sleep(0.02)
        raise AssertionError(("kernel inventory incomplete", total, active, job.inventory.seen))
    finally:
        job.close()
        if proc is not None:
            proc.communicate(timeout=3)


class NativeWindowsJobInventoryTests(unittest.TestCase):
    @unittest.skipUnless(os.name == "nt", "native Windows process containment")
    def test_windows_kernel_observes_exited_child(self):
        actual_windows_short_lived_tree()
