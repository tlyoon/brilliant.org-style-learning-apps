"""BSA443: narrowly owner-authorized protected-code integration on BSA400.

NOT a generic permission to merge PRs or execute model output. Only exact
pre-approved review manifests/SHAs, protected GitHub main, both exact-head
hosted CI events, historical registry, zero competing workers and guarded
readback can produce a merge. Source science and publication remain separate.
"""
from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess

from scripts import bosla_portable_development_governor as gov
from scripts import bosla_portable_main_integrator as integrator
from app_generator.runtime.bsa449_headless_launch import no_console_subprocess_kwargs

POLICY = Path("docs/bosla_bsa443_reviewed_integration_authorization.json")
PIN = Path("docs/bosla_bsa443_reviewed_integration_pin.json")
SHA40 = re.compile(r"[0-9a-f]{40}\Z")
ALLOWED_PROJECT = "tlyoon/brilliant.org-style-learning-apps"
STATUS_FILE = "bsa443-integration-last.json"
INTENT_PREFIX = "bsa443-merge-intent-"


class IntegrationHold(RuntimeError):
    pass


def _read_owner_policy(root: Path) -> dict:
    pin = gov._load_json(root, PIN)
    blob = gov._bytes(root, POLICY, limit=16000)
    if (pin.get("schemaVersion") != 1
            or pin.get("policyFile") != POLICY.as_posix()
            or pin.get("sha256") != sha256(blob).hexdigest()):
        raise IntegrationHold("BSA443_OWNER_POLICY_SHA_PIN_MISMATCH")
    value = json.loads(blob)
    requirements = {
        "schemaVersion": 1, "project": ALLOWED_PROJECT,
        "ownerDirectiveDate": "2026-12-10",
        "scope": "existing-bsa400-reviewed-technical-code-pr-integration-only",
        "mode": "explicit-exact-pr-standing-authorization",
        "automaticReviewedCodeMergeAuthorized": True,
        "genericUnreviewedModelCodeMergeAuthorized": False,
        "unreviewedModelCodeMayBeExecuted": False,
        "scientificHmacAdmissionAuthorized": False,
        "studentCoursePublicationAuthorized": False,
        "newScheduledTasksAuthorized": False,
        "codexAllowed": False, "paidModelApiCallsAllowed": False,
        "forcePushAllowed": False, "requireActualProtectedMain": True,
        "requireExactHeadPushAndPullRequestCI": True,
        "requireIndependentHostedCodeVerification": True,
        "requireRegisteredExecutableRecoveryAndNegativeTests": True,
        "requireCleanIdleSourceWorktreeAndNoOtherWorkers": True,
        "requireNoAmbiguousMergeReplay": True,
        "requireGuardedMainReadbackAndOriginalSourceContinuity": True,
        "maxMergesPerScheduledRun": 1,
    }
    if any(value.get(k) != v for k, v in requirements.items()):
        raise IntegrationHold("BSA443_OWNER_SCOPED_INTEGRATION_NOT_AUTHORIZED")
    approved = value.get("exactReviewedPullRequests")
    if (not isinstance(approved, list) or len(approved) != 2
            or [p.get("number") for p in approved
                if isinstance(p, dict)] != [288, 289]):
        raise IntegrationHold("BSA443_APPROVED_PR_SEQUENCE_TAMPERED")
    for pr in approved:
        paths = pr.get("allowedPaths")
        if (not SHA40.fullmatch(str(pr.get("headSha", "")))
                or not isinstance(paths, list) or len(paths) < 3
                or paths != sorted(set(paths))
                or not all(isinstance(p, str) and not p.startswith(".github/")
                           and not p.startswith("docs/bosla_bsa443")
                           for p in paths)):
            raise IntegrationHold("BSA443_APPROVED_PR_SCOPE_TAMPERED")
    if (approved[0].get("dependsOn") is not None
            or approved[0].get("initialBase") != "main"
            or approved[1].get("dependsOn") != 288
            or approved[1].get("initialBase")
               != "feature/bsa441-oversized-repair-next-source-lane"):
        raise IntegrationHold("BSA443_DEPENDENCY_SCOPE_TAMPERED")
    return value


def _pr_paths(root: Path, number: int) -> set[str]:
    result = gov._gh_json(root, [
        "api", "--paginate", "--slurp",
        f"repos/{ALLOWED_PROJECT}/pulls/{number}/files?per_page=100"])
    if not isinstance(result, list) or not result:
        raise IntegrationHold("BSA443_CHANGED_PATHS_UNAVAILABLE")
    paths = []
    for page in result:
        if not isinstance(page, list):
            raise IntegrationHold("BSA443_CHANGED_PATHS_MALFORMED")
        for item in page:
            if not isinstance(item, dict) or not isinstance(item.get("filename"), str):
                raise IntegrationHold("BSA443_CHANGED_PATHS_MALFORMED")
            if item.get("status") in ("removed", "renamed"):
                raise IntegrationHold("BSA443_DESTRUCTIVE_PATH_CHANGE_HELD")
            paths.append(item["filename"])
    if len(paths) != len(set(paths)) or not paths or len(paths) > 35:
        raise IntegrationHold("BSA443_UNBOUNDED_OR_DUPLICATE_PR_FILES")
    return set(paths)


def _scope(root: Path, pr: dict) -> None:
    paths = _pr_paths(root, pr["number"])
    if paths != set(pr["allowedPaths"]):
        raise IntegrationHold("BSA443_PR_PATHS_NOT_EXACT_OWNER_APPROVED")
    if (not any(p.startswith("docs/code_pr_manifests/") for p in paths)
            or "docs/recurrence_registry.json" not in paths
            or not any(p.startswith("tests/test_bsa") for p in paths)):
        raise IntegrationHold("BSA443_REGISTERED_ADVERSARIAL_REPAIR_REQUIRED")


def _worker_inventory() -> None:
    """Do not mutate a checkout while another BOSLA author/controller runs."""
    try:
        import psutil
        own = os.getpid()
        for proc in psutil.process_iter(["pid", "name", "cmdline"]):
            if proc.info["pid"] == own:
                continue
            cmd = " ".join(str(x) for x in (proc.info.get("cmdline") or [])).lower()
            if ("bosla_bsa415_browser_noncodex_author" in cmd
                    or "scripts.bosla_bsa400_continuation_supervisor" in cmd):
                raise IntegrationHold("BSA443_ACTIVE_BOSLA_WORKER_OR_SUPERVISOR")
    except IntegrationHold:
        raise
    except (ImportError, OSError, ValueError) as exc:
        raise IntegrationHold("BSA443_WORKER_INVENTORY_NOT_PROVEN") from exc


@contextmanager
def _singleflight(state: Path):
    state.mkdir(parents=True, exist_ok=True)
    with (state / "bsa443-merge.lock").open("a+b") as handle:
        handle.seek(0, 2)
        if handle.tell() == 0:
            handle.write(b"0")
            handle.flush()
        handle.seek(0)
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise IntegrationHold("BSA443_ANOTHER_INTEGRATION_IN_PROGRESS") from exc
        try:
            yield
        finally:
            handle.seek(0)
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def _checkpoint(state: Path, outcome: dict) -> dict:
    state.mkdir(parents=True, exist_ok=True)
    from scripts.bosla_bsa400_continuation_supervisor import _write
    full = {
        **outcome, "recordedUtc": datetime.now(timezone.utc).isoformat(),
        "newAcademicAdmissions": 0, "scientificHmacAdmissionAuthorized": False,
        "publicationAuthorized": False, "codexUsed": False,
    }
    _write(state / STATUS_FILE, full)
    return full


def _record_merge_intent(state: Path, *, pr: int, head: str,
                         old_main: str) -> None:
    """Durable before-GitHub mutation evidence for crash-safe recovery."""
    from scripts.bosla_bsa400_continuation_supervisor import _write, _read
    state.mkdir(parents=True,exist_ok=True)
    file = state / (INTENT_PREFIX + str(pr) + ".json")
    data = {
        "schemaVersion":1,"pr":pr,"headSha":head,
        "mainBefore":old_main,"status":"BSA443_GITHUB_MERGE_INTENT_CREATED",
        "scientificAdmissions":0,"studentPublicationAuthorized":False,
    }
    if file.is_file():
        if _read(file) != data:
            raise IntegrationHold("BSA443_INCOMPATIBLE_PRIOR_MERGE_INTENT")
    else:
        _write(file,data)


def recover_prior_merge(*, root: Path, state: Path) -> dict:
    """BSA400 startup repairs a crash AFTER GitHub merge but BEFORE checkout.

    Never repeat an uncertain GitHub merge. Trust only a previously durable
    exact-PR intent, authenticated protected main and actual reviewed-source
    ancestry. No owner Chrome/browser/model action is taken.
    """
    if not any((state / (INTENT_PREFIX + str(i) + ".json")).is_file()
               for i in (288,289)):
        return {"status":"BSA443_NO_IN_FLIGHT_MERGE"}
    with _singleflight(state):
        try:
            from scripts.bosla_bsa400_continuation_supervisor import _read
            policy = _read_owner_policy(root)
            git = gov.git_reconcile(root, fetch=False)
            if git["localSha"] == git["mainSha"]:
                return {"status":"BSA443_EXISTING_MAIN_ALREADY_CURRENT"}
            intents=[]
            for approved in policy["exactReviewedPullRequests"]:
                path = state / (INTENT_PREFIX + str(approved["number"]) + ".json")
                if path.is_file():
                    data=_read(path)
                    if (data.get("schemaVersion") != 1
                            or data.get("status") !=
                              "BSA443_GITHUB_MERGE_INTENT_CREATED"
                            or data.get("pr") != approved["number"]
                            or data.get("headSha") != approved["headSha"]
                            or data.get("scientificAdmissions") != 0
                            or data.get("studentPublicationAuthorized") is not False
                            or not SHA40.fullmatch(str(data.get("mainBefore","")))):
                        raise IntegrationHold("BSA443_INFLIGHT_MERGE_INTENT_TAMPERED")
                    if data["mainBefore"] == git["localSha"]:
                        intents.append(data)
            if len(intents) != 1:
                raise IntegrationHold("BSA443_NO_UNIQUE_SIGNED_MAIN_RECOVERY")
            intent=intents[0]
            view=integrator.get_pr(root,intent["pr"])
            if (view.get("state")!="MERGED"
                    or view.get("headRefOid")!=intent["headSha"]):
                raise IntegrationHold("BSA443_MERGE_RESULT_NOT_INDEPENDENTLY_CONFIRMED")
            integrator.verify_protected_main(root)
            gov._call(["git","fetch","--no-tags","origin","main"],
                      cwd=root,timeout=180)
            remote=gov._call(["git","rev-parse","FETCH_HEAD"],cwd=root)
            if remote != git["mainSha"]:
                raise IntegrationHold("BSA443_MAIN_MOVED_DURING_RECONCILIATION")
            if subprocess.run(["git","merge-base","--is-ancestor",
                               intent["headSha"],remote],cwd=root,
                              capture_output=True,timeout=30,
                              **no_console_subprocess_kwargs()).returncode:
                raise IntegrationHold("BSA443_MERGE_SOURCE_NOT_IN_MAIN")
            _refresh(root,intent["mainBefore"],remote)
            return _checkpoint(state, {
                "status":"BSA443_CRASH_RECOVERED_GUARDED_PROTECTED_MAIN",
                "pr":intent["pr"],"mainAfter":remote,
                "automaticCodeMerge":False,
                "newGitHubMergeRequests":0,
                "nextDeterministicExecution":"EXISTING_SCHEDULE_ONLY"})
        except (IntegrationHold, gov.GateStop, OSError, ValueError,
                subprocess.SubprocessError) as exc:
            return _checkpoint(state, {
                "status":"BSA443_INFLIGHT_MERGE_RECONCILIATION_HELD",
                "errorCode":getattr(exc,"code",str(exc))[:180],
                "automaticCodeMerge":False})


def _refresh(root: Path, before: str, after: str) -> None:
    """Guarded readback into the existing idle Dell worker checkout."""
    if (not SHA40.fullmatch(after) or before == after
            or gov._call(["git", "rev-parse", "HEAD"], cwd=root) != before
            or gov._call(["git", "status", "--porcelain"], cwd=root)):
        raise IntegrationHold("BSA443_LIVE_CHECKOUT_CHANGED_DURING_MERGE")
    _worker_inventory()
    gov._call(["git", "fetch", "--no-tags", "origin", "main"], cwd=root, timeout=180)
    if gov._call(["git", "rev-parse", "FETCH_HEAD"], cwd=root) != after:
        raise IntegrationHold("BSA443_REMOTE_MAIN_RACE_NOT_DEPLOYED")
    gov._call(["git", "checkout", "--detach", after], cwd=root, timeout=120)
    git = gov.git_reconcile(root, fetch=False)
    if (git["localSha"] != after or git["mainSha"] != after):
        raise IntegrationHold("BSA443_GUARDED_MAIN_REFRESH_FAILED")


def _next(root: Path, policy: dict) -> tuple[dict, dict]:
    prs = policy["exactReviewedPullRequests"]
    first = integrator.get_pr(root, 288)
    if first["headRefOid"] != prs[0]["headSha"]:
        raise IntegrationHold("BSA443_REVIEWED_BSA441_SHA_CHANGED")
    if first["state"] == "OPEN":
        return prs[0], first
    if first["state"] != "MERGED":
        raise IntegrationHold("BSA443_BSA441_OUTCOME_UNCERTAIN")
    # A merged PR must remain in the canonical main ancestry, not merely
    # display MERGED on GitHub while targeting another branch.
    main = gov.git_reconcile(root, fetch=False)["mainSha"]
    gov._call(["git", "fetch", "--no-tags", "origin", "main"], cwd=root, timeout=180)
    if subprocess.run(["git", "merge-base", "--is-ancestor", prs[0]["headSha"], main],
                      cwd=root, capture_output=True, timeout=30,
                      **no_console_subprocess_kwargs()).returncode:
        raise IntegrationHold("BSA443_REVIEWED_PREDECESSOR_NOT_ON_MAIN")
    second = integrator.get_pr(root, 289)
    if second["headRefOid"] != prs[1]["headSha"]:
        raise IntegrationHold("BSA443_REVIEWED_BSA442_SHA_CHANGED")
    return prs[1], second


def reconcile(*, root: Path, state: Path, controller: dict,
              execute: bool = False) -> dict:
    """One bounded PR admission per existing scheduled tick; no new tasks."""
    with _singleflight(state):
        try:
            policy = _read_owner_policy(root)
            evidence = controller.get("scienceEvidence") or {}
            count = controller.get("scientificAccepted")
            if (controller.get("newAcademicAdmissions") != 0
                    or controller.get("publicationAuthorized") is not False
                    or controller.get("currentMainSha") is None
                    or controller.get("sourceMutationAuthorizedByThisCycle") is not False
                    or evidence.get("status")
                       != "BSA400_ORIGINAL_SERWAY_SIGNED_SCIENCE_REVERIFIED"
                    or type(count) is not int or not 89 <= count <= 429
                    or evidence.get("independentlyAccepted") != count
                    or evidence.get("publicationAuthorized") is not False):
                raise IntegrationHold("BSA443_ORIGINAL_SCIENCE_CONTROLLER_NOT_VERIFIED")
            git = gov.git_reconcile(root)
            if (git["mainSha"] != git["localSha"]
                    or git["localSha"] != controller["currentMainSha"]
                    or git["branch"] not in ("", "main")):
                raise IntegrationHold("BSA443_NOT_CLEAN_CURRENT_PROTECTED_MAIN")
            approved, pr = _next(root, policy)
            if pr.get("state") == "MERGED":
                return _checkpoint(state, {
                    "status": "BSA443_ALL_EXACT_REPAIRS_ALREADY_INTEGRATED",
                    "currentMainSha": git["mainSha"], "automaticCodeMerge": False})
            if pr.get("state") != "OPEN" or pr.get("isDraft") is True:
                raise IntegrationHold("BSA443_APPROVED_PR_NOT_OPEN")
            if pr.get("baseRefName") != "main":
                if (approved["number"] != 289
                        or pr.get("baseRefName") != approved["initialBase"]
                        or integrator.get_pr(root, 288).get("state") != "MERGED"):
                    raise IntegrationHold("BSA443_UNAPPROVED_PR_BASE_REWRITE")
                _scope(root, approved)
                if execute:
                    _worker_inventory()
                    gov._call(["gh", "pr", "edit", "289", "--repo", ALLOWED_PROJECT,
                               "--base", "main"], cwd=root, timeout=120)
                return _checkpoint(state, {
                    "status": ("BSA443_BSA442_TARGETED_MAIN_AWAITING_EXACT_CI"
                               if execute else "BSA443_BSA442_BASE_REVIEW_REQUIRED"),
                    "pr": 289, "headSha": approved["headSha"],
                    "automaticCodeMerge": False})
            _scope(root, approved)
            # Reuse the pre-existing guarded integrator: authenticated GitHub
            # branch protection, non-draft, exact head/base, and latest two CI.
            proof = integrator.premerge_review(root, approved["number"],
                                               approved["headSha"])
            if (not isinstance(proof,dict)
                    or proof.get("mainBefore") != git["mainSha"]
                    or (proof.get("ci") or {}).get("status")
                       != "BSA396_EXACT_TWO_CI_GREEN"):
                raise IntegrationHold("BSA443_INTEGRATOR_PROOF_NOT_EXACT_MAIN_CI")
            if not execute:
                return _checkpoint(state, {
                    "status": "BSA443_EXACT_SOURCE_REVIEW_ELIGIBLE",
                    "pr": approved["number"], "headSha": approved["headSha"],
                    "ci": proof["ci"], "automaticCodeMerge": False})
            _worker_inventory()
            _record_merge_intent(state, pr=approved["number"],
                                 head=approved["headSha"],
                                 old_main=proof["mainBefore"])
            merge = integrator.merge_verified_pr(root, approved["number"],
                                                  approved["headSha"], execute=True)
            _refresh(root, merge["mainBefore"], merge["mainAfter"])
            return _checkpoint(state, {
                "status": "BSA443_REVIEWED_PR_MERGED_AND_GUARDED_DEPLOYED",
                "pr": approved["number"], "headSha": approved["headSha"],
                "mainBefore": merge["mainBefore"], "mainAfter": merge["mainAfter"],
                "automaticCodeMerge": True, "reviewMode":
                    "explicit_owner_sha_scope_plus_independent_hosted_ci",
                "restartNextExistingScheduledCycle": True})
        except (IntegrationHold, gov.GateStop, OSError, ValueError,
                subprocess.SubprocessError) as exc:
            # A held PR never suppresses the independent BSA415 science lane.
            return _checkpoint(state, {
                "status": "BSA443_SCOPED_INTEGRATION_HELD",
                "errorCode": getattr(exc, "code", str(exc))[:180],
                "automaticCodeMerge": False})
