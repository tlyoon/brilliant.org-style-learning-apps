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


def precycle(*, root: Path, state_dir: Path) -> dict:
    """Existing pythonw BSA449 calls this BEFORE importing BSA400.

    On a blocked/absent receipt, leave L2 runnable. This is an independent
    bootstrap decision, never a synthetic process start or self-approval.
    """
    response = {"status": "BSA482_L1_NO_VERIFIED_DISPATCH",
                "newCodeWorkerStarted": False, "codexInvoked": False,
                "academicAdmissions": 0, "studentPublicationAuthorized": False}
    try:
        git = governor.git_reconcile(root, fetch=False)
        if (git.get("localSha") != git.get("mainSha") or
                git.get("branch") not in ("main", "")):
            return {**response, "reason": "BSA482_SOURCE_NOT_CURRENT"}
        source = state_dir / "last-completed.json"
        if not source.is_file():
            return {**response, "reason": "BSA482_NO_PREDECESSOR_EVIDENCE"}
        report = _read(source)
        if report.get("currentMainSha") != git["mainSha"]:
            return {**response, "reason": "BSA482_STALE_PREDECESSOR_MAIN"}
        project = governor.validate_project_policy(root)
        owner = _read(root / "docs" / "bosla_bsa400_owner_authorization.json")
        # An old read-only L2 lease is never fresh model authorization.
        attestation = {
            "contractVerificationMode": report.get("contractVerificationMode"),
            "remoteFreshnessVerifiedThisCycle": False}
        plan = select(root=root, state_dir=state_dir, report=report,
                      current_main_sha=git["mainSha"], project_policy=project,
                      owner_scope=owner, master_attestation=attestation)
        return {**response, "status": "BSA482_L1_SOURCE_BOUND_TASK_SELECTED",
                "sourceMainSha": git["mainSha"],
                "decision": plan,
                "reason": "BSA482_SEPARATE_AUTHORIZED_CODE_EXECUTOR_REQUIRED"}
    except (OSError, ValueError, TypeError, KeyError) as exc:
        return {**response, "reason": str(exc)[:160]}
