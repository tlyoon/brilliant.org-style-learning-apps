"""BSA431: existing-task non-Codex creative author dispatcher.

This is a narrowly reviewed *sidecar* of the already-existing interactive
BoslaBSA400-NoCodex-Dell115 Windows Scheduler task, not a new scheduled task.
BSA400's deterministic science/recovery sweep stays read-only. This sidecar
may start only BSA415's exact authenticated Chrome browser proposal worker.
Proposed model code is untrusted and quarantined. No code auto-merge,
independent scientific HMAC sign, Codex, paid API or learner publication.
"""
from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from app_generator.runtime import v3_noncodex_browser_science_worker as protocol
from app_generator.runtime.v3_noncodex_existing_chrome_uia import ExistingChromeUIABrowser
from scripts import bosla_bsa400_continuation_supervisor as previous
from scripts import bosla_bsa434_dedicated_chrome_window_recovery as recovery
from scripts import bosla_bsa436_shared_window_recovery as shared_recovery
from scripts import bosla_bsa438_lost_chrome_process_recovery as lost_recovery
from scripts import bosla_portable_development_governor as governor

ROOT = Path(__file__).resolve().parents[1]
POLICY = Path("docs/bosla_bsa431_existing_task_authorization.json")
STATE = Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData/Local"))) / "Microvid" / "BoslaBSA431"
BINDING = "authenticated_chrome_binding.json"
RUNNER_MODULE = "scripts.bosla_bsa415_browser_noncodex_author"
EXPECTED_TASK = "BoslaBSA400-NoCodex-Dell115"
EXPECTED_SCOPE = "existing-interactive-windows-task-browser-proposal-only"
MAX_LEASE_HOURS = 24
MAX_LANE_BUDGET = 3


class DispatchHold(RuntimeError):
    """An explicit mandatory stop, never evidence that a worker was launched."""


def _read(path: Path, *, maximum: int = 16_000) -> dict:
    if (path.is_symlink() or not path.is_file() or path.stat().st_size <= 0
            or path.stat().st_size > maximum):
        raise DispatchHold("BSA431_INVALID_OR_UNSAFE_AUTHORIZATION_OR_STATE")
    try:
        data = json.loads(path.read_text(encoding="utf8"))
    except (OSError, ValueError, UnicodeError) as exc:
        raise DispatchHold("BSA431_UNREADABLE_AUTHORIZATION_OR_STATE") from exc
    if not isinstance(data, dict):
        raise DispatchHold("BSA431_NON_OBJECT_AUTHORIZATION_OR_STATE")
    return data


def _authorization(root: Path) -> dict:
    data = _read(root / POLICY)
    expected = {
        "schemaVersion": 1,
        "taskName": EXPECTED_TASK,
        "scope": EXPECTED_SCOPE,
        "existingWindowsTaskOnly": True,
        "nonCodexChromeProposalWorkerAllowed": True,
        "existingUserChromeNewWindowRecoveryAllowed": True,
        "automatedConversationArchiveAfterVerifiedEvidenceAllowed": True,
        "automatedConversationDeletionAuthorized": False,
        "newScheduledTasksAuthorized": False,
        "codexAllowed": False,
        "paidModelApiCallsAllowed": False,
        "unreviewedModelCodeMayBeExecuted": False,
        "automaticGitHubMergeAuthorized": False,
        "scientificHmacAdmissionAuthorized": False,
        "publicCoursePublicationAuthorized": False,
        "freshAuthenticatedMasterLeaseRequired": True,
        "requireRealSignedSerwayEvidence": True,
    }
    if any(data.get(k) != v for k, v in expected.items()):
        raise DispatchHold("BSA431_EXISTING_TASK_OWNER_SCOPE_NOT_AUTHORIZED")
    # New, distinct permission: NEVER infer shared/foreign tab recovery
    # from the existing missing-HWND-only BSA434 owner authorization.
    if type(data.get("existingUserChromeSharedWindowRecoveryAllowed")) is not bool:
        raise DispatchHold("BSA436_SHARED_WINDOW_SCOPE_NOT_EXPLICIT")
    # Lost original Chrome PID is distinct from missing HWND or shared tabs.
    # A date-scoped explicit owner opt-in is necessary even when prior
    # BSA434/BSA436 window recovery is approved.
    lost_scope = data.get("existingUserChromeLostProcessRecoveryAllowed", False)
    if type(lost_scope) is not bool:
        raise DispatchHold("BSA438_LOST_PROCESS_SCOPE_NOT_BOOLEAN")
    if (lost_scope is True and
            data.get("ownerLostProcessRecoveryDirectiveDate") != "2026-12-10"):
        raise DispatchHold("BSA438_LOST_PROCESS_OWNER_DIRECTIVE_MISSING")
    return data


def _checked_lease(root: Path, lease: Path, now: datetime) -> dict:
    # BSA400's old-lease allowance is READ ONLY. It must never transfer to
    # this creative writer, which requires a genuinely recent authenticated
    # Drive receipt with unchanged master SHA, revision and original bytes.
    receipt = previous._live_lease(root, lease, now)
    try:
        expiry = datetime.fromisoformat(receipt["validUntilUtc"])
        issued = datetime.fromisoformat(receipt["authenticatedAtUtc"])
    except (KeyError, TypeError, ValueError) as exc:
        raise DispatchHold("BSA431_FRESH_REMOTE_DRIVE_ATTESTATION_REQUIRED") from exc
    if (expiry.tzinfo is None or issued.tzinfo is None
            or now >= expiry or issued > now
            or (now - issued).total_seconds() > MAX_LEASE_HOURS * 3600
            or receipt.get("contractVerificationMode") !=
                    "WITHIN_RECENT_LIVE_ATTESTATION_WINDOW"):
        raise DispatchHold("BSA431_EXPIRED_CREATIVE_AUTHOR_DRIVE_LEASE")
    if (receipt.get("masterSha256") != governor._load_json(
            root, governor.SOURCE_PIN).get("verifiedSourceSha256")):
        raise DispatchHold("BSA431_MASTER_DRIVE_PIN_MISMATCH")
    return receipt


def _checked_science_and_git(root: Path, controller: dict) -> dict:
    evidence = controller.get("scienceEvidence")
    if not isinstance(evidence, dict):
        raise DispatchHold("BSA431_INDEPENDENT_SIGNED_EVIDENCE_REQUIRED")
    count = controller.get("scientificAccepted")
    if (evidence.get("status") != "BSA400_ORIGINAL_SERWAY_SIGNED_SCIENCE_REVERIFIED"
            or type(count) is not int or not 89 <= count <= 429
            or count != evidence.get("independentlyAccepted")
            or evidence.get("publicationAuthorized") is not False
            or controller.get("sourceMutationAuthorizedByThisCycle") is not False
            or controller.get("codexAllowed") is not False
            or controller.get("currentMainSha") is None):
        raise DispatchHold("BSA431_SCIENTIFIC_CONTROLLER_EVIDENCE_UNVERIFIED")
    git = governor.git_reconcile(root, fetch=False)
    if (git.get("localSha") != controller["currentMainSha"]
            or git.get("localSha") != git.get("mainSha")
            or git.get("branch") not in ("", "main")):
        raise DispatchHold("BSA431_CLEAN_PROTECTED_MAIN_NOT_CURRENT")
    if (previous._hash_file(previous.SOURCE) != previous.SOURCE_SHA
            or previous._hash_file(previous.CANDIDATE) != previous.CANDIDATE_SHA):
        raise DispatchHold("BSA431_ORIGINAL_SOURCE_OR_CANDIDATE_MISMATCH")
    return git


def _binding(state: Path) -> tuple[int, int, int]:
    data = _read(state / BINDING)
    body = {k: v for k, v in data.items() if k != "integritySha256"}
    raw = json.dumps(body, sort_keys=True, separators=(",", ":"),
                     ensure_ascii=True).encode("utf8")
    if data.get("integritySha256") != sha256(raw).hexdigest():
        raise DispatchHold("BSA431_BROWSER_BINDING_INTEGRITY_FAILED")
    if (data.get("schemaVersion") != 1
            or data.get("origin") != "BSA431_AUTHENTICATED_EXISTING_ONE_TAB_UIA"
            or type(data.get("chromePid")) is not int
            or type(data.get("chromeHwnd")) is not int
            or type(data.get("sessionId")) is not int
            or min(data["chromePid"], data["chromeHwnd"]) < 100):
        raise DispatchHold("BSA431_CHROME_BINDING_NOT_OWNER_VERIFIED")
    return data["chromePid"], data["chromeHwnd"], data["sessionId"]


def _windows_processes():
    try:
        import psutil
    except ImportError as exc:
        raise DispatchHold("BSA431_PROCESS_DISCOVERY_UNAVAILABLE") from exc
    matches = []
    for p in psutil.process_iter(attrs=("pid", "name", "cmdline", "create_time")):
        try:
            args = p.info.get("cmdline") or ()
            if RUNNER_MODULE in args and p.info.get("name", "").casefold() in (
                    "python.exe", "pythonw.exe", "python"):
                matches.append(p)
        except (psutil.AccessDenied, psutil.NoSuchProcess) as exc:
            raise DispatchHold("BSA431_PROCESS_INVENTORY_NOT_COMPLETE") from exc
    if len(matches) > 1:
        raise DispatchHold("BSA431_DUPLICATE_CREATIVE_AUTHOR_PROCESSES")
    return matches


def _validate_chrome_session(chrome_pid: int, hwnd: int, session_id: int) -> None:
    if os.name != "nt":
        raise DispatchHold("BSA431_INTERACTIVE_WINDOWS_HOST_REQUIRED")
    try:
        import ctypes
        import psutil
        chrome = psutil.Process(chrome_pid)
        if chrome.name().casefold() != "chrome.exe":
            raise DispatchHold("BSA431_BOUND_PROCESS_NOT_CHROME")
        process_session = ctypes.c_ulong()
        if not ctypes.windll.kernel32.ProcessIdToSessionId(
                chrome_pid, ctypes.byref(process_session)):
            raise DispatchHold("BSA431_CHROME_SESSION_NOT_VERIFIABLE")
        if process_session.value != session_id:
            raise DispatchHold("BSA431_CHROME_SESSION_CHANGED")
        own_session = ctypes.c_ulong()
        if not ctypes.windll.kernel32.ProcessIdToSessionId(
                os.getpid(), ctypes.byref(own_session)):
            raise DispatchHold("BSA431_DISPATCHER_SESSION_NOT_VERIFIABLE")
        if own_session.value != session_id:
            raise DispatchHold("BSA431_DISPATCHER_NOT_INTERACTIVE_WITH_CHROME")
        if not ctypes.windll.user32.IsWindow(hwnd):
            raise DispatchHold("BSA431_BOUND_CHROME_WINDOW_GONE")
        observed = ctypes.c_ulong()
        ctypes.windll.user32.GetWindowThreadProcessId(
            hwnd, ctypes.byref(observed))
        if observed.value != chrome_pid:
            raise DispatchHold("BSA431_CHROME_WINDOW_PID_CHANGED")
        browser = ExistingChromeUIABrowser(hwnd=hwnd, expected_pid=chrome_pid)
        browser.attach()
        if not browser._auth().authenticated:
            raise DispatchHold("BSA431_SIGNED_IN_ONE_TAB_CHATGPT_REQUIRED")
    except (psutil.NoSuchProcess, psutil.AccessDenied) as exc:
        raise DispatchHold("BSA431_CHROME_PROCESS_NO_LONGER_AVAILABLE") from exc


def _base_report(status: str, **extras) -> dict:
    return {"status": status,
            "workerStarted": False, "newScheduledTasks": 0,
            "newAcademicAdmissions": 0, "academicAcceptanceAdvanced": False,
            "codexUsed": False, "paidModelApiCalls": 0,
            "automaticCodeMerge": False, "publicationAuthorized": False,
            **extras}


def reconcile(*, root: Path = ROOT, state: Path = STATE,
              lease: Path = previous.LEASE, controller: dict,
              now: datetime | None = None,
              processes=None, session_check=None,
              start_worker=None, recover_window=None,
              recover_shared_window=None, recover_lost_process=None,
              post_recovery_processes=None) -> dict:
    """At most one verified creative subprocess per existing scheduler cycle.

    No attempt to reset uncertain model Sends. Their immutable journals are
    a mandatory input to BSA415's existing no-replay reconciler.
    """
    observed_time_injected = now is not None
    now = now or datetime.now(timezone.utc)
    state.mkdir(parents=True, exist_ok=True)
    with previous._singleflight(state / "singleflight.lock"):
        try:
            auth = _authorization(root)
            scoped = governor.validate_project_policy(root)
            if (scoped.get("codexAllowed") is not False or
                    scoped.get("existingTaskCreativeBrokerAuthorized") is not True):
                raise DispatchHold("BSA431_UNREVIEWED_PORTABLE_SCHEDULER_POLICY")
            git = _checked_science_and_git(root, controller)
            fresh = _checked_lease(root, lease, now)
            # Immutable local scalars: the returned receipt may be a
            # mutable fixture or an updated remote-backed dict while Chrome
            # is recovering; never compare two aliases of the same object.
            original_master_sha = fresh["masterSha256"]
            original_master_revision = fresh["masterRevision"]
            chrome_pid, hwnd, session_id = _binding(state)
            running = (processes if processes is not None
                       else _windows_processes())
            if len(running) > 1:
                raise DispatchHold("BSA431_DUPLICATE_CREATIVE_AUTHOR_PROCESSES")
            if running:
                actual = running[0]
                observed_args = getattr(actual, "info", {}).get("cmdline")
                # A same-named Python module is not proof of the authorized
                # one-window, no-Codex actor. Bind its complete command to
                # the current user-owned Chrome and reviewed source mode.
                required = (
                    ("--existing-chrome-pid", str(chrome_pid)),
                    ("--existing-chrome-hwnd", str(hwnd)),
                )
                if (not isinstance(observed_args, (list, tuple))
                        or RUNNER_MODULE not in observed_args
                        or "--loop" not in observed_args
                        or "--continue-independent-lanes" not in observed_args
                        or "--master" not in observed_args
                        or any(flag not in observed_args or
                               observed_args.index(flag)+1 >= len(observed_args)
                               or observed_args[observed_args.index(flag)+1] != value
                               for flag,value in required)):
                    raise DispatchHold("BSA431_EXISTING_AUTHOR_CHROME_SCOPE_UNVERIFIED")
                # An old worker can be alive but stuck in REPAIR_OUTCOME_UNCERTAIN.
                # Never mislabel presence as successful task advancement.
                current = (protocol._read_json(
                    state.parent / "BoslaBSA415" / "last.json",
                    maximum=80_000)
                    if (state.parent / "BoslaBSA415" / "last.json").is_file()
                    else {})
                # BSA436: an existing PID + correct command line does not
                # imply its previously private HWND remains a safe one-tab
                # authenticated BOSLA project window. A user can open an
                # unrelated second tab while the worker is alive. Read-only
                # session verification must be fresh on EVERY scheduled cycle.
                # Do not navigate, close Chrome, kill the worker or launch a
                # replacement: preserving uncertain Sends takes precedence.
                try:
                    (session_check or _validate_chrome_session)(
                        chrome_pid, hwnd, session_id)
                except (DispatchHold, protocol.AuthorHold) as exc:
                    report = _base_report(
                        "BSA431_EXISTING_AUTHOR_BROWSER_UNSAFE",
                        existingPid=actual.pid,
                        observedAuthorStatus=current.get("status"),
                        observedTaskId=current.get("taskId"),
                        errorCode=str(exc)[:180],
                        processAliveButBrowserUnsafe=True,
                        progressNotClaimed=True,
                        currentMain=git["mainSha"],
                        masterAttestationExpiresUtc=fresh["validUntilUtc"])
                    previous._write(state / "last.json", report)
                    return report
                report = _base_report(
                    "BSA431_EXISTING_AUTHOR_PROCESS_VERIFIED",
                    existingPid=actual.pid,
                    observedAuthorStatus=current.get("status"),
                    observedTaskId=current.get("taskId"),
                    progressNotClaimed=True, currentMain=git["mainSha"],
                    masterAttestationExpiresUtc=fresh["validUntilUtc"])
                if current.get("status") == "BSA419_REPAIR_OUTCOME_UNCERTAIN":
                    report["status"] = "BSA431_EXISTING_AUTHOR_REPAIR_UNCERTAIN"
                previous._write(state / "last.json", report)
                return report
            check = session_check or _validate_chrome_session
            recovered_kind = None
            try:
                check(chrome_pid, hwnd, session_id)
            except (DispatchHold,protocol.AuthorHold) as exc:
                if str(exc) == shared_recovery.SHARED_CODE:
                    if auth["existingUserChromeSharedWindowRecoveryAllowed"] is not True:
                        raise DispatchHold(
                            "BSA436_SHARED_WINDOW_RECOVERY_NOT_OWNER_APPROVED")
                    if session_check is not None and recover_shared_window is None:
                        raise  # A test stub cannot launch native Chrome by default.
                    remedy=(recover_shared_window or
                            shared_recovery.restore_shared_dedicated_window)
                    chrome_pid,hwnd,session_id=remedy(
                        state=state,chrome_pid=chrome_pid,
                        old_hwnd=hwnd,session_id=session_id,
                        owner_authorized=True)
                    check(chrome_pid,hwnd,session_id)
                    recovered_kind = "shared"
                elif str(exc) == "BSA431_CHROME_PROCESS_NO_LONGER_AVAILABLE":
                    if auth.get("existingUserChromeLostProcessRecoveryAllowed") is not True:
                        raise DispatchHold(
                            "BSA438_LOST_CHROME_PROCESS_RECOVERY_NOT_OWNER_APPROVED")
                    if session_check is not None and recover_lost_process is None:
                        raise  # Test/stub cannot launch Chrome as side effect.
                    remedy = (recover_lost_process or
                              lost_recovery.restore_lost_process_window)
                    chrome_pid, hwnd, session_id = remedy(
                        state=state, chrome_pid=chrome_pid,
                        old_hwnd=hwnd, session_id=session_id,
                        owner_authorized=True)
                    check(chrome_pid, hwnd, session_id)
                    recovered_kind = "lost"
                elif str(exc) == "BSA431_BOUND_CHROME_WINDOW_GONE":
                    if session_check is not None and recover_window is None:
                        raise  # Artificial/test validators cannot launch real Chrome.
                    remedy=(recover_window or
                            recovery.restore_missing_dedicated_window)
                    chrome_pid,hwnd,session_id=remedy(
                        state=state,chrome_pid=chrome_pid,
                        old_hwnd=hwnd,session_id=session_id)
                    check(chrome_pid,hwnd,session_id)
                    recovered_kind = "missing"
                else:
                    raise  # Wrong PID/login/one-tab foreign chat not recoverable.
            if recovered_kind is not None:
                # A new HWND may take ~45 seconds to authenticate. Do not
                # transfer the ORIGINAL pre-recovery source/lease/PID proof
                # unexamined to the next native creative writer launch.
                # A revoked scope, newly running worker, changed signed
                # frontier/main, or expired original Drive receipt is a HOLD.
                after_auth = _authorization(root)
                if (recovered_kind == "shared" and
                        after_auth["existingUserChromeSharedWindowRecoveryAllowed"]
                        is not True):
                    raise DispatchHold(
                        "BSA436_OWNER_SHARED_WINDOW_SCOPE_REVOKED")
                if (recovered_kind == "lost" and
                        after_auth.get("existingUserChromeLostProcessRecoveryAllowed")
                        is not True):
                    raise DispatchHold(
                        "BSA438_OWNER_LOST_PROCESS_SCOPE_REVOKED")
                if (recovered_kind == "missing" and
                        after_auth["existingUserChromeNewWindowRecoveryAllowed"]
                        is not True):
                    raise DispatchHold(
                        "BSA434_OWNER_MISSING_WINDOW_SCOPE_REVOKED")
                # Reconciliation is independent of the transient Chrome
                # window state, never a model-generated science receipt.
                _checked_science_and_git(root,controller)
                refreshed = _checked_lease(
                    root,lease,
                    now if observed_time_injected else datetime.now(timezone.utc))
                if (refreshed.get("masterSha256") != original_master_sha
                        or refreshed.get("masterRevision") != original_master_revision):
                    raise DispatchHold("BSA436_DRIVE_SOURCE_CHANGED_DURING_RECOVERY")
                repeated = (
                    post_recovery_processes()
                    if post_recovery_processes is not None else
                    processes if processes is not None else
                    _windows_processes())
                if not isinstance(repeated,(list,tuple)) or len(repeated)!=0:
                    raise DispatchHold(
                        "BSA436_CREATIVE_AUTHOR_APPEARED_BEFORE_LAUNCH")
            args = [
                sys.executable, "-B", "-u", "-m", RUNNER_MODULE,
                "--master", str(previous.MASTER),
                "--live-sha", fresh["masterSha256"],
                "--live-revision", fresh["masterRevision"],
                "--existing-chrome-hwnd", str(hwnd),
                "--existing-chrome-pid", str(chrome_pid),
                "--loop", "--poll-seconds", "20",
                "--continue-independent-lanes",
                "--max-independent-lanes", str(MAX_LANE_BUDGET),
            ]
            # Durable dispatch intent BEFORE native process creation. If the
            # launcher returns ambiguously, reconcile the process table at the
            # next scheduler invocation; never issue an immediate retry.
            intent = _base_report(
                "BSA431_AUTHOR_LAUNCH_INTENT_RECORDED",
                currentMain=git["mainSha"], requestedAtUtc=now.isoformat(),
                launchCommandSha256=sha256("\0".join(args).encode()).hexdigest(),
                masterAttestationExpiresUtc=fresh["validUntilUtc"])
            previous._write(state / "last.json", intent)
            if start_worker is not None:
                worker = start_worker(args, root)
            else:
                log = state / "noncodex-author.log"
                # Parent Task Scheduler run may finish; start the same user's
                # child independently within the interactive Windows session.
                with log.open("ab") as output:
                    flags = (getattr(subprocess, "DETACHED_PROCESS", 0)
                             | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0))
                    worker = subprocess.Popen(
                        args, cwd=root, shell=False, stdin=subprocess.DEVNULL,
                        stdout=output, stderr=subprocess.STDOUT,
                        creationflags=flags, close_fds=True,
                        env={**os.environ, "PYTHONIOENCODING": "utf-8"})
            pid = worker.pid
            if type(pid) is not int or pid <= 0:
                raise DispatchHold("BSA431_AUTHOR_START_PID_NOT_VERIFIABLE")
            report = _base_report(
                "BSA431_AUTHOR_PROCESS_LAUNCHED",
                workerStarted=True, startedPid=pid,
                currentMain=git["mainSha"],
                masterAttestationExpiresUtc=fresh["validUntilUtc"],
                independentScientificAcceptanceStillRequired=True,
                codeReviewAndMergeStillRequired=True)
            previous._write(state / "last.json", report)
            return report
        except (DispatchHold, recovery.ChromeRecoveryHold,
                shared_recovery.SharedWindowHold,
                lost_recovery.LostProcessHold,
                previous.Hold, governor.GateStop,
                protocol.AuthorHold, OSError, ValueError, KeyError) as exc:
            code = (exc.code if isinstance(exc, governor.GateStop)
                    else str(exc)[:180])
            hold = _base_report(
                "BSA431_EXISTING_TASK_AUTHOR_DISPATCH_HELD",
                errorCode=code)
            previous._write(state / "last.json", hold)
            return hold
