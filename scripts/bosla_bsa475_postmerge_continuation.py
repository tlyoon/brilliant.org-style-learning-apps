"""BSA475: post-merge autonomous continuation for the EXISTING BSA449/BSA400 tick.

The normal pythonw scheduler must not stall forever after another authorized
actor merges protected main. Reuse BSA443's no-console, clean-idle checkout
refresh, with a durable pre-effect intent and exact GitHub/main readback.
Source synchronization never grants technical review, science, Codex or release
permission. Branch updating is restricted to already-owned, conflict-free PRs.
"""
from __future__ import annotations

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re

from scripts import bosla_portable_development_governor as gov
from scripts import bosla_portable_main_integrator as integrator
from scripts import bosla_bsa443_reviewed_integration_broker as legacy
import tempfile

REPO = "tlyoon/brilliant.org-style-learning-apps"
HEX = re.compile(r"[a-f0-9]{40}\Z")
STATE = Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData/Local"))) / "Microvid" / "BoslaBSA475"
PR_PRIORITY = (314, 315)
NO_EFFECT = frozenset((
    "BSA475_CURRENT_SOURCE_READY",
    "BSA475_PR_CONFLICT_ISOLATED",
    "BSA475_PR_PENDING_CI",
    "BSA475_PR_UPDATE_NOT_ELIGIBLE",
    "BSA475_REFRESH_ALREADY_RECONCILED",
))


class ContinuationHold(RuntimeError):
    """A real guarded hold. Do not turn it into empty-queue progress."""


def _utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def _check_sha(value: object) -> str:
    if type(value) is not str or HEX.fullmatch(value) is None:
        raise ContinuationHold("BSA475_INVALID_SOURCE_SHA")
    return value


def _safe_state(root: Path, state: Path) -> None:
    if (not root.is_dir() or root.is_symlink()
            or state.is_symlink() or root.resolve() == state.resolve()
            or root.resolve() in state.resolve().parents):
        raise ContinuationHold("BSA475_UNSAFE_SOURCE_OR_STATE_PATH")
    state.mkdir(parents=True, exist_ok=True)


def _read_intent(path: Path) -> dict:
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 10000:
        raise ContinuationHold("BSA475_UNTRUSTED_PRIOR_INTENT")
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError) as exc:
        raise ContinuationHold("BSA475_PRIOR_INTENT_UNREADABLE") from exc
    if type(value) is not dict or value.get("status") != "INTENT_BEFORE_EFFECT":
        raise ContinuationHold("BSA475_PRIOR_INTENT_TAMPERED")
    return value


def _write_once(path: Path, intent: dict) -> bool:
    """Exclusive create; if a prior effect is uncertain, never replay it."""
    if path.is_symlink() or path.parent.is_symlink():
        raise ContinuationHold("BSA475_UNSAFE_INTENT_PATH")
    try:
        with path.open("x", encoding="utf-8") as stream:
            json.dump(intent, stream, ensure_ascii=True, sort_keys=True)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        return True
    except FileExistsError:
        if _read_intent(path) != intent:
            raise ContinuationHold("BSA475_CONFLICTING_PRIOR_EFFECT")
        return False


def _atomic_local_json(path: Path, body: dict) -> None:
    """Write a bounded receipt without importing the stale BSA400 controller."""
    if path.is_symlink() or path.parent.is_symlink():
        raise ContinuationHold("BSA475_UNSAFE_CHECKPOINT_PATH")
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(prefix=".bsa475-", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(body, stream, sort_keys=True, ensure_ascii=True)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp, path)
    finally:
        Path(temp).unlink(missing_ok=True)


def _checkpoint(state: Path, result: dict) -> dict:
    record = {
        **result, "recordedUtc": _utc(), "project": REPO,
        "newAcademicAdmissions": 0, "studentPublicationAuthorized": False,
        "newScheduledTasks": 0, "codexInvoked": False,
        "newProviderCalls": 0, "creativeWorkerStarted": False,
    }
    _atomic_local_json(state / "last.json", record)
    return record


def _refresh(root: Path, state: Path, git: dict) -> dict:
    before = _check_sha(git["localSha"])
    after = _check_sha(git["mainSha"])
    if git["branch"] not in ("", "main") or before == after:
        raise ContinuationHold("BSA475_WRONG_CHECKOUT_FOR_REFRESH")
    intent = {
        "schemaVersion": 1, "status": "INTENT_BEFORE_EFFECT",
        "project": REPO, "operation": "PROTECTED_MAIN_CLEAN_IDLE_REFRESH",
        "before": before, "after": after, "scienceAdmissions": 0,
        "publicationAuthorized": False, "force": False,
    }
    path = state / ("refresh-" + before + "-" + after + ".intent.json")
    if path.exists():
        if _read_intent(path) != intent:
            raise ContinuationHold("BSA475_PRIOR_REFRESH_INTENT_CHANGED")
        # A crash between the checkout and receipt is reconciled from source.
        if gov.git_reconcile(root, fetch=False)["localSha"] != after:
            raise ContinuationHold("BSA475_PRIOR_REFRESH_UNCERTAIN_NO_REPLAY")
        return _checkpoint(state, {
            "status": "BSA475_REFRESH_ALREADY_RECONCILED",
            "localBefore": before, "protectedMain": after,
            "effectRepeated": False, "sourceNowCurrent": True,
        })
    legacy._worker_inventory()
    # Do not move backward or across an unrelated history after an external merge.
    gov._call(["git", "fetch", "--no-tags", "origin", "main"],
              cwd=root, timeout=180)
    if gov._call(["git", "rev-parse", "FETCH_HEAD"], cwd=root) != after:
        raise ContinuationHold("BSA475_MAIN_MOVED_BEFORE_REFRESH")
    gov._call(["git", "merge-base", "--is-ancestor", before, after],
              cwd=root, timeout=35)
    if not _write_once(path, intent):
        raise ContinuationHold("BSA475_PRIOR_INTENT_NO_REPLAY")
    # The existing reviewed BSA443 guard rechecks dirty trees, workers and SHA.
    legacy._refresh(root, before, after)
    verified = gov.git_reconcile(root, fetch=False)
    if verified["localSha"] != after or verified["mainSha"] != after:
        raise ContinuationHold("BSA475_REFRESH_OUTCOME_UNKNOWN_NO_REPLAY")
    return _checkpoint(state, {
        "status": "BSA475_PROTECTED_MAIN_REFRESHED",
        "localBefore": before, "protectedMain": after,
        "sourceNowCurrent": True, "skipStaleControllerThisCycle": True,
    })


def _candidate_prs(root: Path) -> list[int]:
    """Discover future PRs, not only the historical #314/#315 pair.

    Existing GitHub-paginated audit supplies a reviewed, bounded source.
    Legacy and non-main PRs are not silently retargeted or mutated.
    """
    inventory = gov.audit_open_prs(root)
    if type(inventory) is not list or len(inventory) > 150:
        raise ContinuationHold("BSA475_PR_AUDIT_UNBOUNDED")
    numbers = []
    for row in inventory:
        if type(row) is not dict or type(row.get("number")) is not int:
            raise ContinuationHold("BSA475_UNTRUSTED_OPEN_PR_ROW")
        if (row["number"] >= 314 and row.get("baseBranch") == "main"
                and row.get("draft") is False):
            numbers.append(row["number"])
    if len(set(numbers)) != len(numbers):
        raise ContinuationHold("BSA475_DUPLICATE_PR_IN_SOURCE_ROSTER")
    ordered = [number for number in PR_PRIORITY if number in numbers]
    ordered += sorted((n for n in numbers if n not in PR_PRIORITY), reverse=True)
    if len(ordered) > 32:
        raise ContinuationHold("BSA475_TOO_MANY_CURRENT_PR_CANDIDATES")
    return ordered


def _pr_audit(root: Path, state: Path, main: str) -> dict:
    """Only safe, bounded PR-source synchronization; never a protected merge."""
    held = []
    for number in _candidate_prs(root):
        data = gov._gh_json(root, ["api", f"repos/{REPO}/pulls/{number}"])
        if type(data) is not dict or data.get("number") != number:
            raise ContinuationHold("BSA475_PR_SOURCE_RESPONSE_UNVERIFIED")
        if data.get("state") != "open" or data.get("draft") is True:
            continue
        head = data.get("head") or {}
        base = data.get("base") or {}
        if type(head) is not dict or type(base) is not dict:
            raise ContinuationHold("BSA475_INVALID_PR_HEAD_OR_BASE_OBJECT")
        sha = _check_sha(head.get("sha"))
        owner_repo = head.get("repo") or {}
        author = data.get("user") or {}
        if type(owner_repo) is not dict or type(author) is not dict:
            raise ContinuationHold("BSA475_INVALID_PR_OWNER_OBJECT")
        if (base.get("ref") != "main"
                or owner_repo.get("full_name") != REPO
                or author.get("login") != "tlyoon"):
            held.append({"pr": number, "head": sha,
                         "reason": "FOREIGN_OR_WRONG_BASE"})
            continue
        # GitHub may retain the original PR base SHA after main advances.
        # Permit only a source-controlled GitHub "behind" update with CAS;
        # all other stale-base outcomes require independent source repair.
        merge_state = data.get("mergeable_state")
        if base.get("sha") != main and merge_state != "behind":
            held.append({"pr": number, "head": sha,
                         "reason": "STALE_BASE_" + str(merge_state)})
            continue
        if merge_state in ("dirty", "blocked", "unknown", "unstable", None):
            held.append({"pr": number, "head": sha,
                         "reason": str(merge_state)})
            continue
        if merge_state != "behind":
            continue
        legacy._worker_inventory()
        intent = {
            "schemaVersion": 1, "status": "INTENT_BEFORE_EFFECT",
            "project": REPO, "operation": "GITHUB_PR_UPDATE_BRANCH",
            "pr": number, "head": sha, "main": main, "force": False,
            "scienceAdmissions": 0, "publicationAuthorized": False,
        }
        path = state / (f"update-pr-{number}-" + sha + "-" + main + ".intent.json")
        if not _write_once(path, intent):
            # Even if GitHub reported a transient error, do not repeat a PUT.
            return _checkpoint(state, {
                "status": "BSA475_PR_UPDATE_NOT_ELIGIBLE",
                "pr": number, "head": sha, "reason": "PRIOR_INTENT_NO_REPLAY",
                "nextSafeAction": "RECONCILE_ORIGINAL_GITHUB_EFFECT",
            })
        try:
            reply = gov._gh_json(root, [
                "api", "--method", "PUT",
                f"repos/{REPO}/pulls/{number}/update-branch",
                "-f", "expected_head_sha=" + sha,
            ])
            if (type(reply) is not dict
                    or reply.get("message") != "Updating pull request branch"):
                raise ContinuationHold("BSA475_UPDATE_BRANCH_RESPONSE_UNVERIFIED")
        except (gov.GateStop, OSError, ValueError, ContinuationHold) as exc:
            # The remote call might have succeeded before transport failed.
            raise ContinuationHold("BSA475_PR_UPDATE_OUTCOME_UNCERTAIN_NO_REPLAY") from exc
        return _checkpoint(state, {
            "status": "BSA475_PR_BRANCH_UPDATE_SUBMITTED",
            "pr": number, "oldHead": sha, "protectedMain": main,
            "ciRevalidationRequired": True,
            "nextSafeAction": "READ_NEW_HEAD_AND_WAIT_FRESH_CI",
        })
    return _checkpoint(state, {
        "status": ("BSA475_PR_CONFLICTS_ISOLATED" if held
                   else "BSA475_CURRENT_SOURCE_READY"),
        "protectedMain": main, "sourceNowCurrent": True,
        "heldPRs": held,
        "nextSafeAction": "CONTINUE_REVIEWED_BSA400_AND_SAFE_WORK",
    })


def precycle(*, root: Path, state: Path = STATE) -> dict:
    """Called *before* BSA400 imports its controller on each existing pythonw tick."""
    _safe_state(root, state)
    with legacy._singleflight(state):
        try:
            gov.validate_project_policy(root)
            integrator.verify_protected_main(root)
            git = gov.git_reconcile(root, fetch=False)
            _check_sha(git["mainSha"])
            _check_sha(git["localSha"])
            if git["localSha"] != git["mainSha"]:
                return _refresh(root, state, git)
            return _pr_audit(root, state, git["mainSha"])
        except (ContinuationHold, gov.GateStop, legacy.IntegrationHold,
                OSError, ValueError, TypeError) as exc:
            return _checkpoint(state, {
                "status": "BSA475_RECOVERY_HELD_NO_UNSAFE_RETRY",
                "errorCode": getattr(exc, "code", str(exc))[:200],
                "nextSafeAction": "INDEPENDENT_READBACK_AND_OTHER_SAFE_LANE",
            })
