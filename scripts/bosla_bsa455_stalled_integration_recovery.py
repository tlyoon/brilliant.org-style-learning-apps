"""BSA455: bounded, audit-safe recovery of cancelled exact-head push CI.

Only BSA444, after proving the existing peer/owner-delegated scope, may call
recover_cancelled_push_ci_once. CI retry is NOT code-merge authorization, a
scientific review, an academic signature or a promise of a successful run.
"""
from __future__ import annotations

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import subprocess

from scripts import bosla_portable_development_governor as g

REPO = "tlyoon/brilliant.org-style-learning-apps"
SHA40 = re.compile(r"[a-f0-9]{40}\Z")
MAX_RUNS = 100


def precheck_hold(pr: dict, main_sha: str) -> str | None:
    """Return explicit reason for each unmergeable PR, not a silent skip."""
    if not isinstance(pr, dict):
        return "BSA455_UNTRUSTED_PR_RECORD"
    if pr.get("baseRefName") != "main":
        return "BSA455_STACKED_PR_AWAITING_REVIEWED_BASE"
    if pr.get("baseRefOid") != main_sha:
        return "BSA455_STALE_BASE_REQUIRES_REVALIDATED_REBASE"
    if pr.get("isDraft") is True:
        return "BSA455_DRAFT_NOT_AUTHORIZED_FOR_INTEGRATION"
    if pr.get("isDraft") is not False:
        return "BSA455_UNKNOWN_DRAFT_STATUS"
    status = pr.get("mergeStateStatus")
    if status == "CLEAN":
        return None
    if status == "BLOCKED":
        return "BSA455_REQUIRED_CHECK_OR_REVIEW_BLOCKED"
    if status == "DIRTY":
        return "BSA455_MERGE_CONFLICT_REQUIRES_ISOLATED_REPAIR"
    if status in ("BEHIND", "UNSTABLE"):
        return "BSA455_HEAD_OR_CI_NOT_READY"
    return "BSA455_UNKNOWN_GITHUB_MERGE_STATE"


def _intention_path(state: Path, pr: dict) -> Path:
    return state / ("bsa455-ci-retry-%d-%s.json" %
                    (pr["number"], pr["headRefOid"]))


def _new_intent_create_only(path: Path, body: dict) -> bool:
    """O_EXCL and fsync ensure an uncertain send can never be replayed."""
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = (json.dumps(body, sort_keys=True, separators=(",", ":")) + "\n").encode()
    try:
        fd = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        return False
    with os.fdopen(fd, "wb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    return True


def _candidate_cancelled_run(root: Path, pr: dict) -> tuple[int | None, str]:
    """Find latest exact-head push validation; never use unrelated CI."""
    head = pr["headRefOid"]
    # GitHub can attach a newer required check to a different branch
    # containing the same immutable commit. Authenticate repository+SHA,
    # not a mutable alias of head_branch.
    response = g._gh_json(
        root, ["api", f"repos/{REPO}/actions/runs?head_sha={head}&event=push&per_page=100",
               "--jq", "{workflow_runs:[.workflow_runs[] | {id,head_sha,head_branch,head_repository:.head_repository.full_name,event,path,status,conclusion,run_attempt,created_at}]}"])
    if not isinstance(response, dict) or not isinstance(response.get("workflow_runs"), list):
        return None, "BSA455_CI_RUN_INVENTORY_INVALID"
    all_runs = response["workflow_runs"]
    if len(all_runs) > MAX_RUNS or any(not isinstance(x, dict) for x in all_runs):
        return None, "BSA455_CI_RUN_INVENTORY_UNBOUNDED"
    matches = [r for r in all_runs
               if r.get("head_sha") == head
               and r.get("head_repository") == REPO
               and r.get("event") == "push"
               and r.get("path", "").endswith("/validate.yml")
               and type(r.get("id")) is int]
    if not matches:
        return None, "BSA455_NO_EXACT_HEAD_PUSH_VALIDATION_RUN"
    latest = max(matches, key=lambda x: (str(x.get("created_at", "")), x["id"]))
    if latest.get("status") != "completed":
        return None, "BSA455_EXACT_HEAD_CI_ALREADY_ACTIVE"
    if latest.get("conclusion") != "cancelled":
        return None, "BSA455_LATEST_CI_NOT_CANCELLED_NO_BLIND_RETRY"
    attempt = latest.get("run_attempt")
    if type(attempt) is not int or not 1 <= attempt <= 2:
        return None, "BSA455_CANCELLED_CI_RETRY_EXHAUSTED"
    return latest["id"], "BSA455_BOUNDED_CANCELLED_CI_RETRY_ELIGIBLE"


def _windowless_rerun(root: Path, run_id: int) -> int:
    """GitHub CLI only, Windows console suppressed; no UI/browser focus."""
    result = subprocess.run(
        ["gh", "run", "rerun", str(run_id), "--repo", REPO, "--failed"],
        cwd=root, timeout=60, check=False, capture_output=True, text=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return result.returncode


def recover_cancelled_push_ci_once(
    *, root: Path, state: Path, pr: dict, main_sha: str,
    approved_code_scope: bool, execute: bool,
) -> dict:
    """One durable retry request per exact PR/head, then only reconciliation.

    The caller must have already run BSA444's scope/review-policy gates.
    A retry never implies authorized merge or successful CI.
    """
    hold = precheck_hold(pr, main_sha)
    if hold != "BSA455_REQUIRED_CHECK_OR_REVIEW_BLOCKED":
        return {"status": "BSA455_CI_RETRY_NOT_APPLICABLE",
                "reason": hold or "BSA455_GITHUB_READY_FOR_STANDARD_MERGE_GATE"}
    if not approved_code_scope or type(pr.get("number")) is not int:
        return {"status": "BSA455_CI_RETRY_HELD",
                "reason": "BSA455_CODE_SCOPE_NOT_INDEPENDENTLY_AUTHORIZED"}
    head = pr.get("headRefOid")
    if not isinstance(head, str) or not SHA40.fullmatch(head):
        return {"status": "BSA455_CI_RETRY_HELD",
                "reason": "BSA455_UNTRUSTED_EXACT_HEAD"}
    path = _intention_path(state, pr)
    if path.exists():
        return {"status": "BSA455_PREVIOUS_SEND_UNCERTAIN_NO_REPLAY",
                "reason": "BSA455_EXACT_HEAD_RETRY_INTENT_ALREADY_EXISTS"}
    run_id, classification = _candidate_cancelled_run(root, pr)
    if run_id is None:
        return {"status": "BSA455_CI_RETRY_HELD", "reason": classification}
    if not execute:
        return {"status": "BSA455_CI_RETRY_ELIGIBLE_READ_ONLY",
                "runId": run_id, "reason": classification}
    # Pin GitHub PR head/base/status immediately before any mutation.
    fresh = g._gh_json(root, ["pr", "view", str(pr["number"]), "--repo", REPO,
                              "--json", "number,headRefOid,baseRefName,baseRefOid,"
                              "isDraft,mergeStateStatus"])
    for name in ("number", "headRefOid", "baseRefName", "baseRefOid",
                 "isDraft", "mergeStateStatus"):
        if not isinstance(fresh, dict) or fresh.get(name) != pr.get(name):
            return {"status": "BSA455_CI_RETRY_HELD",
                    "reason": "BSA455_GITHUB_PR_CHANGED_DURING_RECHECK"}
    intent = {"schemaVersion": 1, "pr": pr["number"], "headSha": head,
              "mainSha": main_sha, "runId": run_id,
              "reason": classification, "requestedUtc": datetime.now(
                  timezone.utc).isoformat(), "newAcademicAdmissions": 0,
              "studentPublicationAuthorized": False}
    if not _new_intent_create_only(path, intent):
        return {"status": "BSA455_PREVIOUS_SEND_UNCERTAIN_NO_REPLAY",
                "reason": "BSA455_CI_RETRY_INTENT_RACE"}
    try:
        exit_code = _windowless_rerun(root, run_id)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"status": "BSA455_CI_RETRY_OUTCOME_UNCERTAIN_NO_REPLAY",
                "reason": type(exc).__name__, "runId": run_id}
    if exit_code:
        return {"status": "BSA455_CI_RETRY_OUTCOME_UNCERTAIN_NO_REPLAY",
                "reason": "BSA455_GITHUB_RETRY_NONZERO", "runId": run_id}
    return {"status": "BSA455_CANCELLED_CI_RERUN_SUBMITTED",
            "runId": run_id, "headSha": head, "newAcademicAdmissions": 0,
            "studentPublicationAuthorized": False}
