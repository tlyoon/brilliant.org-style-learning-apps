"""BSA488: real windowless, separately observed Windows desktop preflight.

A no-popup *test*, not a Codex permission, L2 authorization, science review,
model-access claim, or proof that a later worker is safe without fresh checks.
The observer is a separate Python process; it watches foreground/focus and
a nested child spawned with CREATE_NO_WINDOW. No shell, UAC, new task or GUI.
"""
from __future__ import annotations

import ctypes
from ctypes import wintypes
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from app_generator.runtime.bsa449_headless_launch import (
    no_console_subprocess_kwargs,
)
from scripts import bosla_portable_development_governor as governor

MAX_IDLE_MS = 180_000
MAX_OBSERVER_OUTPUT = 2048
MAX_TEST_SECONDS = 9

# The worker's observer is a distinct Windows process, not a booleans-only
# receipt. Its nested child is a different process and must have no console.
_OBSERVER = r'''
import ctypes, json, os, subprocess, sys, time
from ctypes import wintypes
u = ctypes.windll.user32
k = ctypes.windll.kernel32
first = int(u.GetForegroundWindow())
win = int(k.GetConsoleWindow())
info = subprocess.STARTUPINFO()
info.dwFlags |= subprocess.STARTF_USESHOWWINDOW
info.wShowWindow = subprocess.SW_HIDE
nested = "import ctypes,json,time; print(json.dumps({'pid':__import__('os').getpid(),'console':int(ctypes.windll.kernel32.GetConsoleWindow())}),flush=True);time.sleep(0.35)"
child = subprocess.Popen(
    [sys.executable, "-B", "-c", nested], shell=False,
    creationflags=subprocess.CREATE_NO_WINDOW, startupinfo=info,
    stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    text=True)
focus_changed = False
popup_seen = False
def has_visible_window(pid):
    found = [False]
    def cb(hwnd, value):
        if u.IsWindowVisible(hwnd):
            owner = ctypes.c_ulong()
            u.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
            if owner.value == pid:
                found[0] = True
        return True
    u.EnumWindows(ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)(cb), 0)
    return found[0]
while child.poll() is None:
    if int(u.GetForegroundWindow()) != first:
        focus_changed = True
    if has_visible_window(child.pid) or has_visible_window(os.getpid()):
        popup_seen = True
    time.sleep(0.02)
out, err = child.communicate(timeout=2)
try:
    nested_proof = json.loads(out)
except (ValueError, TypeError):
    nested_proof = {}
print(json.dumps({
    "observerPid": os.getpid(), "observerConsole": win,
    "nestedPid": child.pid, "nestedReturnedPid": nested_proof.get("pid"),
    "nestedConsole": nested_proof.get("console"),
    "nestedExit": child.returncode,
    "foregroundBefore": first, "foregroundAfter": int(u.GetForegroundWindow()),
    "focusChanged": focus_changed, "consolePopupObserved": popup_seen,
    "stderrEmpty": not bool(err), "nestedOutputLines": len(out.splitlines())
}), flush=True)
'''


class QuietHostHold(ValueError):
    """Measured owner-occupied quiet-host acceptance unavailable; fail closed."""


def validate_observation(
    record: dict, *, baseline_hwnd: int, owner_pid: int, main_sha: str,
    executable_sha_before: str, executable_sha_after: str,
) -> dict:
    """Accept actual observer facts, never caller asserted ready flags."""
    if (type(record) is not dict or not isinstance(baseline_hwnd, int)
            or baseline_hwnd <= 0 or owner_pid <= 0
            or not isinstance(main_sha, str) or len(main_sha) != 40
            or any(c not in "0123456789abcdef" for c in main_sha)
            or executable_sha_before != executable_sha_after
            or len(executable_sha_before) != 64
            or any(c not in "0123456789abcdef" for c in executable_sha_before)):
        raise QuietHostHold("BSA488_SOURCE_OR_BINARY_HEAD_UNVERIFIED")
    # Boolean false must be an actual false, not a missing value or 0.
    if (type(record.get("observerPid")) is not int
            or type(record.get("nestedPid")) is not int
            or record["observerPid"] <= 0 or record["nestedPid"] <= 0
            or record["observerPid"] in (owner_pid, record["nestedPid"])
            or record["nestedPid"] == owner_pid
            or type(record.get("nestedReturnedPid")) is not int
            or record["nestedReturnedPid"] != record["nestedPid"]
            or type(record.get("observerConsole")) is not int
            or record["observerConsole"] != 0
            or type(record.get("nestedConsole")) is not int
            or record["nestedConsole"] != 0
            or record.get("nestedExit") != 0
            or record.get("foregroundBefore") != baseline_hwnd
            or record.get("foregroundAfter") != baseline_hwnd
            or record.get("focusChanged") is not False
            or record.get("consolePopupObserved") is not False
            or record.get("stderrEmpty") is not True
            or record.get("nestedOutputLines") != 1):
        raise QuietHostHold("BSA488_INDEPENDENT_WINDOWS_OBSERVATION_FAILED")
    return {
        "physicalOccupiedDesktopTestPassed": True,
        "consolePopupObserved": False,
        "focusChanged": False,
        "sameExecutableHeadVerified": True,
        "nestedChildProcessNoConsoleVerified": True,
        "independentWitnessVerified": True,
        "sourceMainSha": main_sha,
        "executableSha256": executable_sha_before,
        "observerPid": record["observerPid"],
        "nestedPid": record["nestedPid"],
        "verifiedAtUtc": datetime.now(timezone.utc).isoformat(),
        "attestationKind": "BSA488_SEPARATE_PROCESS_NATIVE_WINDOWS_QUIET_PROBE",
        "newModelRequests": 0, "newAcademicAdmissions": 0,
        "studentPublicationAuthorized": False,
    }


def _idle_ms() -> int:
    class LASTINPUTINFO(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.UINT), ("dwTime", wintypes.DWORD)]
    info = LASTINPUTINFO(ctypes.sizeof(LASTINPUTINFO), 0)
    if not ctypes.windll.user32.GetLastInputInfo(ctypes.byref(info)):
        raise QuietHostHold("BSA488_LAST_INPUT_UNAVAILABLE")
    # GetLastInputInfo returns the low DWORD of GetTickCount64.
    tick = int(ctypes.windll.kernel32.GetTickCount64()) & 0xFFFFFFFF
    return (tick - info.dwTime) & 0xFFFFFFFF


def probe(*, root: Path, max_idle_ms: int = MAX_IDLE_MS) -> dict:
    """Conduct ONE bounded no-popup test; never test using a GUI or shell.

    Called in owner-session pythonw by a preflight, never in the user-facing
    Desktop Commander sandbox. Absence of user activity is a legitimate hold.
    """
    if (os.name != "nt" or Path(sys.executable).name.casefold() != "pythonw.exe"
            or not isinstance(max_idle_ms, int) or not 1 <= max_idle_ms <= MAX_IDLE_MS):
        raise QuietHostHold("BSA488_NATIVE_PYTHONW_OWNER_SESSION_REQUIRED")
    git = governor.git_reconcile(root, fetch=False)
    main = git.get("mainSha")
    if (main != git.get("localSha") or git.get("branch") not in ("", "main")):
        raise QuietHostHold("BSA488_STALE_OR_NONMAIN_SOURCE")
    u = ctypes.windll.user32
    k = ctypes.windll.kernel32
    before = int(u.GetForegroundWindow())
    if (before == 0 or int(k.GetConsoleWindow()) != 0
            or _idle_ms() > max_idle_ms):
        raise QuietHostHold("BSA488_OWNER_OCCUPIED_DESKTOP_NOT_OBSERVED")
    # Do not let a remote sandbox running in the same Windows session pass
    # as the owner physically using a different security principal.
    try:
        import psutil
        active_pid = wintypes.DWORD()
        u.GetWindowThreadProcessId(before, ctypes.byref(active_pid))
        active_owner = psutil.Process(active_pid.value).username().rsplit(chr(92), 1)[-1]
        if not active_pid.value or active_owner.casefold() != os.getlogin().casefold():
            raise QuietHostHold("BSA488_FOREGROUND_OWNER_IDENTITY_MISMATCH")
    except QuietHostHold:
        raise
    except (OSError, ValueError, ImportError) as exc:
        raise QuietHostHold("BSA488_FOREGROUND_OWNER_NOT_VERIFIED") from exc
    paired = Path(sys.executable).with_name("python.exe")
    if not paired.is_file() or paired.is_symlink():
        raise QuietHostHold("BSA488_PAIRED_NATIVE_INTERPRETER_MISSING")
    digest = sha256(paired.read_bytes()).hexdigest()
    flags = no_console_subprocess_kwargs(platform="nt")
    proc = subprocess.Popen(
        [str(paired), "-B", "-c", _OBSERVER],
        cwd=str(root), shell=False, stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        text=True, encoding="utf-8", errors="replace", **flags,
    )
    try:
        out, err = proc.communicate(timeout=MAX_TEST_SECONDS)
    except subprocess.TimeoutExpired as exc:
        proc.kill()
        proc.communicate()
        raise QuietHostHold("BSA488_WITNESS_TIMEOUT_NO_REPLAY") from exc
    if (proc.returncode != 0 or err or len(out.encode("utf-8")) > MAX_OBSERVER_OUTPUT):
        raise QuietHostHold("BSA488_WITNESS_PROCESS_FAILED")
    try:
        record = json.loads(out)
    except (ValueError, TypeError) as exc:
        raise QuietHostHold("BSA488_WITNESS_RESPONSE_INVALID") from exc
    if record.get("observerPid") != proc.pid:
        raise QuietHostHold("BSA488_WITNESS_PID_MISMATCH")
    if int(u.GetForegroundWindow()) != before or _idle_ms() > MAX_IDLE_MS:
        raise QuietHostHold("BSA488_FOCUS_OR_OCCUPANCY_CHANGED")
    return validate_observation(
        record, baseline_hwnd=before, owner_pid=os.getpid(),
        main_sha=main, executable_sha_before=digest,
        executable_sha_after=sha256(paired.read_bytes()).hexdigest(),
    )
