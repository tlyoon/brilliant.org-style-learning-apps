"""BSA434: recover only a missing BOSLA-dedicated Chrome window.

The owner already has a signed-in interactive Chrome browser process. When
its previous one-tab automation HWND disappears, do NOT commandeer an existing
shared/multi-tab user window. Request at most one new Chrome window in the
existing user profile (no user-data-dir, new credentials or debug port);
verify the new window is a single authenticated BOSLA project tab before
atomically replacing the local browser binding. All intent is journaled.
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
from app_generator.runtime.v3_noncodex_existing_chrome_uia import (
    ExistingChromeUIABrowser, PROJECT_URL,
)
from scripts import bosla_bsa400_continuation_supervisor as previous


class ChromeRecoveryHold(RuntimeError):
    """Explicit browser recovery gate; never permission for another window."""


INTENT_PREFIX = "dedicated-chrome-window-recovery-"
BINDING_NAME = "authenticated_chrome_binding.json"
EXPECTED_ORIGIN = "BSA431_AUTHENTICATED_EXISTING_ONE_TAB_UIA"
NEW_WINDOW_URL = PROJECT_URL + "/project"
WINDOW_TIMEOUT = 45.0


def _windows_chrome_session(pid: int, session_id: int) -> str:
    if os.name != "nt":
        raise ChromeRecoveryHold("BSA434_INTERACTIVE_WINDOWS_ONLY")
    import ctypes
    import psutil
    try:
        p = psutil.Process(pid)
        if p.name().casefold() != "chrome.exe":
            raise ChromeRecoveryHold("BSA434_BOUND_BROWSER_PROCESS_NOT_CHROME")
        exe = p.exe()
        if not exe or Path(exe).name.casefold() != "chrome.exe":
            raise ChromeRecoveryHold("BSA434_CHROME_BINARY_UNTRUSTED")
        current = ctypes.c_ulong()
        owner = ctypes.c_ulong()
        if not ctypes.windll.kernel32.ProcessIdToSessionId(
                pid, ctypes.byref(current)):
            raise ChromeRecoveryHold("BSA434_CHROME_SESSION_UNVERIFIED")
        if not ctypes.windll.kernel32.ProcessIdToSessionId(
                os.getpid(), ctypes.byref(owner)):
            raise ChromeRecoveryHold("BSA434_TASK_SESSION_UNVERIFIED")
        if (current.value != session_id or owner.value != session_id
                or session_id <= 0):
            raise ChromeRecoveryHold("BSA434_UNRELATED_INTERACTIVE_SESSION")
        return exe
    except (psutil.AccessDenied, psutil.NoSuchProcess) as exc:
        raise ChromeRecoveryHold("BSA434_ORIGINAL_CHROME_PROCESS_GONE") from exc


def _visible_chrome_windows(pid: int) -> set[int]:
    """Enumerate OS HWNDs, never Chrome tabs. Read-only and owner-PID-bound."""
    if os.name != "nt":
        raise ChromeRecoveryHold("BSA434_WINDOWS_HWND_REQUIRED")
    import ctypes
    from ctypes import wintypes
    u = ctypes.windll.user32
    handles: set[int] = set()
    cb_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    @cb_type
    def collect(hwnd, _):
        observed = wintypes.DWORD()
        u.GetWindowThreadProcessId(hwnd, ctypes.byref(observed))
        if observed.value == pid and u.IsWindowVisible(hwnd):
            n = u.GetWindowTextLengthW(hwnd)
            title = ctypes.create_unicode_buffer(n + 2)
            u.GetWindowTextW(hwnd, title, len(title))
            if "Chrome" in title.value:
                handles.add(int(hwnd))
        return True
    if not u.EnumWindows(collect, 0):
        raise ChromeRecoveryHold("BSA434_HWND_INVENTORY_INCOMPLETE")
    return handles


def _verify_new_dedicated_window(pid: int, hwnd: int) -> None:
    browser = ExistingChromeUIABrowser(hwnd=hwnd, expected_pid=pid)
    browser.attach()  # refuses shared multi-tab window, even if BOSLA is active
    if browser._url() != NEW_WINDOW_URL:
        raise ChromeRecoveryHold("BSA434_NEW_WINDOW_NOT_BOSLA_PROJECT_DRAFT")
    if not browser._auth().authenticated:
        raise ChromeRecoveryHold("BSA434_NEW_WINDOW_NOT_SIGNED_IN")
    if browser._composer().window_text().strip():
        raise ChromeRecoveryHold("BSA434_UNSENT_BROWSER_DRAFT_NOT_EMPTY")
    buttons=[b.window_text().strip().casefold()
             for b in browser._items("Button")]
    if any(x in ("stop generating", "stop response", "stop") for x in buttons):
        raise ChromeRecoveryHold("BSA434_ACTIVE_RESPONSE_NOT_SAFE")


def _hash_record(body: dict) -> str:
    return sha256(json.dumps(
        body, sort_keys=True, separators=(",", ":"), ensure_ascii=True
    ).encode("utf8")).hexdigest()


def _write_browser_binding(state: Path, pid: int, hwnd: int, session_id: int):
    record = {
        "schemaVersion": 1,
        "origin": EXPECTED_ORIGIN,
        "chromePid": pid,
        "chromeHwnd": hwnd,
        "sessionId": session_id,
    }
    record["integritySha256"] = _hash_record(record)
    previous._write(state / BINDING_NAME, record)


def restore_missing_dedicated_window(
    *, state: Path, chrome_pid: int, old_hwnd: int, session_id: int,
    monotonic=time.monotonic, sleep=time.sleep, timeout: float=WINDOW_TIMEOUT,
    inventory=None, verify=None, launch=None, chrome_session=None,
) -> tuple[int, int, int]:
    """Only called after the prior binding is proved to be a missing HWND.

    No speculative repeated launching. If a native window request is
    ambiguous, retain the once-only intent and retry verification on the
    next scheduled invocation, never the request.
    """
    state.mkdir(parents=True, exist_ok=True)
    if (type(chrome_pid) is not int or type(old_hwnd) is not int
            or type(session_id) is not int
            or min(chrome_pid, old_hwnd, session_id) <= 0):
        raise ChromeRecoveryHold("BSA434_BAD_ORIGINAL_BROWSER_IDENTITY")
    discover = inventory or _visible_chrome_windows
    validate = verify or _verify_new_dedicated_window
    chrome_path = (chrome_session or _windows_chrome_session)(
        chrome_pid, session_id)
    all_before = discover(chrome_pid)
    if old_hwnd in all_before:
        # Something else is wrong: caller must not hijack/recreate this tab.
        raise ChromeRecoveryHold("BSA434_ORIGINAL_HWND_STILL_PRESENT")
    # Each distinct disappeared HWND gets its own one-request journal.
    # Future genuine window closures remain recoverable without replaying
    # an earlier ambiguous Chrome-window creation attempt.
    intent_path = state / (INTENT_PREFIX + str(old_hwnd) + ".json")
    if intent_path.exists() or intent_path.is_symlink():
        if intent_path.is_symlink():
            raise ChromeRecoveryHold("BSA434_SYMLINKED_WINDOW_INTENT")
        try:
            item = json.loads(intent_path.read_text(encoding="utf8"))
        except (OSError, UnicodeError, ValueError) as exc:
            raise ChromeRecoveryHold("BSA434_WINDOW_INTENT_UNREADABLE") from exc
        if (not isinstance(item, dict)
                or item.get("schemaVersion") != 1
                or item.get("chromePid") != chrome_pid
                or item.get("oldHwnd") != old_hwnd
                or item.get("sessionId") != session_id
                or item.get("targetUrl") != NEW_WINDOW_URL
                or not isinstance(item.get("priorHwnds"), list)
                or len(item["priorHwnds"]) > 200
                or any(type(v) is not int or v <= 0 for v in item["priorHwnds"])):
            raise ChromeRecoveryHold("BSA434_WINDOW_INTENT_IDENTITY_CHANGED")
        if item.get("status") == "BSA434_WINDOW_VERIFIED_AND_REBOUND":
            hwnd = item.get("newHwnd")
            if type(hwnd) is not int or hwnd not in all_before:
                raise ChromeRecoveryHold("BSA434_ALREADY_REBOUND_WINDOW_MISSING")
            validate(chrome_pid, hwnd)
            _write_browser_binding(state, chrome_pid, hwnd, session_id)
            return chrome_pid, hwnd, session_id
        if item.get("status") != "BSA434_WINDOW_REQUEST_INTENT":
            raise ChromeRecoveryHold("BSA434_UNKNOWN_WINDOW_INTENT_STATUS")
        prior = set(item["priorHwnds"])
    else:
        prior = all_before
        item = {
            "schemaVersion": 1,
            "status": "BSA434_WINDOW_REQUEST_INTENT",
            "chromePid": chrome_pid,
            "oldHwnd": old_hwnd,
            "sessionId": session_id,
            "targetUrl": NEW_WINDOW_URL,
            "priorHwnds": sorted(prior),
            "createdAtUtc": datetime.now(timezone.utc).isoformat(),
            "newScheduledTasks": 0, "newProfiles": 0,
            "modelSends": 0, "newAcademicAdmissions": 0,
        }
        previous._write(intent_path, item)
        try:
            if launch:
                launch(chrome_path, NEW_WINDOW_URL)
            else:
                # Chrome's running instance handles --new-window. No
                # --user-data-dir, --profile-directory, remote debugging,
                # credentials, persistent standalone browser profile/process.
                with (state / "chrome-window-delegation.log").open("ab") as log:
                    subprocess.Popen(
                        [chrome_path, "--new-window", NEW_WINDOW_URL],
                        stdin=subprocess.DEVNULL, stdout=log, stderr=log,
                        close_fds=True, shell=False,
                        creationflags=getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0),
                    )
        except OSError as exc:
            # Request may have been accepted: never retry it automatically.
            raise ChromeRecoveryHold("BSA434_WINDOW_REQUEST_OUTCOME_UNKNOWN") from exc
    deadline = monotonic() + timeout
    while monotonic() < deadline:
        candidates = discover(chrome_pid) - prior
        if len(candidates)>1:
            raise ChromeRecoveryHold("BSA434_MULTIPLE_NEW_WINDOWS_NO_AUTO_SELECTION")
        if len(candidates)==1:
            hwnd = next(iter(candidates))
            try:
                validate(chrome_pid, hwnd)
            except (protocol.AuthorHold, ChromeRecoveryHold):
                sleep(1)
                continue  # wait for the new single tab and authentication
            _write_browser_binding(state, chrome_pid, hwnd, session_id)
            item.update(status="BSA434_WINDOW_VERIFIED_AND_REBOUND",
                        newHwnd=hwnd, verifiedAtUtc=datetime.now(timezone.utc).isoformat())
            previous._write(intent_path, item)
            return chrome_pid, hwnd, session_id
        sleep(1)
    raise ChromeRecoveryHold("BSA434_ONE_WINDOW_REQUEST_PENDING_NO_RETRY")
