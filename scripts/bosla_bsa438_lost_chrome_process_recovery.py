"""BSA438: opt-in recovery when the *original Chrome process* has exited.

Unlike BSA434 (lost HWND in a still-running original Chrome PID) and BSA436
(shared HWND in a still-running PID), this only handles a proven dead source
PID. It delegates ONE new-window request to the unique, interactive,
non-automated default-profile Chrome root, never to Selenium's separate
Moodle profile. All existing HWNDs and unsent drafts are left untouched.

A browser window, a verified code writer, and a scientific signature are
three different kinds of evidence; this module performs only the first.
"""
from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import time

from app_generator.runtime import v3_noncodex_browser_science_worker as protocol
from scripts import bosla_bsa400_continuation_supervisor as controller
from scripts import bosla_bsa434_dedicated_chrome_window_recovery as old

INTENT_PREFIX = "lost-original-chrome-process-"
INTENT = "BSA438_NEW_WINDOW_REQUEST_INTENT"
VERIFIED = "BSA438_NEW_PROCESS_WINDOW_VERIFIED"
MAX_HWND = 200


class LostProcessHold(RuntimeError):
    """Fail closed without changing any user window or replaying a Send."""


def _digest(item: dict) -> str:
    return sha256(json.dumps(item, sort_keys=True, separators=(",", ":"),
                             ensure_ascii=True).encode("utf8")).hexdigest()


def _write(path: Path, row: dict) -> None:
    raw = {k: v for k, v in row.items() if k != "integritySha256"}
    controller._write(path, {**raw, "integritySha256": _digest(raw)})


def _read(path: Path) -> dict:
    if (path.is_symlink() or not path.is_file()
            or not 0 < path.stat().st_size < 16000):
        raise LostProcessHold("BSA438_UNSAFE_ONE_SHOT_INTENT")
    try:
        row = json.loads(path.read_text(encoding="utf8"))
    except (OSError, UnicodeError, ValueError) as exc:
        raise LostProcessHold("BSA438_CORRUPT_ONE_SHOT_INTENT") from exc
    if not isinstance(row, dict):
        raise LostProcessHold("BSA438_INTENT_NOT_OBJECT")
    raw = {k: v for k, v in row.items() if k != "integritySha256"}
    if row.get("integritySha256") != _digest(raw):
        raise LostProcessHold("BSA438_ONE_SHOT_INTENT_TAMPERED")
    return row


def _process_missing(pid: int) -> bool:
    """A recycled PID, access-denied process or wrong process is NOT gone."""
    import psutil
    try:
        psutil.Process(pid).name()
    except psutil.NoSuchProcess:
        return True
    except psutil.AccessDenied as exc:
        raise LostProcessHold("BSA438_OLD_PROCESS_IDENTITY_UNVERIFIABLE") from exc
    return False


def _session(pid: int) -> int:
    if os.name != "nt":
        raise LostProcessHold("BSA438_INTERACTIVE_WINDOWS_REQUIRED")
    import ctypes
    sid = ctypes.c_ulong()
    if not ctypes.windll.kernel32.ProcessIdToSessionId(
            pid, ctypes.byref(sid)):
        raise LostProcessHold("BSA438_WINDOWS_SESSION_UNVERIFIED")
    return int(sid.value)


def _trusted_root(session_id: int) -> dict:
    """Exactly one real user default-profile Chrome root, no Selenium profile.

    Never choose by active window title, browser tab content, or arbitrary
    first process. Another automation/profile must remain a separate process.
    """
    import psutil
    if os.name != "nt" or _session(os.getpid()) != session_id:
        raise LostProcessHold("BSA438_BROKER_NOT_INTERACTIVE_OWNER")
    roots = []
    for p in psutil.process_iter(attrs=("pid", "name", "cmdline", "create_time")):
        try:
            if (p.info.get("name") or "").casefold() != "chrome.exe":
                continue
            if _session(p.pid) != session_id:
                continue
            argv = p.info.get("cmdline")
            if not isinstance(argv, (list, tuple)) or not argv:
                raise LostProcessHold("BSA438_CHROME_PROFILE_CANNOT_BE_PROVEN")
            args = [str(a).casefold() for a in argv[1:]]
            # No custom profile, chrome driver, automation, other debug-port
            # process, guest/Incognito or browser child/renderer processes.
            forbidden = ("--type=", "--user-data-dir", "--profile-directory",
                         "--remote-debugging", "--enable-automation",
                         "--test-type", "--headless", "--incognito", "--guest",
                         "--app=", "--app-id=")
            if any(any(a.startswith(token) for token in forbidden)
                   for a in args):
                continue
            exe = p.exe()
            if not exe or Path(exe).name.casefold() != "chrome.exe":
                raise LostProcessHold("BSA438_UNVERIFIED_CHROME_BINARY")
            normalized = os.path.normcase(os.path.normpath(exe))
            system_chrome = os.path.normcase(os.path.normpath(
                os.path.join(os.environ.get("PROGRAMFILES", "C:\\Program Files"),
                             "Google", "Chrome", "Application")))
            if not normalized.startswith(system_chrome + os.sep):
                raise LostProcessHold("BSA438_NONSTANDARD_BROWSER_BINARY")
            roots.append({"pid": p.pid, "exe": exe,
                          "birth": p.info.get("create_time")})
        except (psutil.AccessDenied, psutil.NoSuchProcess) as exc:
            raise LostProcessHold("BSA438_BROWSER_PROCESS_INVENTORY_UNVERIFIED") from exc
    if len(roots) != 1 or type(roots[0].get("birth")) not in (float, int):
        raise LostProcessHold("BSA438_DEFAULT_PROFILE_ROOT_NOT_UNIQUE")
    return roots[0]


def _windows_in_session(session_id: int) -> set[tuple[int, int]]:
    """Read-only global Chrome HWND inventory, including other profiles."""
    if os.name != "nt":
        raise LostProcessHold("BSA438_WINDOWS_HWND_REQUIRED")
    import ctypes
    from ctypes import wintypes
    import psutil
    chrome_pids = set()
    for p in psutil.process_iter(attrs=("pid", "name")):
        try:
            if (p.info.get("name") or "").casefold() == "chrome.exe":
                if _session(p.pid) == session_id:
                    chrome_pids.add(p.pid)
        except (psutil.AccessDenied, psutil.NoSuchProcess) as exc:
            raise LostProcessHold("BSA438_GLOBAL_CHROME_INVENTORY_UNVERIFIED") from exc
    seen: set[tuple[int, int]] = set()
    u = ctypes.windll.user32
    callback = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    @callback
    def collect(hwnd, _):
        pid = wintypes.DWORD()
        u.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if pid.value in chrome_pids and u.IsWindowVisible(hwnd):
            length = u.GetWindowTextLengthW(hwnd)
            title = ctypes.create_unicode_buffer(length + 2)
            u.GetWindowTextW(hwnd, title, len(title))
            if "Chrome" in title.value:
                seen.add((int(pid.value), int(hwnd)))
        return True

    if not u.EnumWindows(collect, 0) or len(seen) > MAX_HWND:
        raise LostProcessHold("BSA438_CHROME_WINDOW_INVENTORY_INCOMPLETE")
    return seen


def _zero_workers() -> bool:
    from scripts import bosla_bsa431_existing_task_author_broker as broker
    return not broker._windows_processes()


def restore_lost_process_window(
    *, state: Path, chrome_pid: int, old_hwnd: int, session_id: int,
    owner_authorized: bool = False, inventory=None, verify=None,
    launch=None, roots=None, old_absent=None, zero_workers=None,
    monotonic=time.monotonic, sleep=time.sleep, timeout: float = 45.0,
) -> tuple[int, int, int]:
    """Propose a unique safe new default-profile BOSLA project Chrome window.

    Each original dead-PID/HWND identity permits ONE persisted launch intent.
    Unknown launch results may be *observed* later, never sent again.
    """
    if owner_authorized is not True:
        raise LostProcessHold("BSA438_LOST_PID_SCOPE_NOT_APPROVED")
    if (type(chrome_pid) is not int or type(old_hwnd) is not int
            or type(session_id) is not int
            or min(chrome_pid, old_hwnd, session_id) <= 0):
        raise LostProcessHold("BSA438_OLD_BROWSER_IDENTITY_INVALID")
    from scripts import bosla_bsa431_existing_task_author_broker as broker
    zero = zero_workers or _zero_workers
    absent = old_absent or _process_missing
    selected_root = roots or _trusted_root
    discover = inventory or _windows_in_session
    validate = verify or old._verify_new_dedicated_window
    if not zero():
        raise LostProcessHold("BSA438_CREATIVE_WORKER_ALREADY_PRESENT")
    if broker._binding(state) != (chrome_pid, old_hwnd, session_id):
        raise LostProcessHold("BSA438_SOURCE_BROWSER_BINDING_CHANGED")
    if not absent(chrome_pid):
        raise LostProcessHold("BSA438_ORIGINAL_CHROME_PID_NOT_PROVEN_GONE")
    root = selected_root(session_id)
    if (type(root) is not dict or type(root.get("pid")) is not int
            or type(root.get("birth")) not in (float, int)
            or type(root.get("exe")) is not str
            or not root["exe"] or root["pid"] == chrome_pid):
        raise LostProcessHold("BSA438_UNTRUSTED_DEFAULT_PROFILE_ROOT")
    baseline = discover(session_id)
    if (not isinstance(baseline, set) or len(baseline) > MAX_HWND
            or any(not isinstance(w, tuple) or len(w) != 2
                   or any(type(n) is not int or n <= 0 for n in w)
                   for w in baseline)
            or (chrome_pid, old_hwnd) in baseline):
        raise LostProcessHold("BSA438_UNSAFE_BASELINE_BROWSER_INVENTORY")
    state.mkdir(parents=True, exist_ok=True)
    journal = state / (INTENT_PREFIX + str(chrome_pid) + "-" +
                       str(old_hwnd) + ".json")
    if journal.exists() or journal.is_symlink():
        intent = _read(journal)
        if (intent.get("schemaVersion") != 1
                or intent.get("oldPid") != chrome_pid
                or intent.get("oldHwnd") != old_hwnd
                or intent.get("sessionId") != session_id
                or intent.get("sourceRoot") != root
                or intent.get("targetUrl") != old.NEW_WINDOW_URL
                or not isinstance(intent.get("priorWindows"), list)
                or len(intent["priorWindows"]) > MAX_HWND
                or not all(isinstance(w, list) and len(w) == 2
                           and all(type(n) is int and n > 0 for n in w)
                           for w in intent["priorWindows"])):
            raise LostProcessHold("BSA438_OLD_PROCESS_INTENT_IDENTITY_CHANGED")
        if intent.get("status") != INTENT:
            raise LostProcessHold("BSA438_OLD_PROCESS_WINDOW_ALREADY_REBOUND")
        preserved = {tuple(w) for w in intent["priorWindows"]}
        if not preserved.issubset(baseline):
            raise LostProcessHold("BSA438_USER_WINDOWS_CHANGED_SINCE_INTENT")
    else:
        preserved = set(baseline)
        intent = {
            "schemaVersion": 1, "status": INTENT,
            "oldPid": chrome_pid, "oldHwnd": old_hwnd,
            "sessionId": session_id, "sourceRoot": root,
            "targetUrl": old.NEW_WINDOW_URL,
            "priorWindows": [list(w) for w in sorted(preserved)],
            "createdAtUtc": datetime.now(timezone.utc).isoformat(),
            "requestCount": 1, "newScheduledTasks": 0,
            "newBrowserProfiles": 0, "modelSends": 0,
            "academicAdmissions": 0,
        }
        _write(journal, intent)  # ALWAYS BEFORE any possibly successful launch
        try:
            if launch is not None:
                launch(root["exe"], old.NEW_WINDOW_URL)
            else:
                with (state / "chrome-lost-process-delegation.log").open("ab") as out:
                    subprocess.Popen(
                        [root["exe"], "--new-window", old.NEW_WINDOW_URL],
                        stdin=subprocess.DEVNULL, stdout=out, stderr=out,
                        shell=False, close_fds=True,
                        creationflags=getattr(
                            subprocess, "CREATE_NEW_PROCESS_GROUP", 0))
        except OSError as exc:
            raise LostProcessHold("BSA438_LAUNCH_OUTCOME_UNKNOWN_NO_RETRY") from exc
    deadline = monotonic() + timeout
    while monotonic() < deadline:
        observed = discover(session_id)
        if not isinstance(observed, set) or not preserved.issubset(observed):
            raise LostProcessHold("BSA438_EXISTING_USER_WINDOW_DISAPPEARED")
        new = observed - preserved
        if len(new) > 1:
            raise LostProcessHold("BSA438_MULTIPLE_NEW_WINDOWS_NO_SELECTION")
        if len(new) == 1:
            new_pid, new_hwnd = next(iter(new))
            if new_pid != root["pid"]:
                raise LostProcessHold("BSA438_UNEXPECTED_BROWSER_PROFILE_NEW_WINDOW")
            try:
                validate(new_pid, new_hwnd)
            except (protocol.AuthorHold, old.ChromeRecoveryHold):
                sleep(1)
                continue
            # Recheck identity and all windows after UIA observation. The
            # source root must be the same actual process, not a reused PID.
            if (selected_root(session_id) != root or not absent(chrome_pid)
                    or not zero()
                    or broker._binding(state) !=
                    (chrome_pid, old_hwnd, session_id)):
                raise LostProcessHold("BSA438_IDENTITY_OR_WORKER_CHANGED")
            second = discover(session_id)
            if (not isinstance(second, set)
                    or not preserved.issubset(second)
                    or second - preserved != {(new_pid, new_hwnd)}):
                raise LostProcessHold("BSA438_WINDOW_INVENTORY_RACED")
            try:
                validate(new_pid, new_hwnd)
            except (protocol.AuthorHold, old.ChromeRecoveryHold) as exc:
                raise LostProcessHold("BSA438_NEW_WINDOW_AUTH_OR_DRAFT_CHANGED") from exc
            final = discover(session_id)
            if (not isinstance(final, set) or not preserved.issubset(final)
                    or final - preserved != {(new_pid, new_hwnd)}
                    or selected_root(session_id) != root or not zero()
                    or broker._binding(state) !=
                    (chrome_pid, old_hwnd, session_id)):
                raise LostProcessHold("BSA438_FINAL_BROWSER_INVENTORY_RACED")
            old._write_browser_binding(
                state, new_pid, new_hwnd, session_id)
            intent.update(
                status=VERIFIED, newPid=new_pid, newHwnd=new_hwnd,
                verifiedAtUtc=datetime.now(timezone.utc).isoformat())
            _write(journal, intent)
            return new_pid, new_hwnd, session_id
        sleep(1)
    raise LostProcessHold("BSA438_NEW_WINDOW_REQUEST_PENDING_NO_RETRY")
