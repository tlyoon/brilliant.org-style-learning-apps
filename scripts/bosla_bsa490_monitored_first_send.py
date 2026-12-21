"""BSA490: measured first real Codex Send without pre-supposing a Send witness.

This component runs only inside a separately authorized L3 code worker.
It does not start the BSA400 controller, create a task, sign science, approve a
PR or grant any future model permission. A successful --version smoke test is
NOT a substitute for observing the actual first model Send. The observer
attaches to the real Windows INPUT desktop in another thread *before* launch.
A failure leaves the already reserved BSA465 / GitHub claim unreplayable.
"""
from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys
import threading
import time
from typing import Any

from scripts import bosla_bsa483_engineering_role_gate as role
from app_generator.runtime.bsa499_windows_job_inventory import WindowsJob, launch_contained

MAX_SECONDS = 1200
MAX_INPUT_IDLE_MS = 180_000
MIN_OBSERVATIONS = 5
FAIL_CLOSED_EXIT = 97


class PilotHold(ValueError):
    """Unsafe or unverifiable physical host; never start a model."""


def summarize_real_send(sample: dict) -> dict:
    """Decide from measured facts, never infer independent academic review."""
    if type(sample) is not dict:
        raise PilotHold("BSA490_INVALID_WITNESS_REPORT")
    safe = (
        sample.get("inputDesktopName") == "Default"
        and sample.get("actualInputDesktopObserved") is True
        and sample.get("ownerSessionVerified") is True
        and sample.get("observerReadyBeforeLaunch") is True
        and sample.get("windowsCreateNoWindow") is True
        and sample.get("launchedWithoutShell") is True
        and sample.get("foregroundInitiallyPresent") is True
        and type(sample.get("sampleCount")) is int
        and sample["sampleCount"] >= MIN_OBSERVATIONS
        and sample.get("focusChanged") is False
        and sample.get("ownedVisibleWindowCount") == 0
        and sample.get("cliOrDescendantTookFocus") is False
        and sample.get("childInventoryComplete") is True
        and sample.get("observerJoined") is True
        and sample.get("modelProcessStarted") is True
    )
    return {
        "status": ("BSA490_REAL_SEND_QUIET_OBSERVED"
                   if safe else "BSA490_REAL_SEND_HOST_ACCEPTANCE_FAILED"),
        "quietHostObserved": bool(safe),
        "modelProcessStarted": sample.get("modelProcessStarted") is True,
        "independentWitnessVerified": False,
        "academicScienceReviewed": False,
        "protectedMergeAuthorized": False,
        "newAcademicAdmissions": 0,
        "studentPublicationAuthorized": False,
    }


def _start_input_desktop_observer(facts: dict, ready: threading.Event,
                                  stop: threading.Event,
                                  target_pids: set[int],
                                  visible_owners: set[tuple[int, int]],
                                  focus_owners: set[int]) -> threading.Thread:
    """Observe the *input* desktop, not a sandbox's possibly empty desktop."""
    import ctypes
    from ctypes import wintypes
    import psutil

    def observe() -> None:
        desktop = None
        try:
            user = ctypes.WinDLL("user32", use_last_error=True)
            kernel = ctypes.WinDLL("kernel32", use_last_error=True)
            user.OpenInputDesktop.argtypes = [
                wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
            user.OpenInputDesktop.restype = wintypes.HANDLE
            user.SetThreadDesktop.argtypes = [wintypes.HANDLE]
            user.SetThreadDesktop.restype = wintypes.BOOL
            user.GetThreadDesktop.argtypes = [wintypes.DWORD]
            user.GetThreadDesktop.restype = wintypes.HANDLE
            user.GetForegroundWindow.restype = wintypes.HWND
            user.GetWindowThreadProcessId.argtypes = [
                wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
            user.IsWindowVisible.argtypes = [wintypes.HWND]
            user.IsWindowVisible.restype = wintypes.BOOL
            user.EnumWindows.argtypes = [
                ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND,
                                   wintypes.LPARAM), wintypes.LPARAM]
            user.EnumWindows.restype = wintypes.BOOL
            user.GetUserObjectInformationW.argtypes = [
                wintypes.HANDLE, wintypes.INT, ctypes.c_void_p,
                wintypes.DWORD, ctypes.POINTER(wintypes.DWORD)]
            kernel.GetCurrentThreadId.restype = wintypes.DWORD
            desktop = user.OpenInputDesktop(0, False, 0x0001 | 0x0002 | 0x0040)
            if not desktop or not user.SetThreadDesktop(desktop):
                return
            buf = ctypes.create_unicode_buffer(128)
            needed = wintypes.DWORD()
            current = user.GetThreadDesktop(kernel.GetCurrentThreadId())
            if not user.GetUserObjectInformationW(
                    current, 2, buf, ctypes.sizeof(buf), ctypes.byref(needed)):
                return
            hwnd = user.GetForegroundWindow()
            owner = wintypes.DWORD()
            if hwnd:
                user.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
            if not owner.value:
                return
            try:
                foreground_owner = psutil.Process(owner.value).username()
                running_owner = psutil.Process(os.getpid()).username()
            except (psutil.Error, OSError):
                return
            facts["inputDesktopName"] = buf.value
            facts["actualInputDesktopObserved"] = buf.value == "Default"
            facts["foregroundInitiallyPresent"] = bool(hwnd)
            facts["ownerSessionVerified"] = (
                foreground_owner.casefold() == running_owner.casefold())
            if (buf.value != "Default" or not hwnd
                    or facts["ownerSessionVerified"] is not True):
                return
            baseline = int(hwnd)
            callback = ctypes.WINFUNCTYPE(
                wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
            facts["observerReadyBeforeLaunch"] = True
            ready.set()
            while not stop.wait(0.02):
                focus = user.GetForegroundWindow()
                facts["sampleCount"] += 1
                if int(focus or 0) != baseline:
                    facts["focusChanged"] = True
                owned = wintypes.DWORD()
                if focus:
                    user.GetWindowThreadProcessId(focus, ctypes.byref(owned))
                if int(owned.value) != int(owner.value):
                    facts["focusChanged"] = True
                if owned.value:
                    focus_owners.add(int(owned.value))
                if int(owned.value) in target_pids:
                    facts["cliOrDescendantTookFocus"] = True

                def visit(window: int, unused: int) -> bool:
                    if user.IsWindowVisible(window):
                        pid = wintypes.DWORD()
                        user.GetWindowThreadProcessId(window, ctypes.byref(pid))
                        if pid.value:
                            visible_owners.add((int(window), int(pid.value)))
                        else:
                            facts["observerError"] = True
                    return True
                if not user.EnumWindows(callback(visit), 0):
                    facts["observerError"] = True
                    break
                facts["ownedVisibleWindowCount"] = sum(
                    pid in target_pids for _window, pid in visible_owners)
                if len(visible_owners) > 100000 or len(focus_owners) > 100000:
                    facts["observerError"] = True
                    break
        except (OSError, ValueError, AttributeError):
            facts["observerError"] = True
        finally:
            ready.set()
            # Avoid leaking the input-desktop handle across worker invocations.
            if desktop:
                try:
                    user.CloseDesktop.argtypes = [wintypes.HANDLE]
                    user.CloseDesktop(desktop)
                except (AttributeError, OSError):
                    pass

    task = threading.Thread(target=observe, name="BSA490-input-desktop-witness",
                            daemon=True)
    task.start()
    return task


class MonitoredFirstSend:
    """subprocess.run-compatible callback for BSA465.execute_once.

    A caller must construct a new instance for ONE Send. It records measured
    evidence and deliberately never advertises independent scientific approval.
    """

    def __init__(self) -> None:
        self.called = False
        self.report: dict | None = None

    def __call__(self, args: list[str], **kw: Any):
        if self.called:
            raise PilotHold("BSA490_SECOND_SEND_FORBIDDEN")
        self.called = True
        if (os.name != "nt" or Path(sys.executable).name.casefold() != "pythonw.exe"
                or type(args) is not list or len(args) != 18
                or Path(args[0]).name.casefold() != "node.exe"
                or Path(args[1]).name != "codex.js"
                or args[2] != "exec"
                or args[3:5] != ["-C", str(kw.get("cwd", ""))]
                or args[5:7] != ["-m", role.EXPECTED_MODEL]
                or args[7:9] != ["-s", "workspace-write"]
                or args[9:11] != ["--color", "never"]
                or args[11:13] != ["-c", 'approval_policy="never"']
                or args[13:15] != ["-c", 'model_reasoning_effort="high"']
                or args[15] != "-o"
                or args[-1] != "-"
                or "--dangerously-bypass-approvals-and-sandbox" in args
                or kw.get("shell") is True
                or type(kw.get("input")) is not str
                or kw.get("stdout") is None
                or type(kw.get("env")) is not dict
                or kw.get("stderr") is not subprocess.STDOUT
                or kw.get("timeout", 0) > MAX_SECONDS
                or kw.get("timeout", 0) < 1
                or (kw.get("creationflags", 0) & subprocess.CREATE_NO_WINDOW) == 0
                or kw.get("startupinfo") is None
                or kw["startupinfo"].wShowWindow != subprocess.SW_HIDE
                or not (kw["startupinfo"].dwFlags &
                        subprocess.STARTF_USESHOWWINDOW)):
            raise PilotHold("BSA490_NATIVE_QUIET_EXECUTION_REQUIREMENTS_MISSING")
        # The preflight is already required by BSA465's first-Send supervisor;
        # this is an additional *during-Send* observation, not a replacement.
        import ctypes
        from ctypes import wintypes
        k = ctypes.WinDLL("kernel32", use_last_error=True)
        u = ctypes.WinDLL("user32", use_last_error=True)
        if int(k.GetConsoleWindow()) != 0:
            raise PilotHold("BSA490_PARENT_CONSOLE_ATTACHED")
        class LASTINPUTINFO(ctypes.Structure):
            _fields_ = [("cbSize", wintypes.UINT), ("dwTime", wintypes.DWORD)]
        last = LASTINPUTINFO(ctypes.sizeof(LASTINPUTINFO), 0)
        if not u.GetLastInputInfo(ctypes.byref(last)):
            raise PilotHold("BSA490_LAST_INPUT_UNAVAILABLE")
        k.GetTickCount64.restype = ctypes.c_ulonglong
        tick = int(k.GetTickCount64()) & 0xFFFFFFFF
        if (tick - last.dwTime) & 0xFFFFFFFF > MAX_INPUT_IDLE_MS:
            raise PilotHold("BSA490_OWNER_DESKTOP_NOT_RECENTLY_ACTIVE")
        facts = {
            "inputDesktopName": None, "actualInputDesktopObserved": False,
            "ownerSessionVerified": False,
            "observerReadyBeforeLaunch": False,
            "windowsCreateNoWindow": True, "launchedWithoutShell": True,
            "foregroundInitiallyPresent": False, "sampleCount": 0,
            "focusChanged": False, "ownedVisibleWindowCount": 0,
            "cliOrDescendantTookFocus": False,
            "childInventoryComplete": False, "observerJoined": False,
            "inventoryMethod": "BSA499_KERNEL_JOB_ACCOUNTING",
            "jobTotalProcesses": -1, "jobActiveProcesses": -1, "jobObservedUniqueProcesses": 0,
            "modelProcessStarted": False,
        }
        ready, stop, pids = threading.Event(), threading.Event(), set()
        visible_owners, focus_owners = set(), set()
        observer = _start_input_desktop_observer(
            facts, ready, stop, pids, visible_owners, focus_owners)
        proc = None
        job = None
        try:
            if not ready.wait(3) or facts["observerReadyBeforeLaunch"] is not True:
                raise PilotHold("BSA490_ACTUAL_INPUT_DESKTOP_UNOBSERVABLE")
            # Assign the suspended root before it can execute or create any
            # descendant. A failed assignment never starts an unconfined Send.
            job = WindowsJob()
            proc = launch_contained(
                job, args, cwd=kw.get("cwd"), stdin=subprocess.PIPE,
                stdout=kw.get("stdout"), stderr=subprocess.STDOUT,
                text=kw.get("text", True),
                encoding=kw.get("encoding", "utf-8"),
                errors=kw.get("errors", "replace"),
                env=kw.get("env"), shell=False,
                creationflags=kw["creationflags"],
                startupinfo=kw["startupinfo"])
            facts["modelProcessStarted"] = True
            pids.add(proc.pid)
            deadline = time.monotonic() + kw["timeout"]
            prompt = kw.get("input", "")
            if proc.stdin is not None:
                proc.stdin.write(prompt)
                proc.stdin.close()
                proc.stdin = None
            while True:
                total, active = job.collect()
                pids.update(job.inventory.seen)
                if (facts.get("focusChanged") is True
                        or facts.get("cliOrDescendantTookFocus") is True
                        or facts.get("ownedVisibleWindowCount", 0) > 0
                        or facts.get("observerError") is True):
                    facts["hostViolationTerminated"] = True
                    job.terminate()
                    break
                if proc.poll() is not None and active == 0:
                    total, active = job.collect()
                    pids.update(job.inventory.seen)
                    facts["childInventoryComplete"] = job.inventory.complete(total, active)
                    facts.update(jobTotalProcesses=total, jobActiveProcesses=active,
                                 jobObservedUniqueProcesses=len(job.inventory.seen))
                    break
                if time.monotonic() >= deadline:
                    job.terminate()
                    facts["timedOut"] = True
                    break
                time.sleep(0.025)
            proc.wait(timeout=3)
        except (OSError, ValueError, TimeoutError, RuntimeError, subprocess.TimeoutExpired) as exc:
            facts["runtimeError"] = type(exc).__name__
        finally:
            if job is not None:
                job.close()
            if proc is not None and proc.poll() is None:
                try:
                    proc.wait(timeout=3)
                except (OSError, subprocess.TimeoutExpired):
                    facts["childInventoryComplete"] = False
            stop.set()
            observer.join(timeout=3)
            facts["observerJoined"] = not observer.is_alive()
            if facts["observerJoined"]:
                facts["cliOrDescendantTookFocus"] |= bool(focus_owners & pids)
                facts["ownedVisibleWindowCount"] = sum(
                    pid in pids for _window, pid in visible_owners)
            else:
                facts["childInventoryComplete"] = False
        report = summarize_real_send(facts)
        report.update({k: facts[k] for k in ("inventoryMethod", "jobTotalProcesses",
                                             "jobActiveProcesses", "jobObservedUniqueProcesses")})
        if (facts.get("observerError") or facts.get("timedOut")
                or facts.get("runtimeError") or facts.get("hostViolationTerminated")):
            report["status"] = "BSA490_REAL_SEND_HOST_ACCEPTANCE_FAILED"
            report["quietHostObserved"] = False
        self.report = report
        actual = proc.returncode if proc is not None else FAIL_CLOSED_EXIT
        exit_code = (actual if report["quietHostObserved"] and actual is not None
                     else FAIL_CLOSED_EXIT)
        return subprocess.CompletedProcess(args, exit_code)

