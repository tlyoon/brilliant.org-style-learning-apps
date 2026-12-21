"""BSA484: observe real Windows input desktop during a zero-Send Codex test.

A Desktop Commander process may execute on a different WinSta0 desktop from
the owner's current input desktop. GetForegroundWindow() there returning zero
is NOT proof of zero focus theft. This module explicitly attaches a fresh
observer thread to OpenInputDesktop() without switching the user's desktop.
Only '--version' may be executed. This code NEVER invokes a model.
"""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
import subprocess
import threading
import time
from typing import Any

from app_generator.runtime.bsa499_windows_job_inventory import WindowsJob, launch_contained

MIN_SAMPLES = 5
MAX_TIMEOUT_SECONDS = 12


class QuietProbeHold(ValueError):
    """No source-pinned, actual-input-desktop safe evidence was obtained."""


def _digest(path: Path, expected: str) -> str:
    if (type(expected) is not str or len(expected) != 64
            or any(c not in "0123456789abcdef" for c in expected)):
        raise QuietProbeHold("BSA484_MISSING_REVIEWED_EXACT_BINARY_SHA")
    if path.is_symlink() or not path.is_file():
        raise QuietProbeHold("BSA484_UNSAFE_LAUNCH_FILE")
    computed = hashlib.sha256(path.read_bytes()).hexdigest()
    if computed != expected:
        raise QuietProbeHold("BSA484_LAUNCH_BINARY_CHANGED")
    return computed


def assess_no_send_probe(sample: dict) -> dict:
    """Pure adversarially testable decision; never turns this into Send approval."""
    if type(sample) is not dict:
        raise QuietProbeHold("BSA484_NONOBJECT_PROBE")
    passed = (
        sample.get("inputDesktopName") == "Default"
        and sample.get("actualInputDesktopObserved") is True
        and sample.get("foregroundInitiallyPresent") is True
        and type(sample.get("sampleCount")) is int
        and sample["sampleCount"] >= MIN_SAMPLES
        and sample.get("foregroundChanged") is False
        and sample.get("ownedVisibleWindowCount") == 0
        and sample.get("cliOrDescendantTookFocus") is False
        and sample.get("exitCode") == 0
        and sample.get("childInventoryComplete") is True
        and sample.get("exactSourceBinaryHashesMatched") is True
        and sample.get("onlyVersionFlagExecuted") is True
        and sample.get("launchedWithoutShell") is True
        and sample.get("windowsCreateNoWindow") is True
    )
    # An operator's separate reviewed, authenticated live model-send witness is
    # required. An author-produced '--version' smoke test cannot self-certify.
    return {
        "status": ("BSA484_ACTUAL_INPUT_DESKTOP_VERSION_QUIET"
                   if passed else "BSA484_ACTUAL_INPUT_DESKTOP_NOT_ACCEPTED"),
        "noModelRequest": True,
        "actualInputDesktopProbePassed": bool(passed),
        "independentWitnessVerified": False,
        "realModelSendQuietHostAccepted": False,
        "codexInvoked": False,
        "newAcademicAdmissions": 0,
        "studentPublicationAuthorized": False,
    }


def run_pinned_version_probe(*, node: Path, codex_js: Path,
                             expected_node_sha256: str,
                             expected_codex_js_sha256: str,
                             timeout_seconds: float = 7.0) -> dict:
    """One finite, silent probe. No browser, shell, model Send or credentials."""
    if os.name != "nt":
        raise QuietProbeHold("BSA484_WINDOWS_ONLY")
    if not (1 <= timeout_seconds <= MAX_TIMEOUT_SECONDS):
        raise QuietProbeHold("BSA484_UNBOUNDED_TIMEOUT")
    node = Path(node)
    codex_js = Path(codex_js)
    if (node.name.lower() != "node.exe" or codex_js.name.lower() != "codex.js"
            or "@openai" not in [p.lower() for p in codex_js.parts]
            or not codex_js.parent.name.lower() == "bin"):
        raise QuietProbeHold("BSA484_UNREVIEWED_LAUNCH_ANATOMY")
    _digest(node, expected_node_sha256)
    _digest(codex_js, expected_codex_js_sha256)

    import ctypes
    from ctypes import wintypes

    user = ctypes.WinDLL("user32", use_last_error=True)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    user.OpenInputDesktop.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    user.OpenInputDesktop.restype = wintypes.HANDLE
    user.SetThreadDesktop.argtypes = [wintypes.HANDLE]
    user.SetThreadDesktop.restype = wintypes.BOOL
    user.GetThreadDesktop.argtypes = [wintypes.DWORD]
    user.GetThreadDesktop.restype = wintypes.HANDLE
    user.GetUserObjectInformationW.argtypes = [
        wintypes.HANDLE, wintypes.INT, ctypes.c_void_p, wintypes.DWORD,
        ctypes.POINTER(wintypes.DWORD),
    ]
    user.GetForegroundWindow.restype = wintypes.HWND
    user.GetWindowThreadProcessId.argtypes = [
        wintypes.HWND, ctypes.POINTER(wintypes.DWORD),
    ]
    user.IsWindowVisible.argtypes = [wintypes.HWND]
    user.IsWindowVisible.restype = wintypes.BOOL
    callback_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    user.EnumWindows.argtypes = [callback_type, wintypes.LPARAM]
    user.EnumWindows.restype = wintypes.BOOL
    user.CloseDesktop.argtypes = [wintypes.HANDLE]
    kernel.GetCurrentThreadId.restype = wintypes.DWORD

    started = threading.Event()
    completed = threading.Event()
    target_pids: set[int] = set()
    observer_error = threading.Event()
    visible_owners: set[tuple[int, int]] = set()
    focus_owners: set[int] = set()
    facts: dict[str, Any] = {
        "inputDesktopName": "",
        "actualInputDesktopObserved": False,
        "foregroundInitiallyPresent": False,
        "foregroundChanged": True,
        "cliOrDescendantTookFocus": True,
        "ownedVisibleWindowCount": -1,
        "sampleCount": 0,
        "exitCode": None,
        "childInventoryComplete": False,
        "inventoryMethod": "BSA499_KERNEL_JOB_ACCOUNTING",
        "jobTotalProcesses": -1, "jobActiveProcesses": -1, "jobObservedUniqueProcesses": 0,
        "exactSourceBinaryHashesMatched": True,
        "onlyVersionFlagExecuted": True,
        "launchedWithoutShell": True,
        "windowsCreateNoWindow": True,
    }

    def witness() -> None:
        desktop = None
        try:
            desktop = user.OpenInputDesktop(0, False, 0x0001 | 0x0002 | 0x0040)
            if not desktop or not user.SetThreadDesktop(desktop):
                return
            # Attach only this fresh observer thread; never SwitchDesktop().
            current = user.GetThreadDesktop(kernel.GetCurrentThreadId())
            name_buffer = ctypes.create_unicode_buffer(128)
            needed = wintypes.DWORD()
            if not user.GetUserObjectInformationW(
                    current, 2, name_buffer, ctypes.sizeof(name_buffer), ctypes.byref(needed)):
                return
            facts["inputDesktopName"] = name_buffer.value
            facts["actualInputDesktopObserved"] = name_buffer.value == "Default"

            def foreground() -> tuple[int, int]:
                hwnd = user.GetForegroundWindow()
                if not hwnd:
                    return 0, 0
                owned = wintypes.DWORD()
                user.GetWindowThreadProcessId(hwnd, ctypes.byref(owned))
                return int(hwnd), int(owned.value)

            baseline = foreground()
            facts["foregroundInitiallyPresent"] = baseline[0] != 0 and baseline[1] != 0
            facts["foregroundChanged"] = False
            facts["cliOrDescendantTookFocus"] = False
            facts["ownedVisibleWindowCount"] = 0
            started.set()
            while not completed.wait(0.015):
                window, owner_pid = foreground()
                facts["sampleCount"] += 1
                if window != baseline[0] or owner_pid != baseline[1]:
                    facts["foregroundChanged"] = True
                if owner_pid:
                    focus_owners.add(owner_pid)
                if owner_pid in target_pids:
                    facts["cliOrDescendantTookFocus"] = True

                def visit(hwnd: int, unused: int) -> bool:
                    if user.IsWindowVisible(hwnd):
                        process_id = wintypes.DWORD()
                        user.GetWindowThreadProcessId(hwnd, ctypes.byref(process_id))
                        if not process_id.value:
                            observer_error.set()
                        else:
                            visible_owners.add((int(hwnd), int(process_id.value)))
                    return True
                if len(visible_owners) > 100000 or len(focus_owners) > 100000:
                    observer_error.set()
                    break
                if not user.EnumWindows(callback_type(visit), 0):
                    observer_error.set()
                    break
                # Membership may arrive after the window observation. Retain
                # ownership for final reconciliation against all job members.
                facts["ownedVisibleWindowCount"] = sum(
                    pid in target_pids for _hwnd, pid in visible_owners)
        except (OSError, ValueError, AttributeError):
            observer_error.set()
        finally:
            started.set()
            if desktop:
                user.CloseDesktop(desktop)

    observer = threading.Thread(target=witness, daemon=True)
    observer.start()
    if not started.wait(timeout=3) or not facts["actualInputDesktopObserved"]:
        completed.set()
        observer.join(timeout=2)
        raise QuietProbeHold("BSA484_REAL_INPUT_DESKTOP_OBSERVER_UNAVAILABLE")

    # Historical BSA488 locked-desktop recovery also applies when the
    # foreground disappears before any launch. No version process has begun.
    if not facts["foregroundInitiallyPresent"]:
        completed.set()
        observer.join(timeout=2)
        raise QuietProbeHold("BSA484_FOREGROUND_UNAVAILABLE_BEFORE_LAUNCH")

    si = subprocess.STARTUPINFO()
    si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    si.wShowWindow = subprocess.SW_HIDE
    created = time.monotonic()
    job = None
    proc = None
    try:
        job = WindowsJob()
        proc = launch_contained(
            job, [str(node), str(codex_js), "--version"],
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, shell=False, close_fds=True,
            creationflags=subprocess.CREATE_NO_WINDOW, startupinfo=si,
        )
        target_pids.add(proc.pid)
        deadline = created + timeout_seconds
        while True:
            total, active = job.collect()
            target_pids.update(job.inventory.seen)
            if proc.poll() is not None and active == 0:
                # Read notifications after the final kernel accounting update.
                total, active = job.collect()
                target_pids.update(job.inventory.seen)
                facts["childInventoryComplete"] = job.inventory.complete(total, active)
                facts.update(jobTotalProcesses=total, jobActiveProcesses=active,
                             jobObservedUniqueProcesses=len(job.inventory.seen))
                break
            if (observer_error.is_set() or facts["cliOrDescendantTookFocus"]
                    or facts["ownedVisibleWindowCount"] > 0
                    or time.monotonic() >= deadline):
                job.terminate()
                break
            time.sleep(0.01)
        output, error = proc.communicate(timeout=2)
        facts["exitCode"] = proc.returncode
        facts["versionReply"] = output.decode("utf-8", "replace").strip()[:100]
        facts["stderrPresent"] = bool(error)
        time.sleep(0.1)
    finally:
        if job is not None:
            job.close()
        completed.set()
        observer.join(timeout=3)
        if observer.is_alive() or observer_error.is_set():
            facts["childInventoryComplete"] = False
        if not observer.is_alive():
            facts["cliOrDescendantTookFocus"] |= bool(focus_owners & target_pids)
            facts["ownedVisibleWindowCount"] = sum(
                pid in target_pids for _hwnd, pid in visible_owners)
    result = assess_no_send_probe(facts)
    return {
        **result,
        "observedInputDesktop": facts["inputDesktopName"],
        "foregroundInitiallyPresent": facts["foregroundInitiallyPresent"],
        "exitCode": facts["exitCode"],
        "onlyVersionFlagExecuted": facts["onlyVersionFlagExecuted"],
        "launchedWithoutShell": facts["launchedWithoutShell"],
        "windowsCreateNoWindow": facts["windowsCreateNoWindow"],
        "sampleCount": facts["sampleCount"],
        "foregroundChanged": facts["foregroundChanged"],
        "ownedVisibleWindowCount": facts["ownedVisibleWindowCount"],
        "cliOrDescendantTookFocus": facts["cliOrDescendantTookFocus"],
        "childInventoryComplete": facts["childInventoryComplete"],
        **{k: facts[k] for k in ("inventoryMethod", "jobTotalProcesses",
                                "jobActiveProcesses", "jobObservedUniqueProcesses")},
        "nodeSha256": expected_node_sha256,
        "codexJsSha256": expected_codex_js_sha256,
        "versionReply": facts.get("versionReply"),
        "sourceBinaryHashesMatched": True,
    }

