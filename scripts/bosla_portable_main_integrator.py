"""BSA396: protected, exact-head GitHub main PR integration and readback.

Normal execution may call merge_verified_pr after portable bootstrap.
No blind PR merges, force-push, public course publication, or pending-CI bypass.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import subprocess

from scripts import bosla_portable_development_governor as g
from app_generator.runtime.bsa449_headless_launch import no_console_subprocess_kwargs


def get_pr(root: Path, number: int) -> dict:
    out = g._gh_json(root, ["pr", "view", str(number), "--repo", g.REPO, "--json",
                            "number,state,isDraft,headRefOid,headRefName,baseRefOid,"
                            "baseRefName,mergeStateStatus,reviewDecision"])
    if not isinstance(out, dict) or out.get("number") != number:
        raise g.GateStop("BSA396_PR_IDENTITY_UNVERIFIED")
    return out


def verify_protected_main(root: Path) -> dict:
    details = g._gh_json(root, ["api", "repos/" + g.REPO + "/branches/main/protection"])
    required = details.get("required_status_checks") or {}
    checks = required.get("contexts") or []
    if ("validate" not in checks
            or (details.get("enforce_admins") or {}).get("enabled") is not True
            or (details.get("allow_force_pushes") or {}).get("enabled") is not False):
        raise g.GateStop("BSA396_PROTECTED_MAIN_POLICY_UNVERIFIED")
    return {"status": "BSA396_MAIN_PROTECTION_VERIFIED", "contexts": checks}


def exact_hosted_ci(root: Path, branch: str, sha: str) -> dict:
    """Require LATEST successful exact-SHA runs of the actual validation workflow.

    BSA422: the old 'any completed success per event' logic could accept an
    older green CI even after a newer failed, canceled, or pending rerun of the
    same SHA. Never treat superseded CI as authorization to sign or merge.
    This query is read-only; do not force a CI rerun, alter source branches, or
    create a second PR just to bypass a pending check.
    """
    if (not isinstance(sha, str) or not g.SHA40.fullmatch(sha)
            or not isinstance(branch, str) or not branch or len(branch) > 180):
        raise g.GateStop("BSA396_HOSTED_CI_LIST_UNVERIFIED")
    runs = g._gh_json(root, ["run", "list", "--repo", g.REPO,
                             "--workflow", "validate.yml", "--branch", branch,
                             "--limit", "100", "--json",
                             "databaseId,workflowName,headSha,event,status,conclusion"])
    if not isinstance(runs, list):
        raise g.GateStop("BSA396_HOSTED_CI_LIST_UNVERIFIED")
    latest = {}
    for run in runs:
        if not isinstance(run, dict) or run.get("headSha") != sha:
            continue
        event = run.get("event")
        if event not in ("push", "pull_request"):
            continue
        number = run.get("databaseId")
        if (run.get("workflowName") != "Validate repository"
                or not isinstance(number, int) or isinstance(number, bool)
                or number <= 0):
            raise g.GateStop("BSA422_CI_WORKFLOW_OR_RUN_ID_UNVERIFIED")
        previous = latest.get(event)
        if previous is None or number > previous["databaseId"]:
            latest[event] = run
        elif number == previous["databaseId"] and run != previous:
            raise g.GateStop("BSA422_CONFLICTING_SAME_CI_RUN_RECORD")
    if (set(latest) != {"push", "pull_request"}
            or any(run.get("status") != "completed"
                   or run.get("conclusion") != "success"
                   for run in latest.values())):
        raise g.GateStop("BSA396_EXACT_HEAD_PUSH_AND_PR_CI_REQUIRED")
    return {"status": "BSA396_EXACT_TWO_CI_GREEN", "commit": sha,
            "events": sorted(latest),
            "runIds": {event: latest[event]["databaseId"]
                       for event in sorted(latest)},
            "workflow": "validate.yml"}


# Never accept a caller-supplied 'approved=True' for sensitive changes.
# The separately authenticated existing owner-exact code receipt is stored
# only in the verified BSA400 owner state, not in an arbitrary worktree.
OWNER_EXACT_STATE = (Path(os.environ.get(
    "LOCALAPPDATA", str(Path.home() / "AppData" / "Local")))
    / "Microvid" / "BoslaBSA400")


def _reverify_genuine_owner_exact(
        root: Path, number: int, head: str, main: str,
        pr: dict, owner_state: Path) -> dict:
    from scripts import bosla_bsa456_owner_delegated_core_review as owner456

    if (not isinstance(owner_state, Path) or owner_state.is_symlink()
            or not owner_state.is_dir()
            or owner_state.resolve() != OWNER_EXACT_STATE.resolve()):
        raise g.GateStop("BSA466_OWNER_EXACT_STATE_NOT_AUTHENTICATED")
    fresh = g._gh_json(root, [
        "pr", "view", str(number), "--repo", g.REPO, "--json",
        "number,state,isDraft,headRefOid,headRefName,baseRefOid,"
        "baseRefName,mergeStateStatus,reviewDecision,author,createdAt"])
    fields = ("number", "state", "isDraft", "headRefOid", "headRefName",
              "baseRefOid", "baseRefName", "mergeStateStatus",
              "reviewDecision")
    if (not isinstance(fresh, dict)
            or any(fresh.get(k) != pr.get(k) for k in fields)
            or fresh.get("headRefOid") != head
            or fresh.get("baseRefOid") != main):
        raise g.GateStop("BSA466_OWNER_EXACT_CURRENT_PR_IDENTITY_CHANGED")
    try:
        proof = owner456.owner_exact(
            root=root, state=owner_state, pr=fresh, main_sha=main)
    except (owner456.AuthorizationHold, OSError, ValueError, TypeError) as exc:
        raise g.GateStop(
            "BSA466_GENUINE_OWNER_EXACT_HEAD_AUTHORIZATION_MISSING") from exc
    if (proof.get("authorizationMode") !=
            "BSA456_EXPLICIT_OWNER_EXACT_HEAD_DUAL_CI"
            or proof.get("ownerLogin") != "tlyoon"
            or proof.get("humanReviewClaimed") is not False
            or not isinstance(proof.get("ownerReceiptPath"), str)):
        raise g.GateStop("BSA466_INVALID_OWNER_EXACT_ROUTE")
    return proof


def premerge_review(root: Path, number: int, expected_sha: str, *,
                    owner_exact_state: Path | None = None) -> dict:
    if not g.SHA40.fullmatch(expected_sha):
        raise g.GateStop("BSA396_EXPECTED_PR_SHA_REQUIRED")
    g.validate_project_policy(root)
    git = g.git_reconcile(root)
    verify_protected_main(root)
    pr = get_pr(root, number)
    if (pr.get("state") != "OPEN" or pr.get("isDraft") is True
            or pr.get("headRefOid") != expected_sha
            or pr.get("baseRefName") != "main"
            or pr.get("baseRefOid") != git["mainSha"]
            or pr.get("mergeStateStatus") != "CLEAN"):
        raise g.GateStop("BSA396_PR_NOT_REVIEWED_READY_AT_EXACT_MAIN_BASE")
    if pr.get("reviewDecision") == "CHANGES_REQUESTED":
        raise g.GateStop("BSA396_REQUIRED_PR_APPROVAL_MISSING")
    owner_exact = None
    # A BSA456 owner route MUST be verified at BOTH boundaries even when
    # GitHub's reviewDecision is blank. A past owner check cannot silently
    # become stale between the first premerge and the actual merge Send.
    if owner_exact_state is not None:
        owner_exact = _reverify_genuine_owner_exact(
            root, number, expected_sha, git["mainSha"], pr,
            owner_exact_state)
    elif pr.get("reviewDecision") == "REVIEW_REQUIRED":
        raise g.GateStop("BSA396_REQUIRED_PR_APPROVAL_MISSING")
    ci = exact_hosted_ci(root, pr["headRefName"], expected_sha)
    return {"status": "BSA396_GUARDED_MAIN_MERGE_ELIGIBLE", "pr": number,
            "headSha": expected_sha, "mainBefore": git["mainSha"], "ci": ci,
            "ownerExactCodeAuthorizationReverified": owner_exact is not None}


def confirm_merged(root: Path, number: int, head_sha: str, old_main: str) -> dict:
    view = get_pr(root, number)
    if view.get("state") != "MERGED":
        raise g.GateStop("BSA396_PR_MERGE_NOT_CONFIRMED")
    new_main = g.git_reconcile(root)["mainSha"]
    if old_main == new_main:
        raise g.GateStop("BSA396_MAIN_HEAD_DID_NOT_ADVANCE")
    g._call(["git", "fetch", "--no-tags", "origin", "main"], cwd=root, timeout=180)
    fetched = g._call(["git", "rev-parse", "FETCH_HEAD"], cwd=root)
    if fetched != new_main:
        raise g.GateStop("BSA396_UNSTABLE_MAIN_READBACK")
    # An exact merged feature HEAD must be reachable from the updated main.
    result = subprocess.run(["git", "merge-base", "--is-ancestor", head_sha, fetched],
                            cwd=root, capture_output=True, text=True, timeout=30,
                            check=False,
                            **no_console_subprocess_kwargs())
    if result.returncode != 0:
        raise g.GateStop("BSA396_MERGED_SOURCE_ANCESTRY_NOT_VERIFIED")
    return {"status": "BSA396_PROTECTED_MAIN_INTEGRATION_VERIFIED",
            "pr": number, "mergedHeadSha": head_sha,
            "mainBefore": old_main, "mainAfter": new_main,
            "codeIntegrated": True, "coursePublicationAuthorized": False}


def merge_verified_pr(root: Path, number: int, expected_sha: str, *,
                      execute: bool = False,
                      owner_exact_state: Path | None = None) -> dict:
    proof = premerge_review(
        root, number, expected_sha, owner_exact_state=owner_exact_state)
    if not execute:
        return {**proof, "merged": False,
                "nextAction": "REVIEW_AND_EXECUTE_AUTHORIZED_MERGE"}
    try:
        g._call(["gh", "pr", "merge", str(number), "--repo", g.REPO,
                 "--merge", "--match-head-commit", expected_sha], cwd=root,
                timeout=120)
    except g.GateStop:
        # Never replay an ambiguous mutation; reconcile authoritative outcome.
        p = get_pr(root, number)
        if p.get("state") != "MERGED":
            raise g.GateStop("BSA396_MERGE_OUTCOME_UNCERTAIN_RECONCILE_MANUALLY")
    return confirm_merged(root, number, expected_sha, proof["mainBefore"])


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--pr", required=True, type=int)
    p.add_argument("--head", required=True)
    p.add_argument("--master", type=Path, required=True)
    p.add_argument("--live-sha", required=True)
    p.add_argument("--live-revision", required=True)
    p.add_argument("--execute", action="store_true")
    a = p.parse_args(argv)
    try:
        # Main mutation is impossible without the same fresh-session contract,
        # Git/source and complete PR inventory gate as ordinary code authoring.
        g.bootstrap(g.ROOT, a.master, live_sha=a.live_sha,
                    live_revision=a.live_revision)
        out = merge_verified_pr(g.ROOT, a.pr, a.head, execute=a.execute)
        print(json.dumps(out, sort_keys=True))
        return 0
    except g.GateStop as exc:
        print(json.dumps({"status":"BSA396_MAIN_MERGE_BLOCKED","errorCode":exc.code,
                          "codeIntegrated":False}, sort_keys=True))
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
