"""BSA436: opt-in, one-shot shared Chrome HWND replacement, never tab takeover.

Only after the existing BSA431 scheduler has verified current protected main,
fresh authenticated source lease, signed Serway and zero existing BSA415 workers.
A present but shared user window is NEVER navigated, edited or closed.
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
from app_generator.runtime.v3_noncodex_existing_chrome_uia import ExistingChromeUIABrowser
from scripts import bosla_bsa434_dedicated_chrome_window_recovery as previous_recovery
from scripts import bosla_bsa400_continuation_supervisor as previous

INTENT_PREFIX = "shared-chrome-window-recovery-"
SHARED_CODE = "BSA416_REFUSE_SHARED_MULTI_TAB_BROWSER_WINDOW"


class SharedWindowHold(RuntimeError):
    """An explicit hold, never an excuse to commandeer user-owned tabs."""


def _hash(body: dict) -> str:
    return sha256(json.dumps(body, sort_keys=True,
                             separators=(",", ":"), ensure_ascii=True
                             ).encode("utf8")).hexdigest()


def _read_intent(path: Path) -> dict:
    if (path.is_symlink() or not path.is_file()
            or not 0 < path.stat().st_size <= 8000):
        raise SharedWindowHold("BSA436_UNSAFE_SHARED_WINDOW_INTENT")
    try:
        record=json.loads(path.read_text(encoding="utf8"))
    except (OSError, UnicodeError, ValueError) as exc:
        raise SharedWindowHold("BSA436_UNREADABLE_SHARED_WINDOW_INTENT") from exc
    if not isinstance(record,dict):
        raise SharedWindowHold("BSA436_SHARED_WINDOW_INTENT_NOT_OBJECT")
    body={k:v for k,v in record.items() if k!="integritySha256"}
    if record.get("integritySha256")!=_hash(body):
        raise SharedWindowHold("BSA436_SHARED_WINDOW_INTENT_TAMPERED")
    return record


def _write_intent(path: Path, item: dict) -> None:
    body={k:v for k,v in item.items() if k!="integritySha256"}
    previous._write(path, {**body,"integritySha256":_hash(body)})


def _prove_shared_only(pid: int, hwnd: int) -> bool:
    """Read-only attach; accept ONLY the exact multi-tab refusal."""
    browser=ExistingChromeUIABrowser(hwnd=hwnd,expected_pid=pid)
    try:
        browser.attach()
    except protocol.AuthorHold as exc:
        if str(exc)==SHARED_CODE:
            return True
        raise SharedWindowHold("BSA436_OLD_HWND_NOT_PROVED_SHARED") from exc
    raise SharedWindowHold("BSA436_OLD_HWND_STILL_SINGLE_TAB")


def _zero_workers() -> bool:
    # Lazy import breaks the BSA431<->BSA436 module cycle.
    from scripts import bosla_bsa431_existing_task_author_broker as broker
    return not broker._windows_processes()


def restore_shared_dedicated_window(
    *, state: Path, chrome_pid: int, old_hwnd: int, session_id: int,
    owner_authorized: bool = False, inventory=None, verify=None, launch=None,
    chrome_session=None, prove_shared=None, zero_workers=None,
    monotonic=time.monotonic, sleep=time.sleep, timeout: float=45.0,
) -> tuple[int,int,int]:
    """Use a new Chrome window only; no access to or changes in old tabs.

    One request for each old HWND, with durable intent before subprocess.
    Unknown result is retried for *observation only*, never another launch.
    """
    if owner_authorized is not True:
        raise SharedWindowHold("BSA436_SHARED_WINDOW_SCOPE_NOT_APPROVED")
    if (type(chrome_pid) is not int or type(old_hwnd) is not int
            or type(session_id) is not int
            or min(chrome_pid,old_hwnd,session_id)<=0):
        raise SharedWindowHold("BSA436_OLD_BROWSER_IDENTITY_INVALID")
    if not (zero_workers or _zero_workers)():
        raise SharedWindowHold("BSA436_OLD_WORKER_MUST_EXIT_FIRST")
    state.mkdir(parents=True,exist_ok=True)
    # Re-check exact sealed BSA431 binding against the process requested.
    from scripts import bosla_bsa431_existing_task_author_broker as broker
    if broker._binding(state)!=(chrome_pid,old_hwnd,session_id):
        raise SharedWindowHold("BSA436_BOUND_BROWSER_IDENTITY_CHANGED")
    discover=inventory or previous_recovery._visible_chrome_windows
    validate=verify or previous_recovery._verify_new_dedicated_window
    assert_shared=prove_shared or _prove_shared_only
    path=(chrome_session or previous_recovery._windows_chrome_session)(
        chrome_pid,session_id)
    prior=discover(chrome_pid)
    if (not isinstance(prior,set) or len(prior)>200
            or old_hwnd not in prior):
        raise SharedWindowHold("BSA436_OLD_HWND_NOT_PRESENT")
    if assert_shared(chrome_pid,old_hwnd) is not True:
        raise SharedWindowHold("BSA436_OLD_MULTI_TAB_NOT_PROVED")
    journal=state/(INTENT_PREFIX+str(chrome_pid)+"-"+str(old_hwnd)+".json")
    if journal.exists() or journal.is_symlink():
        item=_read_intent(journal)
        if (item.get("schemaVersion")!=1
                or item.get("chromePid")!=chrome_pid
                or item.get("oldHwnd")!=old_hwnd
                or item.get("sessionId")!=session_id
                or item.get("targetUrl")!=previous_recovery.NEW_WINDOW_URL
                or not isinstance(item.get("priorHwnds"),list)
                or len(item["priorHwnds"])>200
                or not all(type(v) is int and v>0
                           for v in item["priorHwnds"])
                or not set(item["priorHwnds"]).issubset(prior)
                or old_hwnd not in item["priorHwnds"]):
            raise SharedWindowHold("BSA436_SHARED_WINDOW_INTENT_IDENTITY_CHANGED")
        if item.get("status")=="BSA436_WINDOW_VERIFIED_AND_REBOUND":
            # The binding is now expected to point at the new window, so
            # this old binding branch should never be revisited normally.
            raise SharedWindowHold("BSA436_PREVIOUS_RECOVERY_ALREADY_VERIFIED")
        if item.get("status")!="BSA436_WINDOW_REQUEST_INTENT":
            raise SharedWindowHold("BSA436_UNKNOWN_WINDOW_INTENT")
        baseline=set(item["priorHwnds"])
    else:
        baseline=set(prior)
        item={
            "schemaVersion":1,"status":"BSA436_WINDOW_REQUEST_INTENT",
            "chromePid":chrome_pid,"oldHwnd":old_hwnd,"sessionId":session_id,
            "targetUrl":previous_recovery.NEW_WINDOW_URL,
            "priorHwnds":sorted(baseline),
            "createdAtUtc":datetime.now(timezone.utc).isoformat(),
            "newScheduledTasks":0,"newProfiles":0,"modelSends":0,
            "newAcademicAdmissions":0,
        }
        _write_intent(journal,item)
        try:
            if launch is not None:
                launch(path,previous_recovery.NEW_WINDOW_URL)
            else:
                with (state/"chrome-shared-window-delegation.log").open("ab") as log:
                    subprocess.Popen(
                        [path,"--new-window",previous_recovery.NEW_WINDOW_URL],
                        stdin=subprocess.DEVNULL,stdout=log,stderr=log,
                        close_fds=True,shell=False,
                        creationflags=getattr(
                            subprocess,"CREATE_NEW_PROCESS_GROUP",0))
        except OSError as exc:
            raise SharedWindowHold("BSA436_WINDOW_LAUNCH_OUTCOME_UNKNOWN") from exc
    deadline=monotonic()+timeout
    while monotonic()<deadline:
        current=discover(chrome_pid)
        if not baseline.issubset(current):
            raise SharedWindowHold("BSA436_EXISTING_USER_WINDOW_DISAPPEARED")
        new=current-baseline
        if len(new)>1:
            raise SharedWindowHold("BSA436_MULTIPLE_NEW_WINDOWS_NO_AUTO_CHOICE")
        if len(new)==1:
            hwnd=next(iter(new))
            try:
                validate(chrome_pid,hwnd)
            except (protocol.AuthorHold,previous_recovery.ChromeRecoveryHold):
                sleep(1)
                continue
            # Chrome windows are user-owned and can change *during* UIA
            # validation. Do not use the earlier snapshot to claim that
            # our candidate is still the only new window or that old user
            # windows still exist. Never choose among competing windows.
            after_validation=discover(chrome_pid)
            if (not isinstance(after_validation,set)
                    or not baseline.issubset(after_validation)
                    or after_validation-baseline != {hwnd}):
                raise SharedWindowHold(
                    "BSA436_WINDOW_INVENTORY_CHANGED_DURING_VALIDATION")
            if (not (zero_workers or _zero_workers)()
                    or assert_shared(chrome_pid,old_hwnd) is not True
                    or broker._binding(state)!=(chrome_pid,old_hwnd,session_id)):
                raise SharedWindowHold("BSA436_PRE_REBIND_IDENTITY_OR_WORKER_CHANGED")
            # Revalidate authenticated one-tab empty-draft state after the
            # source/worker/binding checks, not only before those checks.
            # This second read-only UIA check cannot protect against every
            # external concurrent click but closes the known stale-snapshot
            # gap without navigating or modifying any user Chrome window.
            try:
                validate(chrome_pid,hwnd)
            except (protocol.AuthorHold,previous_recovery.ChromeRecoveryHold) as exc:
                raise SharedWindowHold(
                    "BSA436_NEW_WINDOW_CHANGED_BEFORE_REBIND") from exc
            final_windows=discover(chrome_pid)
            if (not isinstance(final_windows,set)
                    or not baseline.issubset(final_windows)
                    or final_windows-baseline != {hwnd}):
                raise SharedWindowHold(
                    "BSA436_WINDOW_INVENTORY_CHANGED_BEFORE_REBIND")
            previous_recovery._write_browser_binding(
                state,chrome_pid,hwnd,session_id)
            item.update(status="BSA436_WINDOW_VERIFIED_AND_REBOUND",
                        newHwnd=hwnd,
                        verifiedAtUtc=datetime.now(timezone.utc).isoformat())
            _write_intent(journal,item)
            return chrome_pid,hwnd,session_id
        sleep(1)
    raise SharedWindowHold("BSA436_ONE_WINDOW_REQUEST_PENDING_NO_RETRY")
