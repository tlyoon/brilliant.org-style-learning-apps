"""BSA482 independent, finite L1 engineering selector.

This file never imports BSA400 or relies on a running L2 supervisor.
It reopens original durable cases and source head. A selected task is NOT
a launched Codex worker. A separately authorized, genuinely windowless
one-shot executor is required to perform that next step.
"""
from __future__ import annotations

from datetime import datetime, timezone
import json
import os
from pathlib import Path

from app_generator.runtime import bsa465_conditional_codex_invocation as selector
from scripts import bosla_portable_development_governor as governor

STATE = Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData/Local"))) / "Microvid"
REPO = "tlyoon/brilliant.org-style-learning-apps"


def _read(path: Path, limit: int = 170000) -> dict:
    if (path.is_symlink() or not path.is_file()
            or path.stat().st_size > limit):
        raise ValueError("BSA482_UNTRUSTED_NATIVE_RECEIPT")
    obj = json.loads(path.read_text(encoding="utf-8"))
    if type(obj) is not dict:
        raise ValueError("BSA482_RECEIPT_NOT_OBJECT")
    return obj


def select(*, root: Path, state_dir: Path, report: dict,
           current_main_sha: str, prior: dict | None = None,
           open_prs: list[dict] | None = None,
           project_policy: dict | None = None,
           owner_scope: dict | None = None,
           master_attestation: dict | None = None) -> dict:
    """Finite L1 decision: no dependency on L2 start or science signoff."""
    if (type(report) is not dict or
            report.get("currentMainSha") != current_main_sha or
            report.get("newAcademicAdmissions") != 0 or
            report.get("publicationAuthorized") is not False or
            type(report.get("scientificAccepted")) is not int):
        raise ValueError("BSA482_STALE_OR_UNVERIFIED_ENGINEERING_INPUT")
    return selector.inspect(
        root=root, owner_state=state_dir.parent, state_dir=state_dir,
        report=report, previous=prior or {},
        project_policy=project_policy or {},
        owner_authorization=owner_scope or {},
        master_attestation=master_attestation or {},
        now=datetime.now(timezone.utc), open_prs=open_prs)



def recover_without_l2(*, state_dir: Path, main_sha: str,
                       private: Path) -> dict:
    """Recover the task from ORIGINAL signed state and immutable cases.

    L1 is independent of any BSA400 last-completed receipt, process, status,
    scheduler or PR merge. Missing/ambiguous original evidence is an honest
    hold, not a request to run the broken controller to fix itself.
    """
    from scripts.bosla_bsa411_unsigned_science_preflight import (
        independently_reopen_latest_signed_stage,
    )
    if not selector.MAIN40.fullmatch(str(main_sha)):
        raise ValueError("BSA482_INVALID_PROTECTED_MAIN")
    try:
        signed = independently_reopen_latest_signed_stage(private)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise ValueError("BSA482_SIGNED_FRONTIER_UNAVAILABLE") from exc
    accepted = signed["verifiedCount"]
    if type(accepted) is not int or not 0 <= accepted <= 429:
        raise ValueError("BSA482_INVALID_INDEPENDENT_SIGNED_FRONTIER")
    directory = state_dir / "bsa460-recovery-cases"
    if directory.is_symlink() or not directory.is_dir():
        raise ValueError("BSA482_ORIGINAL_SOURCE_CASE_DIRECTORY_ABSENT")
    cases = sorted(directory.glob("case-*.json"))
    if len(cases) > 256:
        raise ValueError("BSA482_UNBOUNDED_RECOVERY_CASES")
    eligible = []
    for path in cases:
        case = _read(path, limit=12000)
        digest = selector.sha(case)
        if path.name != "case-" + digest + ".json":
            raise ValueError("BSA482_TAMPERED_ORIGINAL_CASE")
        from scripts import bosla_bsa496_technical_recovery_lane as technical
        if technical.is_technical_case(case):
            continue
        if (case.get("currentProtectedMainSha") != main_sha
                or case.get("academicAcceptedBefore") != accepted
                or case.get("dependencyClass") not in (
                    "ENGINEERING_REPAIR_REQUIRED", "ENGINEERING_TRIAGE_REQUIRED")
                or case.get("requiresNewSourceCodePR") is not True):
            continue
        if (case.get("normalHandlerExecutionVerified") is not True
                or case.get("newAcademicAdmissions") != 0
                or case.get("studentPublicationAuthorized") is not False
                or case.get("rawModelCodeMayExecute") is not False):
            raise ValueError("BSA482_UNVERIFIED_CURRENT_CASE")
        eligible.append((path, digest, case))
    if len(eligible) != 1:
        raise ValueError("BSA482_CURRENT_CASE_COUNT_" + str(len(eligible)))
    path, digest, case = eligible[0]
    repair = {
        "casePath": str(path), "caseSha256": digest,
        "cause": case["observedRootCause"],
        "normalRegisteredHandlerExecuted": True,
        "engineeringTaskPrepared": True,
        "dependencyClass": case["dependencyClass"],
        "newAcademicAdmissions": 0,
        "studentPublicationAuthorized": False,
    }
    return {
        "currentMainSha": main_sha, "scientificAccepted": accepted,
        "newAcademicAdmissions": 0, "publicationAuthorized": False,
        "automaticStructuralRepair": repair,
        "recoveredIndependentlyOfL2": True,
        "originalSignedScienceHead": signed["sourceHead"],
    }


def precycle(*, root: Path, state_dir: Path,
             runtime_evidence: dict | None = None) -> dict:
    """Existing pythonw BSA449 calls this BEFORE importing BSA400.

    On a blocked/absent receipt, leave L2 runnable. This is an independent
    bootstrap decision, never a synthetic process start or self-approval.
    """
    # Separate BSA483 L3 role is checked by the independent L1 entrypoint.
    # Source policy is NOT a grant to launch a model or self-merge source.
    from scripts import bosla_bsa483_engineering_role_gate
    try:
        evidence = runtime_evidence if isinstance(runtime_evidence, dict) else {}
        scoped = bosla_bsa483_engineering_role_gate.evaluate(
            root=root, master=evidence.get("master"),
            quiet_host=evidence.get("quiet_host"),
            model_access=evidence.get("model_access"),
            verified_worker_inventory=evidence.get("worker_inventory"),
            now=datetime.now(timezone.utc))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        scoped = {"status": "BSA483_SOURCE_ROLE_UNVERIFIED",
                  "reason": str(exc)[:120], "codexInvoked": False}
    response = {"scopedCodexEngineeringRole": scoped,
                "status": "BSA482_L1_NO_VERIFIED_DISPATCH",
                "newCodeWorkerStarted": False, "codexInvoked": False,
                "academicAdmissions": 0, "studentPublicationAuthorized": False}
    try:
        git = governor.git_reconcile(root, fetch=False)
        if (git.get("localSha") != git.get("mainSha") or
                git.get("branch") not in ("main", "")):
            return {**response, "reason": "BSA482_SOURCE_NOT_CURRENT"}
        source = state_dir / "last-completed.json"
        def standalone_report():
            try:
                return recover_without_l2(
                    state_dir=state_dir, main_sha=git["mainSha"],
                    private=state_dir.parent / "BoslaV3ReviewYoga6")
            except ValueError as exc:
                # Absence (not ambiguity or corruption) of an academic case
                # is not a reason to halt independently scoped engineering.
                if str(exc) not in ("BSA482_CURRENT_CASE_COUNT_0",
                                   "BSA482_ORIGINAL_SOURCE_CASE_DIRECTORY_ABSENT"):
                    raise
                from scripts.bosla_bsa411_unsigned_science_preflight import (
                    independently_reopen_latest_signed_stage,
                )
                signed = independently_reopen_latest_signed_stage(
                    state_dir.parent / "BoslaV3ReviewYoga6")
                count = signed["verifiedCount"]
                if type(count) is not int or not 0 <= count <= 429:
                    raise ValueError("BSA496_SIGNED_FRONTIER_UNVERIFIED")
                return {"currentMainSha": git["mainSha"], "scientificAccepted": count,
                        "newAcademicAdmissions": 0, "publicationAuthorized": False,
                        "recoveredIndependentlyOfL2": True}
        if source.is_file():
            prior = _read(source)
            if prior.get("currentMainSha") == git["mainSha"]:
                report = prior
            else:
                report = standalone_report()
        else:
            report = standalone_report()
        project = governor.validate_project_policy(root)
        owner = _read(root / "docs" / "bosla_bsa400_owner_authorization.json")
        # Independently verified real L1/L3 source role supersedes only for
        # THAT decision, never for BSA400 or an old cached lease. The actual
        # Codex executor still checks claim, isolation, quota and quiet host.
        # Ordinary BSA449 has no fresh remote attestation and stays read-only.
        attestation = {
            "contractVerificationMode": report.get("contractVerificationMode"),
            "remoteFreshnessVerifiedThisCycle": False}
        if scoped.get("status") == (
                "BSA483_SCOPED_L3_EVIDENCE_READY_FOR_BSA465_CLAIM"):
            role = bosla_bsa483_engineering_role_gate
            project = role._json(root, role.PROJECT)
            owner = role._json(root, role.ROLE)
            attestation = evidence["master"]
            report["independentCodeWorkerIdleConfirmed"] = True
        # Do not infer an empty PR inventory from a stale checkpoint.
        # Run the same audited, paginated *read-only* GitHub check as L2.
        prs = governor.audit_open_prs(root)
        from app_generator.runtime.bsa500_ui_only import (
            codex_paused, prepare_reviewed_ui_handoff, PAUSED,
        )
        if codex_paused(state_dir.parent):
            # No model dispatch and no claim change in UI-only mode. Reopen
            # existing protected backlog independently of Codex eligibility.
            from scripts.bosla_bsa411_unsigned_science_preflight import (
                independently_reopen_latest_signed_stage,
            )
            signed = independently_reopen_latest_signed_stage(
                state_dir.parent / "BoslaV3ReviewYoga6")
            if signed.get("verifiedCount") != report["scientificAccepted"]:
                raise ValueError("BSA500_SIGNED_FRONTIER_CHANGED")

            def ui_current():
                actual = governor.git_reconcile(root, fetch=False)
                return (actual.get("mainSha") == git["mainSha"]
                        and actual.get("localSha") == git["mainSha"]
                        and actual.get("branch") in ("main", ""))
            handoff = prepare_reviewed_ui_handoff(
                root=root, state_dir=state_dir, main=git["mainSha"],
                count=report["scientificAccepted"], open_prs=prs, verify_head=ui_current)
            return {**response, "status": PAUSED, "sourceMainSha": git["mainSha"],
                    "uiEngineeringHandoff": handoff, "nextSafeAction": "UI_SOURCE_EDIT_ONLY",
                    "reason": PAUSED}
        def decide(candidate_report):
            return select(root=root, state_dir=state_dir, report=candidate_report,
                          current_main_sha=git["mainSha"], open_prs=prs,
                          project_policy=project, owner_scope=owner,
                          master_attestation=attestation)
        plan = decide(report)
        from scripts.bosla_bsa495_successor_recovery import find_successor
        # Reuse the real BSA494 proof before looking elsewhere. The current
        # A107 case remains quarantined; a different verified case must
        # independently pass the same BSA465 gates, not a renamed A107.
        try:
            plan, successor = find_successor(
                root=root, state_dir=state_dir, report=report, plan=plan,
                decide=decide, read=_read)
        except (OSError, ValueError, TypeError, KeyError) as recovery_error:
            successor = {"status": "BSA495_SUCCESSOR_EVIDENCE_HELD",
                         "reason": str(recovery_error)[:120],
                         "newCodeWorkerStarted": False, "newModelRequests": 0}
        # Only an independently verified BSA494 quarantine and explicit
        # lack of another eligible case permit separate source-free discovery.
        # Never relabel A107, and never start a model from this L2/L1 path.
        no_primary = plan.get("status") == selector.STATUS_NO_TASK
        if (no_primary or
                successor.get("status") == "BSA495_NO_DISTINCT_VERIFIED_SUCCESSOR"):
            from scripts import bosla_bsa496_technical_recovery_lane as technical
            def still_current():
                actual = governor.git_reconcile(root, fetch=False)
                return (actual.get("mainSha") == git["mainSha"]
                        and actual.get("localSha") == git["mainSha"]
                        and actual.get("branch") in ("main", ""))
            try:
                from scripts.bosla_bsa411_unsigned_science_preflight import (
                    independently_reopen_latest_signed_stage,
                )
                signed = independently_reopen_latest_signed_stage(
                    state_dir.parent / "BoslaV3ReviewYoga6")
                if signed.get("verifiedCount") != report["scientificAccepted"]:
                    raise ValueError("BSA496_SIGNED_FRONTIER_CHANGED")
                discovery = technical.discover(
                    root=root, state_dir=state_dir, main=git["mainSha"],
                    count=report["scientificAccepted"], verify_head=still_current)
                if no_primary:
                    plan, successor = technical.select_without_academic_case(
                        root=root, state_dir=state_dir, main=git["mainSha"],
                        count=report["scientificAccepted"], plan=plan,
                        decide=lambda repair: decide(
                            {**report, "automaticStructuralRepair": repair}),
                        read=_read)
                else:
                    plan, successor = find_successor(
                        root=root, state_dir=state_dir, report=report, plan=plan,
                        decide=decide, read=_read)
                successor["technicalDiscovery"] = discovery
                # Do not stop autonomous development merely because reviewed
                # regression tests pass. Independently check protected roadmap
                # objectives and reuse the very same claim and handoff gates.
                if successor.get("status") in ("BSA496_NO_ELIGIBLE_TECHNICAL_CASE",
                                               "BSA495_NO_DISTINCT_VERIFIED_SUCCESSOR"):
                    from scripts import bosla_bsa498_verified_engineering_backlog as backlog
                    try:
                        backlog_discovery = backlog.discover(
                            root=root, state_dir=state_dir, main=git["mainSha"],
                            count=report["scientificAccepted"], verify_head=still_current)
                        if no_primary:
                            plan, successor = technical.select_without_academic_case(
                                root=root, state_dir=state_dir, main=git["mainSha"],
                                count=report["scientificAccepted"], plan=plan,
                                decide=lambda repair: decide(
                                    {**report, "automaticStructuralRepair": repair}), read=_read)
                        else:
                            plan, successor = find_successor(
                                root=root, state_dir=state_dir, report=report,
                                plan=plan, decide=decide, read=_read)
                        successor["technicalDiscovery"] = discovery
                        successor["backlogDiscovery"] = backlog_discovery
                        if successor.get("status") in ("BSA496_NO_ELIGIBLE_TECHNICAL_CASE",
                                                       "BSA495_NO_DISTINCT_VERIFIED_SUCCESSOR"):
                            successor["backlogDisposition"] = (
                                "BSA498_NO_ELIGIBLE_REVIEWED_OBJECTIVE"
                                if any(row["status"] == "OPEN" for row in backlog_discovery["checks"])
                                else "BSA498_BACKLOG_EXHAUSTED_OR_UNVERIFIED_REVIEW_TASK_INTAKE")
                    except (ValueError, OSError, KeyError, TypeError, governor.GateStop) as exc:
                        successor["backlogDiscovery"] = {
                            "status": "BSA498_REVIEWED_BACKLOG_DISCOVERY_HELD",
                            "reason": str(exc)[:120], "newModelRequests": 0}
            except (ValueError, OSError, KeyError, TypeError, governor.GateStop) as exc:
                successor["technicalDiscovery"] = {
                    "status": "BSA496_TECHNICAL_DISCOVERY_HELD",
                    "reason": str(exc)[:120], "newModelRequests": 0}
        # The independent L3 source role and the physical no-Send trial
        # have separate meanings. Do not advertise a launched worker while
        # BSA483 is still awaiting an independently witnessed model Send.
        from scripts.bosla_bsa488_native_quiet_preflight import _safe_prior
        host_receipt = _safe_prior(
            state_dir.parent / "BoslaBSA488" /
            ("no-send-" + git["mainSha"] + ".json"), git["mainSha"])
        if scoped.get("status") == (
                "BSA483_SCOPED_L3_EVIDENCE_READY_FOR_BSA465_CLAIM"):
            action = "BSA482_SEPARATE_AUTHORIZED_EXECUTOR_AND_GLOBAL_CLAIM"
        elif (host_receipt is not None
              and host_receipt.get("status") == "BSA488_NO_SEND_HOST_OBSERVED"):
            action = "BSA488_INDEPENDENT_REAL_SEND_WITNESS_REQUIRED"
        elif (host_receipt is not None
              and host_receipt.get("status") == "BSA488_HOST_PREFLIGHT_HELD"):
            action = "BSA495_TERMINAL_PREFLIGHT_HELD_DO_NOT_REPEAT"
        elif scoped.get("reason") == "BSA483_REAL_QUIET_HOST_ACCEPTANCE_REQUIRED":
            action = "BSA488_RUN_BOUNDED_NO_SEND_PREFLIGHT"
        else:
            action = scoped.get("reason") or (
                "BSA482_SEPARATE_AUTHORIZED_CODE_EXECUTOR_REQUIRED")
        return {**response, "status": "BSA482_L1_SOURCE_BOUND_TASK_SELECTED",
                "sourceMainSha": git["mainSha"], "decision": plan,
                "historicalSuccessorRecovery": successor,
                "quietHostPreflightRecorded": host_receipt is not None,
                "nextSafeAction": action,
                "reason": action}
    except (OSError, ValueError, TypeError, KeyError, ImportError, governor.GateStop) as exc:
        return {**response, "reason": str(exc)[:160]}


def main(argv: list[str] | None = None) -> int:
    """Finite source-only standalone L1 bootstrap: no BSA400 import.

    Uses pythonw GUI subsystem and durable external outcome receipt; the
    presence of this program is not a scheduler or a model authorization.
    """
    import argparse
    import sys
    from hashlib import sha256
    import tempfile
    p = argparse.ArgumentParser()
    p.add_argument("--once", action="store_true", required=True)
    p.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    p.add_argument("--state-dir", type=Path, default=STATE / "BoslaBSA400")
    args = p.parse_args(argv)
    if os.name != "nt" or Path(sys.executable).name.casefold() != "pythonw.exe":
        raise ValueError("BSA482_GUI_SUBSYSTEM_HEADLESS_REQUIRED")
    result = precycle(root=args.root, state_dir=args.state_dir)
    target_dir = args.state_dir.parent / "BoslaBSA482"
    if target_dir.is_symlink() or args.state_dir.is_symlink():
        raise ValueError("BSA482_UNSAFE_CHECKPOINT_STORAGE")
    target_dir.mkdir(parents=True, exist_ok=True)
    body = {"schemaVersion": 1, "kind": "BSA482_L1_DECISION",
            "result": result,
            "codeWorkerStarted": False, "modelRequests": 0,
            "academicAdmissions": 0, "studentPublicationAuthorized": False}
    raw = json.dumps(body, ensure_ascii=True, sort_keys=True).encode("ascii")
    stamp = sha256(raw).hexdigest()
    fd, temporary = tempfile.mkstemp(prefix=".bsa482-", suffix=".tmp",
                                    dir=str(target_dir))
    try:
        with os.fdopen(fd, "wb") as out:
            out.write(raw)
            out.flush()
            os.fsync(out.fileno())
        if (target_dir / "last.json").is_symlink():
            raise ValueError("BSA482_UNSAFE_EXISTING_CHECKPOINT")
        os.replace(temporary, target_dir / "last.json")
    finally:
        Path(temporary).unlink(missing_ok=True)
    # The digest is reproducible from the canonical stored JSON.
    return 0 if result["status"] == "BSA482_L1_SOURCE_BOUND_TASK_SELECTED" else 3


if __name__ == "__main__":
    raise SystemExit(main())
