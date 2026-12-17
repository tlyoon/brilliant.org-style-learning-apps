"""BSA492: owner-context recovery of the independent BSA491 resident.

This is a *process bootstrap*, not permission to invoke Codex from BSA400.
The already installed BSA449 owner-account task is the only native entrypoint.
On each verified owner tick, after BSA400 has returned, it checks live source,
L3 role, original BSA489 case, BSA488 no-Send result, and process owner. Only
then may it start a different pythonw.exe --loop process using CREATE_NO_WINDOW.
No new scheduled task, Startup shortcut, shell, UAC, owner impersonation, PR
approval, scientific signature, protected merge, or publication.
"""
from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys

from app_generator.runtime.bsa449_headless_launch import (
    no_console_subprocess_kwargs,
)

MODULE = "scripts.bosla_bsa491_independent_l3_resident"
ARGS = ("-B", "-m", MODULE, "--loop")
ALLOWED_POSTMERGE = frozenset((
    "BSA475_CURRENT_SOURCE_READY",
    "BSA475_PR_CONFLICTS_ISOLATED",
    "BSA475_PR_CONFLICT_ISOLATED",
    "BSA475_PR_PENDING_CI",
    "BSA475_PR_UPDATE_NOT_ELIGIBLE",
    "BSA475_REFRESH_ALREADY_RECONCILED",
))


class ResidentBootstrapHold(ValueError):
    """Required owner-context, source, or native headless proof is absent."""


def _same_owner(a: str, b: str) -> bool:
    return (type(a) is str and type(b) is str and bool(a)
            and a.casefold() == b.casefold())


def _real_owner_and_processes(*, root: Path, executable: Path):
    """Never infer that Desktop Commander sandbox is the signed-in owner."""
    import psutil
    username = psutil.Process(os.getpid()).username()
    # Python's Path.owner() is NOT supported on this Windows installation.
    # Compare real Windows owner SIDs with the launcher's token SID instead;
    # never bypass Git ownership checks or impersonate the owner's token.
    try:
        import win32api
        import win32con
        import win32security
        token = win32security.OpenProcessToken(
            win32api.GetCurrentProcess(), win32con.TOKEN_QUERY)
        current_sid = win32security.GetTokenInformation(
            token, win32security.TokenUser)[0]
        for file in (root, executable):
            descriptor = win32security.GetFileSecurity(
                str(file), win32security.OWNER_SECURITY_INFORMATION)
            if (win32security.ConvertSidToStringSid(current_sid) !=
                    win32security.ConvertSidToStringSid(
                        descriptor.GetSecurityDescriptorOwner())):
                raise ResidentBootstrapHold("BSA492_OWNER_TOKEN_SID_MISMATCH")
    except ResidentBootstrapHold:
        raise
    except (OSError, ValueError, ImportError) as exc:
        raise ResidentBootstrapHold("BSA492_OWNER_SID_CANNOT_BE_VERIFIED") from exc
    running = []
    for proc in psutil.process_iter(["pid", "cmdline"]):
        if proc.pid == os.getpid():
            continue
        try:
            args = proc.info.get("cmdline") or []
            if MODULE not in args:
                continue
            if (args != [str(executable), *ARGS]
                    or not _same_owner(proc.username(), username)
                    or Path(proc.cwd()).resolve() != root.resolve()):
                raise ResidentBootstrapHold("BSA492_UNTRUSTED_OR_DUPLICATE_L3_PROCESS")
            running.append(proc)
        except (psutil.AccessDenied, psutil.NoSuchProcess, OSError) as exc:
            raise ResidentBootstrapHold("BSA492_RESIDENT_INVENTORY_UNVERIFIABLE") from exc
    if len(running) > 1:
        raise ResidentBootstrapHold("BSA492_MULTIPLE_L3_RESIDENTS")
    return username, running


def verify_source_bound_activation(*, root: Path, owner_state: Path,
                                   master: dict, preflight: dict,
                                   handoff: dict, postmerge: str) -> str:
    """Verify the same source-bound evidence without manufacturing an L3 grant."""
    from scripts import bosla_portable_development_governor as governor
    from scripts import bosla_bsa483_engineering_role_gate as role
    from scripts.bosla_bsa490_independent_l3_executor import original_request

    if (not isinstance(root, Path) or not isinstance(owner_state, Path)
            or root.is_symlink() or owner_state.is_symlink()
            or postmerge not in ALLOWED_POSTMERGE):
        raise ResidentBootstrapHold("BSA492_POSTMERGE_SOURCE_NOT_READY")
    scope = role.verified_source_scope(root)
    if (scope.get("l3SourceDevelopmentAuthorized") is not True
            or scope.get("l2CodexAllowed") is not False
            or scope.get("protectedMergeAuthorized") is not False
            or scope.get("academicAdmissionAuthorized") is not False):
        raise ResidentBootstrapHold("BSA492_REVIEWED_L3_ROLE_NOT_AUTHORIZED")
    source = governor.git_reconcile(root, fetch=False)
    head = source.get("mainSha")
    if (type(head) is not str or len(head) != 40
            or source.get("localSha") != head
            or source.get("branch") not in ("", "main")
            or governor._call(["git", "status", "--porcelain"], cwd=root)):
        raise ResidentBootstrapHold("BSA492_PROTECTED_MAIN_NOT_CLEAN")
    from scripts.bosla_bsa483_engineering_role_gate import MASTER_STATUS
    if (type(master) is not dict
            or master.get("contractVerificationMode") != MASTER_STATUS
            or master.get("remoteFreshnessVerifiedThisCycle") is not True
            or master.get("transportAuthenticated") is not True):
        raise ResidentBootstrapHold("BSA492_FRESH_AUTHENTICATED_MASTER_REQUIRED")
    if (type(preflight) is not dict
            or preflight.get("status") != "BSA488_NO_SEND_HOST_OBSERVED"
            or preflight.get("sourceMainSha") != head
            or preflight.get("noSendInputDesktopObserved") is not True
            or preflight.get("independentWitnessVerified") is not False
            or preflight.get("modelSendAuthorized") is not False
            or preflight.get("modelRequests") != 0):
        raise ResidentBootstrapHold("BSA492_NATIVE_NO_SEND_PREFLIGHT_REQUIRED")
    if (type(handoff) is not dict
            or handoff.get("status") not in (
                "BSA489_SOURCE_BOUND_HANDOFF_CREATED",
                "BSA489_EXISTING_HANDOFF_REUSED",
                "BSA489_PRIOR_CODEX_CLAIM_DEFERRED_NO_RESEND",
                "BSA489_CROSS_HEAD_CANONICAL_TASK_DEFERRED_NO_RESEND")
            or handoff.get("modelRequests") != 0
            or handoff.get("newCodeWorkerStarted") is not False
            or handoff.get("newAcademicAdmissions") != 0):
        raise ResidentBootstrapHold("BSA492_ORIGINAL_HANDOFF_NOT_VERIFIED")
    if handoff.get("status") == "BSA489_PRIOR_CODEX_CLAIM_DEFERRED_NO_RESEND":
        # BSA493's old-claim deferral is NOT a new Codex authorization.
        # Keep the native L3 resident restartable so it can observe the
        # previous attempt and help select separate local engineering work.
        from app_generator.runtime import bsa465_conditional_codex_invocation as gate
        from scripts.bosla_bsa493_historical_uncertain_codex_recovery import (
            inspect as inspect_old_codex_send,
        )
        old_case = handoff.get("caseSha256")
        if (handoff.get("mayReplayOriginalCase") is not False
                or not gate.SHA64.fullmatch(str(old_case))):
            raise ResidentBootstrapHold("BSA492_OLD_CLAIM_DEFERRAL_UNVERIFIED")
        source = inspect_old_codex_send(
            owner_state=owner_state, case_sha=old_case, main_sha=head)
        if (source.get("status") != "BSA493_AGED_UNCERTAIN_CODEX_DEFERRED_NO_RESEND"
                or source.get("caseSha256") != old_case
                or source.get("sourceMainSha") != head
                or source.get("mayReplayOriginalCase") is not False
                or source.get("originalOutcomeStillUncertain") is not True
                or gate.sha(source) != handoff.get("reconciliationSha256")):
            raise ResidentBootstrapHold("BSA492_OLD_CODEX_EVIDENCE_CHANGED")
    if handoff["status"] == "BSA489_CROSS_HEAD_CANONICAL_TASK_DEFERRED_NO_RESEND":
        # A future Git revision may have NO handoff request on disk because
        # the upstream BSA465 selector correctly quarantined the same task.
        # Keep the independent L3 resident recoverable without manufacturing
        # a new handoff or giving the no-Codex controller Send authority.
        from app_generator.runtime import bsa465_conditional_codex_invocation as gate
        from scripts import bosla_bsa494_cross_revision_task_reconciliation as cross
        case_sha = handoff.get("caseSha256")
        if (handoff.get("sourceMainSha") != head
                or handoff.get("mayReplayOriginalCase") is not False
                or not gate.SHA64.fullmatch(str(case_sha))):
            raise ResidentBootstrapHold("BSA492_CROSS_HEAD_CASE_UNVERIFIED")
        proof = cross.inspect(
            owner_state=owner_state, main_sha=head,
            case_sha=case_sha, root=root)
        if (proof.get("status") != cross.SAME_TASK
                or proof.get("canonicalTaskId") !=
                   handoff.get("canonicalTaskId")
                or gate.sha(proof) !=
                   handoff.get("reconciliationSha256")):
            raise ResidentBootstrapHold("BSA492_CROSS_HEAD_QUARANTINE_CHANGED")
        return head
    request, case = original_request(
        owner_state=owner_state, main_sha=head,
        state_dir=owner_state / "BoslaBSA400")
    if (case.get("newAcademicAdmissions") != 0
            or request.get("newProviderCalls") != 0
            or request.get("studentPublicationAuthorized") is not False):
        raise ResidentBootstrapHold("BSA492_SOURCE_CASE_AUTHORITY_UNTRUSTED")
    return head


def ensure_resident(*, root: Path, owner_state: Path, master: dict,
                    preflight: dict, handoff: dict, postmerge: str,
                    popen=None, platform: str | None = None,
                    executable: str | None = None,
                    inventory=None) -> dict:
    """Start at most one native pythonw L3 resident; existing owner task retries.

    BSA491 itself enforces singleflight and BSA490 immutable per-case Send claims.
    An uncertain prior model Send is NEVER cleared or replayed by this launcher.
    """
    selected = os.name if platform is None else platform
    exe = Path(sys.executable if executable is None else executable)
    if (selected != "nt" or exe.name.casefold() != "pythonw.exe"
            or not exe.is_file() or exe.is_symlink()
            or not (root / "scripts" / "bosla_bsa491_independent_l3_resident.py").is_file()
            or (root / "scripts" / "bosla_bsa491_independent_l3_resident.py").is_symlink()):
        raise ResidentBootstrapHold("BSA492_NATIVE_PINNED_PYTHONW_REQUIRED")
    head = verify_source_bound_activation(
        root=root, owner_state=owner_state, master=master,
        preflight=preflight, handoff=handoff, postmerge=postmerge)
    # All production paths call the real token and process observer. Tests
    # may inject an inventory, never a policy or model authorization.
    owner, active = (_real_owner_and_processes(root=root, executable=exe)
                     if inventory is None else inventory(root, exe))
    if active:
        return {
            "status": "BSA492_OWNER_L3_RESIDENT_ALREADY_ACTIVE",
            "pid": active[0].pid, "sourceMainSha": head,
            "newCodeWorkerStarted": False, "modelRequests": 0,
            "newScheduledTasks": 0, "studentPublicationAuthorized": False,
        }
    command = [str(exe), *ARGS]
    flags = no_console_subprocess_kwargs(platform="nt")
    spawn = subprocess.Popen if popen is None else popen
    try:
        child = spawn(
            command, cwd=str(root), shell=False, stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
            **flags)
    except (OSError, ValueError) as exc:
        raise ResidentBootstrapHold("BSA492_NATIVE_WINDOWLESS_START_FAILED") from exc
    if (type(child.pid) is not int or child.pid <= 0
            or child.poll() is not None):
        raise ResidentBootstrapHold("BSA492_CHILD_NOT_LIVE_AFTER_START")
    # The parent never calls the L3 worker or Codex; the child checks and
    # records actual task execution. PID only proves a process was created.
    return {
        "status": "BSA492_OWNER_L3_STARTED_PENDING_RUNTIME_VERIFICATION",
        "pid": child.pid, "sourceMainSha": head,
        "newCodeWorkerStarted": False, "modelRequests": 0,
        "newScheduledTasks": 0, "studentPublicationAuthorized": False,
    }
