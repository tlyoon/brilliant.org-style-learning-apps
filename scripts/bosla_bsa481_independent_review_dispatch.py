"""BSA481: automatically request a genuinely independent technical GitHub reviewer.

This is an EFFECT boundary, not an approval synthesizer. The only external
mutation permitted is a bounded GitHub review REQUEST to an owner-pinned,
write-authorized automation identity which is distinct from the PR author.
BSA444 continues to verify independently submitted exact-head approvals and
CI before any merge. Owner/assistant account is never accepted as its own peer.
"""
from __future__ import annotations
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re

from scripts import bosla_portable_development_governor as g

REPO = "tlyoon/brilliant.org-style-learning-apps"
POLICY = Path("docs/bosla_bsa481_technical_review_service_policy.json")
PIN = Path("docs/bosla_bsa481_technical_review_service_pin.json")
SHA40 = re.compile(r"[a-f0-9]{40}\Z")
REVIEWER = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?(?:\[bot\])?\Z")
NO_REVIEWER = "BSA481_INDEPENDENT_TECHNICAL_REVIEW_AUTOMATION_NOT_PROVISIONED"
READY = "BSA481_AUTHENTIC_INDEPENDENT_TECHNICAL_APPROVAL_AVAILABLE"
REQUESTED = "BSA481_REAL_GITHUB_REVIEW_REQUEST_SUBMITTED"
PENDING = "BSA481_GITHUB_REVIEW_REQUEST_ALREADY_PENDING"


class ReviewHold(ValueError):
    pass


def _load_policy(root: Path) -> dict:
    try:
        raw = g._bytes(root, POLICY, limit=5000)
        pin = g._load_json(root, PIN)
        policy = json.loads(raw)
    except (g.GateStop, OSError, TypeError, ValueError) as exc:
        raise ReviewHold("BSA481_PINNED_REVIEW_POLICY_UNAVAILABLE") from exc
    if (pin != {"schemaVersion": 1, "policyFile": POLICY.as_posix(),
                "sha256": sha256(raw).hexdigest()}
            or not isinstance(policy, dict)
            or policy.get("schemaVersion") != 1
            or policy.get("project") != REPO
            or policy.get("mode") != "genuine-independent-automated-github-review-request-only"
            or policy.get("automaticIndependentReviewRequestsAllowed") is not True
            or policy.get("humanReviewImpersonationAllowed") is not False
            or policy.get("machineCIIsPeerApproval") is not False
            or policy.get("academicSignerAuthorized") is not False
            or policy.get("protectedMergeAuthorizedByThisPolicy") is not False
            or policy.get("newSchedulerAllowed") is not False
            or policy.get("paidReviewApiAllowed") is not False
            or policy.get("reviewerAutomationIdentities") is None
            or not isinstance(policy["reviewerAutomationIdentities"], list)
            or len(policy["reviewerAutomationIdentities"]) > 2):
        raise ReviewHold("BSA481_REVIEW_POLICY_ESCALATION_OR_PIN_CHANGED")
    bots = policy["reviewerAutomationIdentities"]
    if (len(set(bots)) != len(bots)
            or any(not isinstance(bot, str) or not REVIEWER.fullmatch(bot)
                   or bot.casefold() == "tlyoon" for bot in bots)):
        raise ReviewHold("BSA481_REVIEWER_ACTOR_IDENTITY_NOT_TRUSTED")
    return policy


def _atomic_once(path: Path, receipt: dict) -> bool:
    if path.is_symlink() or path.parent.is_symlink():
        raise ReviewHold("BSA481_UNSAFE_REVIEW_INTENT_PATH")
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with path.open("x", encoding="utf8") as f:
            json.dump(receipt, f, indent=2, sort_keys=True, ensure_ascii=True)
            f.write("\n")
            f.flush()
            import os
            os.fsync(f.fileno())
        return True
    except FileExistsError:
        return False


def _exact(pr: dict, main_sha: str) -> tuple[int, str, str]:
    if (not isinstance(pr, dict)
            or type(pr.get("number")) is not int
            or pr["number"] < 1
            or not SHA40.fullmatch(str(pr.get("headRefOid")))
            or not SHA40.fullmatch(str(main_sha))
            or pr.get("baseRefName") != "main"
            or pr.get("baseRefOid") != main_sha
            or pr.get("isDraft") is not False
            or pr.get("mergeStateStatus") not in ("CLEAN", "BLOCKED")):
        raise ReviewHold("BSA481_PR_HEAD_BASE_OR_MERGE_STATE_UNSAFE")
    author = pr.get("author")
    if not isinstance(author, dict) or not REVIEWER.fullmatch(str(author.get("login", ""))):
        raise ReviewHold("BSA481_PR_AUTHOR_NOT_VERIFIED")
    return pr["number"], pr["headRefOid"], author["login"]


def _real_reviews(root: Path, number: int, head: str, author: str,
                  bots: list[str]) -> set[str]:
    data = g._gh_json(root, ["api", f"repos/{REPO}/pulls/{number}/reviews?per_page=100"])
    if not isinstance(data, list) or len(data) > 100:
        raise ReviewHold("BSA481_GITHUB_REVIEW_RECORDS_UNBOUNDED")
    latest = {}
    for item in data:
        if not isinstance(item, dict) or not isinstance(item.get("user"), dict):
            raise ReviewHold("BSA481_UNTRUSTED_REVIEW_RECORD")
        who = item["user"].get("login")
        state = item.get("state")
        if (not isinstance(who, str) or not REVIEWER.fullmatch(who)
                or state not in {"APPROVED", "COMMENTED", "CHANGES_REQUESTED",
                                 "DISMISSED", "PENDING"}):
            raise ReviewHold("BSA481_BAD_REVIEW_RECORD")
        if who not in latest or str(item.get("submitted_at") or "") >= str(
                latest[who].get("submitted_at") or ""):
            latest[who] = item
    if any(x.get("state") == "CHANGES_REQUESTED" for x in latest.values()):
        raise ReviewHold("BSA481_UNRESOLVED_GITHUB_CHANGE_REQUEST")
    approved = set()
    for bot in bots:
        row = latest.get(bot)
        if row is None or bot == author or row.get("state") != "APPROVED":
            continue
        if row.get("commit_id") != head:
            continue
        permission = g._gh_json(
            root, ["api", f"repos/{REPO}/collaborators/{bot}/permission"])
        if isinstance(permission, dict) and permission.get("permission") in (
                "write", "maintain", "admin"):
            approved.add(bot)
    return approved


def reconcile(*, root: Path, state: Path, pr: dict, main_sha: str,
              execute: bool = False) -> dict:
    """Normal BSA444 path: request real external bot review at most once.

    On failure, no approval or merge is claimed; production source is never
    changed and neither GitHub Actions checks nor this function constitute
    independent GitHub review.
    """
    number, head, author = _exact(pr, main_sha)
    policy = _load_policy(root)
    bots = policy["reviewerAutomationIdentities"]
    base = {"pr": number, "headSha": head, "mainSha": main_sha,
            "technicalReviewRequestOnly": True, "modelCalls": 0,
            "newAcademicAdmissions": 0, "publicationAuthorized": False,
            "automaticProtectedMerge": False, "selfReview": False}
    if not bots:
        return {**base, "status": NO_REVIEWER, "trustedBotCount": 0,
                "nextAction": "INSTALL_AND_OWNER_PIN_GENUINE_INDEPENDENT_AUTOMATED_GITHUB_REVIEWER"}
    if author in bots:
        raise ReviewHold("BSA481_PR_AUTHOR_CANNOT_BE_TRUSTED_REVIEWER")
    actual = _real_reviews(root, number, head, author, bots)
    if len(actual) == len(bots):
        # BSA444 must AGAIN independently inspect the GitHub review decision.
        return {**base, "status": READY, "reviewerActors": sorted(actual),
                "nextAction": "BSA444_INDEPENDENT_CURRENT_HEAD_APPROVAL_AND_CI_REVALIDATION"}
    remaining = [bot for bot in bots if bot not in actual]
    # Always verify GitHub write permission before requesting a reviewer.
    for bot in remaining:
        perm = g._gh_json(root, ["api",
             f"repos/{REPO}/collaborators/{bot}/permission"])
        if not isinstance(perm, dict) or perm.get("permission") not in (
                "write", "maintain", "admin"):
            raise ReviewHold("BSA481_UNAUTHORIZED_REVIEWER_AUTOMATION_IDENTITY")
    request_id = f"bsa481-request-{number}-{head}-{main_sha}.json"
    file = state / request_id
    if file.is_file():
        # A completed, repeated request is observed, never sent again.
        return {**base, "status": PENDING, "reviewerActors": remaining,
                "intent": str(file), "newReviewRequests": 0}
    if not execute:
        return {**base, "status": "BSA481_REVIEW_REQUEST_ELIGIBLE_NOT_SENT",
                "reviewerActors": remaining, "newReviewRequests": 0}
    intent = {**base, "status": "BSA481_PRE_GITHUB_REVIEW_REQUEST_NO_REPLAY",
              "reviewerActors": remaining,
              "createdUtc": datetime.now(timezone.utc).isoformat()}
    if not _atomic_once(file, intent):
        return {**base, "status": PENDING, "newReviewRequests": 0}
    # GitHub API effect is one bounded mutation; no uncertain retry.
    try:
        args = ["api", "--method", "POST",
                f"repos/{REPO}/pulls/{number}/requested_reviewers"]
        for bot in remaining:
            args.extend(["-f", "reviewers[]=" + bot])
        response = g._gh_json(root, args)
    except (g.GateStop, OSError, ValueError, TypeError):
        return {**base, "status": "BSA481_REVIEW_REQUEST_UNCERTAIN_NO_REPLAY",
                "intent": str(file), "newReviewRequests": 1}
    reviewers = response.get("requested_reviewers") if isinstance(response, dict) else None
    returned = {x.get("login") for x in reviewers if isinstance(x, dict)} if isinstance(reviewers, list) else set()
    if not set(remaining).issubset(returned):
        return {**base, "status": "BSA481_REVIEW_REQUEST_UNCERTAIN_NO_REPLAY",
                "intent": str(file), "newReviewRequests": 1}
    return {**base, "status": REQUESTED, "reviewerActors": remaining,
            "intent": str(file), "newReviewRequests": 1}
