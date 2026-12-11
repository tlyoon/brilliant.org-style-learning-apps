"""Bosla BSA396: portable five-gate development bootstrap, PR and repair governor.

No machine-name lock, unattended model launch, hidden paid calls or publication.
A new ChatGPT Chrome session must explicitly invoke bootstrap; this code does not
claim to make browser sessions spontaneously reload a private Drive contract.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
from app_generator.runtime.bsa449_headless_launch import run_captured_without_console
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
REPO = "tlyoon/brilliant.org-style-learning-apps"
REMOTE = "https://github.com/" + REPO + ".git"
MASTER_ID = "17g84vOa3B0GNRgle294BzpR8HQfe48ev"
POLICY = Path("docs/bosla_portable_development_policy_v9.json")
CONTRACT = Path("docs/BOSLA_PORTABLE_DEVELOPMENT_CONTRACT_v9.md")
PIN = Path("docs/bosla_portable_contract_pin_v9.json")
SOURCE_PIN = Path("docs/universal_master_source_pin.json")
REQUIRED_HISTORY = (
    "AGENTS.md", "docs/CONTINUATION_CHECKPOINT_LATEST.md",
    "docs/FAILURE_TO_FIX_LEDGER.md", "docs/recurrence_registry.json",
    "docs/normal_pipeline_recovery_contract.json",
)
SHA40 = re.compile(r"[a-f0-9]{40}\Z")
SHA64 = re.compile(r"[a-f0-9]{64}\Z")
REVIEW_DIR = Path("docs/code_pr_manifests")
EXPLICIT_TOOL_DENY = ("codex", "codex.exe", "codex.cmd", "codex-cli", "codex-agent")
CURRENT_CONTRACT_PR_CUTOFF = "2026-12-04T06:47:37Z"


class GateStop(RuntimeError):
    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


def _bytes(root: Path, name: Path | str, limit: int = 500_000) -> bytes:
    p = root / name
    if p.is_symlink() or not p.is_file() or p.stat().st_size > limit or p.stat().st_size == 0:
        raise GateStop("BSA396_MISSING_UNSAFE_OR_OVERSIZED_FILE")
    return p.read_bytes()


def _load_json(root: Path, name: Path | str, *, max_bytes: int = 500_000) -> dict:
    """Load reviewed JSON with an explicit per-source bound.

    The append-only historical recurrence registry exceeded the previous
    500-kB *generic policy* limit. A hidden mock prevented this real failure
    from being caught before PR259 merged. Do not raise every trust limit:
    only registry lookup is permitted the larger, separately bounded size.
    """
    try:
        value = json.loads(_bytes(root, name, limit=max_bytes).decode("utf-8-sig"))
        if not isinstance(value, dict):
            raise ValueError("not an object")
        return value
    except (UnicodeError, ValueError) as exc:
        raise GateStop("BSA396_INVALID_JSON_POLICY_OR_CHECKPOINT") from exc


def _sha(data: bytes) -> str:
    return sha256(data).hexdigest()


def _call(argv: list[str], *, cwd: Path, timeout: int = 90) -> str:
    try:
        r = run_captured_without_console(argv, cwd=cwd, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise GateStop("BSA396_REQUIRED_GIT_OR_GH_COMMAND_UNAVAILABLE") from exc
    if r.returncode:
        raise GateStop("BSA396_COMMAND_REJECTED_" + argv[0].upper().replace(".", "_"))
    if not isinstance(r.stdout, str):
        raise GateStop("BSA455_UNCAPTURED_GITHUB_OR_GIT_OUTPUT")
    return r.stdout.strip()


def validate_project_policy(root: Path = ROOT, *, tool: str = "chatgpt-web") -> dict:
    """Independent of hostname. Old Dell-only policy is archived and not used."""
    pin = _load_json(root, PIN)
    if (pin.get("schemaVersion") != 1 or pin.get("contractVersion") != "9.0"
            or pin.get("project") != REPO):
        raise GateStop("BSA396_UNTRUSTED_PORTABLE_PIN")
    actual = {name: _sha(_bytes(root, name, limit=180_000))
              for name in (POLICY.as_posix(), CONTRACT.as_posix())}
    if pin.get("fileSha256") != actual:
        raise GateStop("BSA396_UNREVIEWED_PROJECT_POLICY_OR_CONTRACT")
    policy = _load_json(root, POLICY)
    if (policy.get("schemaVersion") != 1 or policy.get("project") != REPO
            or policy.get("contractVersion") != "9.0"
            or policy.get("developmentHostPolicy") != "any-local-authorized-host"
            or policy.get("authorizedHosts") != []
            or policy.get("codexAllowed") is not False
            or policy.get("unattendedSchedulerAuthorized") is not False
            or policy.get("existingTaskCreativeBrokerAuthorized") is not True
            or policy.get("mainCodePRIntegrationAuthorized") is not True
            or policy.get("publicCoursePublicationAuthorized") is not False
            or policy.get("allowedRemote") != REMOTE
            or policy.get("mainBranch") != "main"):
        raise GateStop("BSA396_PORTABLE_POLICY_INVARIANTS_CHANGED")
    requested = tool.casefold().strip()
    if (not requested or any(x in requested for x in EXPLICIT_TOOL_DENY)
            or "operator" == requested):
        raise GateStop("BSA396_DISALLOWED_CODEX_OR_UNNAMED_TOOL")
    for n in REQUIRED_HISTORY:
        _bytes(root, n, limit=4_000_000)
    agent = (root / "AGENTS.md").read_text(encoding="utf-8-sig")
    # BSA403: historical contract identity must survive any number of future
    # higher-priority handoff entries. The old top-five-line check blocked
    # valid BSA402 source development solely because BSA396 moved to line 6.
    # Require the unique historical *entry*, not an incidental mention.
    anchors = [line for line in agent.splitlines()
               if line.startswith("- BSA396 4 DEC (LATEST OWNER SUPERSESSION):")]
    if len(anchors) != 1:
        raise GateStop("BSA396_NEW_SESSION_ENTRY_NOT_DOCUMENTED")
    return {"status": "BSA396_PORTABLE_PROJECT_POLICY_AUTHORIZED",
            "host": socket.gethostname(), "hostRestricted": False,
            "tool": requested, "codexAllowed": False,
            "schedulerAuthorized": False,
            "existingTaskCreativeBrokerAuthorized": True,
            "policyHashes": actual}


def validate_master(root: Path, master_path: Path, *, live_sha: str,
                    live_revision: str) -> dict:
    """Compare authenticated session-supplied Drive SHA with reviewed Git pin.

    This does NOT itself fetch private Google Drive metadata. The session must
    obtain live SHA/revision using an authenticated connector at actual start.
    """
    if (not SHA64.fullmatch(live_sha or "") or not live_revision
            or len(live_revision) > 200):
        raise GateStop("BSA396_LIVE_DRIVE_METADATA_ATTESTATION_REQUIRED")
    source = _load_json(root, SOURCE_PIN)
    if (source.get("sourceFileId") != MASTER_ID
            or source.get("verifiedSourceSha256") != live_sha):
        raise GateStop("BSA396_MASTER_AMENDMENT_REQUIRES_REVIEWED_PIN")
    raw = _bytes(master_path.parent, master_path.name, limit=180_000)
    if _sha(raw) != live_sha:
        raise GateStop("BSA396_LOCAL_MASTER_NOT_CURRENT_DRIVE_REVISION")
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeError as exc:
        raise GateStop("BSA396_UNDECODABLE_MASTER") from exc
    if ("## 23. Platform-Neutral Development" not in text
            or ("Google Drive file ID `" + MASTER_ID + "`") not in text
            or "protected main" not in text.lower()):
        raise GateStop("BSA396_LIVE_MASTER_SCOPE_NOT_VERIFIED")
    return {"status": "BSA396_LIVE_MASTER_MATCHED_REVIEWED_PIN",
            "sha256": live_sha, "sourceId": MASTER_ID,
            "attestedRemoteRevision": live_revision,
            "remoteMetadataAuthenticatedByOperator": True,
            "remoteMetadataFetchedByProgram": False}


def git_reconcile(root: Path, *, fetch: bool = True) -> dict:
    if _call(["git", "remote", "get-url", "origin"], cwd=root) != REMOTE:
        raise GateStop("BSA396_WRONG_REPOSITORY_ORIGIN")
    top = _call(["git", "rev-parse", "--show-toplevel"], cwd=root)
    if Path(top).resolve() != root.resolve():
        raise GateStop("BSA396_WRONG_LOCAL_WORKTREE")
    if _call(["git", "status", "--porcelain"], cwd=root):
        raise GateStop("BSA396_DIRTY_INITIAL_WORKTREE")
    main_line = _call(["git", "ls-remote", "origin", "refs/heads/main"], cwd=root).split()
    if len(main_line) != 2 or not SHA40.fullmatch(main_line[0]):
        raise GateStop("BSA396_REMOTE_MAIN_NOT_VERIFIED")
    remote_head = main_line[0]
    if fetch:
        _call(["git", "fetch", "--no-tags", "origin", "main"], cwd=root, timeout=180)
        if _call(["git", "rev-parse", "FETCH_HEAD"], cwd=root) != remote_head:
            raise GateStop("BSA396_MAIN_MOVED_DURING_FETCH")
    local_head = _call(["git", "rev-parse", "HEAD"], cwd=root)
    if not SHA40.fullmatch(local_head):
        raise GateStop("BSA396_INVALID_LOCAL_GIT_HEAD")
    return {"mainSha": remote_head, "localSha": local_head,
            "branch": _call(["git", "branch", "--show-current"], cwd=root),
            "mainIsCurrentCheckout": remote_head == local_head}


def _gh_json(root: Path, args: list[str]) -> Any:
    try:
        return json.loads(_call(["gh", *args], cwd=root, timeout=120))
    except ValueError as exc:
        raise GateStop("BSA396_INVALID_GITHUB_RESPONSE") from exc


def audit_open_prs(root: Path) -> list[dict]:
    """GitHub API --paginate --slurp: no 100-PR truncation."""
    batches = _gh_json(root, ["api", "--paginate", "--slurp",
                             "repos/" + REPO + "/pulls?state=open&per_page=100"])
    if not isinstance(batches, list):
        raise GateStop("BSA396_PAGINATED_PR_AUDIT_UNVERIFIED")
    result = []
    seen = set()
    for batch in batches:
        if not isinstance(batch, list):
            raise GateStop("BSA396_PR_PAGE_INVALID")
        for item in batch:
            number = item.get("number")
            if not isinstance(number, int) or number in seen:
                raise GateStop("BSA396_INVALID_OR_DUPLICATE_PR")
            seen.add(number)
            head = item.get("head") or {}
            base = item.get("base") or {}
            if not SHA40.fullmatch(str(head.get("sha", ""))):
                raise GateStop("BSA396_PR_HEAD_MISSING")
            created_at = str(item.get("created_at") or "")
            disposition = ("HELD_DRAFT" if item.get("draft") else
                           "HELD_LEGACY_OR_DIFFERENT_TARGET" if base.get("ref") != "main" else
                           "HELD_PRECONTRACT_LEGACY_PR_PENDING_INDEPENDENT_REVIEW"
                           if created_at < CURRENT_CONTRACT_PR_CUTOFF else
                           "REVIEW_EXACT_CI_AND_CONFLICTS_BEFORE_MERGE")
            result.append({"number": number, "headSha": head["sha"],
                           "baseBranch": base.get("ref"),
                           "draft": bool(item.get("draft")),
                           "createdAt": created_at,
                           "title": item.get("title", ""),
                           "disposition": disposition})
    return sorted(result, key=lambda x: x["number"])


def lookup_registered_repair(root: Path, error_signature: str) -> dict:
    """Discovery alone never claims execution or successful repair."""
    # BSA414: the *actual* append-only registry is over 1MB. Earlier normal
    # path failed with a 500kB generic loader limit despite passing mock CI.
    # Keep a bounded, reviewed 4MB cap; do not weaken small policy-file caps.
    registry = _load_json(root, "docs/recurrence_registry.json",
                          max_bytes=4_000_000)
    incidents = registry.get("incidents")
    if (registry.get("schemaVersion") != 1
            or not isinstance(incidents, list)
            or len(incidents) > 2_000):
        raise GateStop("BSA396_RECOVERY_REGISTRY_INVALID")
    matches = []
    for incident in incidents:
        remedy = incident.get("automaticRemedy") or {}
        if error_signature in (incident.get("class"), incident.get("id")):
            handler = remedy.get("runtimePath", "")
            if (not isinstance(handler, str) or not handler
                    or not handler.startswith(("app/", "app_generator/", "scripts/"))
                    or Path(handler).is_absolute() or ".." in Path(handler).parts
                    or (root / handler).is_symlink()
                    or not (root / handler).is_file()):
                raise GateStop("BSA396_REGISTERED_HANDLER_MISSING")
            matches.append({"incidentId": incident["id"], "handler": handler,
                            "status": incident.get("status"),
                            "executionAuthorized": False,
                            "nextStep": "REVERIFY_PRECONDITIONS_AND_EXECUTE_REVIEWED_HANDLER"})
    return {"matched": matches, "recovered": False,
            "classification": "KNOWN" if matches else "NEW_REPAIR_TASK_REQUIRED"}


def _durable_write(path: Path, payload: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_symlink() or path.parent.is_symlink():
        raise GateStop("BSA396_UNSAFE_HANDOFF_PATH")
    temp = path.with_name(path.name + ".new")
    if temp.exists() or temp.is_symlink():
        raise GateStop("BSA396_STALE_ATOMIC_HANDOFF_TEMP")
    try:
        temp.write_text(payload, encoding="utf-8", newline="\n")
        temp.replace(path)
    finally:
        if temp.exists():
            temp.unlink()


def recorded_science_high_water(root: Path) -> dict:
    """Versioned *historical* readback only; never assert current-head PASS."""
    name = Path("docs/bosla_historical_signed_science_20261204.json")
    if not (root/name).exists():
        return {"status":"NO_REVIEWED_HISTORICAL_SCIENCE_MANIFEST",
                "historicalAccepted":None, "currentHeadSigned":False}
    record = _load_json(root, name)
    if (record.get("schemaVersion") != 1
            or record.get("evidenceClass") != "BSA397_HISTORICAL_SIGNED_ORIGINAL_SERWAY_READBACK"
            or not SHA40.fullmatch(str(record.get("historicalSourceProofGitHead","")))
            or not SHA64.fullmatch(str(record.get("historicalReceiptSha256","")))
            or not SHA64.fullmatch(str(record.get("historicalOriginalSourceSha256","")))
            or not SHA64.fullmatch(str(record.get("historicalFrozenCandidateSha256","")))
            or record.get("sourceBoundAcceptedTaskCount") != 87
            or record.get("currentMainSignedFrontierEstablished") is not False
            or record.get("fullAcademicActivityPASS") != 0
            or record.get("publicationAuthorized") is not False
            or record.get("unacceptedFullActivities") != 90
            or not isinstance(record.get("nextTasks"),list)
            or len(record["nextTasks"]) != 2
            or any(not isinstance(t,dict)
                   or not SHA64.fullmatch(str(t.get("queueId","")))
                   or t.get("independentlyProven") is not True
                   or t.get("formallyAdmitted") is not False
                   for t in record["nextTasks"])
            or record["nextTasks"][0]["queueId"] == record["nextTasks"][1]["queueId"]):
        raise GateStop("BSA397_UNTRUSTED_HISTORICAL_SIGNED_FRONTIER_MANIFEST")
    return {
        "status":"BSA397_REVIEWED_HISTORICAL_SIGNED_FRONTIER_RECORD",
        "historicalAccepted":record["sourceBoundAcceptedTaskCount"],
        "historicalSignedHead":record["historicalSourceProofGitHead"],
        "historicalReceiptSha256":record["historicalReceiptSha256"],
        "lastIndependentVerificationAt":record.get("independentlyReverifiedAt"),
        "sourceReprovenInThisBootstrap":False,
        "currentHeadSigned":False,
        "completeAcademicActivityPASS":0,
        "nextHintProofTaskIds":[task["queueId"] for task in record["nextTasks"]],
    }


def create_handoff(root: Path, master: dict, project: dict, git: dict,
                   prs: list[dict], *, state_dir: Path | None = None) -> dict:
    if state_dir is None:
        state_dir = Path.home() / "BoslaDevelopment" / "portable-session-state"
    now = datetime.now(timezone.utc).isoformat()
    historical = recorded_science_high_water(root)
    has_current_pr = any(
        p["disposition"] == "REVIEW_EXACT_CI_AND_CONFLICTS_BEFORE_MERGE" for p in prs)
    next_action = (
        "RECONCILE_REVIEWED_PR_" + str(max(p["number"] for p in prs
            if p["disposition"] == "REVIEW_EXACT_CI_AND_CONFLICTS_BEFORE_MERGE"))
        if has_current_pr
        else "REBUILD_CURRENT_HEAD_SIGNED_V36_THEN_A89_A90_HINTS"
        if historical["historicalAccepted"] == 87
        else "SELECT_SOURCE_BOUND_NEXT_TASK_FROM_SIGNED_CHECKPOINT"
    )
    report = {"schemaVersion": 1, "project": REPO, "createdAt": now,
              "masterSha256": master["sha256"], "masterRevision": master["attestedRemoteRevision"],
              "policyHashes": project["policyHashes"], "git": git,
              "openPullRequests": prs, "nextAction": next_action,
              "workerStarted": False, "scientificAcceptanceAdvanced": False,
              "historicalSignedScience": historical,
              "currentGitHeadAcademicAcceptanceConfirmed": False,
              "schedulerActiveByThisBootstrap": False}
    _durable_write(state_dir / "session.json", json.dumps(report, indent=2, sort_keys=True) + "\n")
    card = (
        "# Start a new Bosla development session\n\n"
        "Read the current master contract with the authenticated Google Drive connector. "
        "Read AGENTS.md and the portable Bosla v9 policy from current protected GitHub main. "
        "Run the verified bootstrap with live Drive SHA/revision. Do not infer work from the old chat.\n\n"
        f"Master SHA: {master['sha256']}\nMain SHA: {git['mainSha']}\n"
        f"Working SHA: {git['localSha']}\nNext action: {next_action}\n"
        f"Unresolved PRs: {len(prs)}; inspect the machine-readable session.json.\n"
        f"Historical source-bound signed count recorded: {historical['historicalAccepted']}; "
        "this is not automatically reverified at the current main code head.\n"
        "No Codex or unattended scheduler is authorized by this artifact. "
        "Original independent signed science evidence determines academic acceptance.\n"
    )
    _durable_write(state_dir / "START_NEW_BOSLA_CHAT.md", card)
    return {"handoff": str(state_dir / "START_NEW_BOSLA_CHAT.md"),
            "session": str(state_dir / "session.json"),
            "nextAction": next_action,
            "workerStarted": False,
            "openPRCount": len(prs)}


def bootstrap(root: Path, master: Path, *, live_sha: str,
              live_revision: str, tool: str = "chatgpt-web",
              state_dir: Path | None = None) -> dict:
    project = validate_project_policy(root, tool=tool)
    current_master = validate_master(root, master, live_sha=live_sha,
                                     live_revision=live_revision)
    git = git_reconcile(root)
    prs = audit_open_prs(root)
    handoff = create_handoff(root, current_master, project, git, prs,
                             state_dir=state_dir)
    return {"status": "BSA396_PORTABLE_FIVE_GATE_BOOTSTRAP_VERIFIED",
            "project": project, "master": current_master,
            "git": git, "handoff": handoff,
            "mainIntegrationPending": not git["mainIsCurrentCheckout"],
            "automaticContinuationLaunched": False}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="mode", required=True)
    b = sub.add_parser("bootstrap")
    b.add_argument("--master", type=Path, required=True)
    b.add_argument("--live-sha", required=True)
    b.add_argument("--live-revision", required=True)
    b.add_argument("--tool", default="chatgpt-web")
    b.add_argument("--state-dir", type=Path)
    a = sub.add_parser("audit-prs")
    a.add_argument("--tool", default="chatgpt-web")
    l = sub.add_parser("lookup-repair")
    l.add_argument("--signature", required=True)
    args = parser.parse_args(argv)
    try:
        if args.mode == "bootstrap":
            out = bootstrap(ROOT, args.master, live_sha=args.live_sha,
                            live_revision=args.live_revision,
                            tool=args.tool, state_dir=args.state_dir)
        elif args.mode == "audit-prs":
            project = validate_project_policy(ROOT, tool=args.tool)
            out = {"status":"BSA396_PR_INVENTORY", "project":project["host"],
                   "prs": audit_open_prs(ROOT)}
        else:
            out = lookup_registered_repair(ROOT, args.signature)
        print(json.dumps(out, sort_keys=True))
        return 0
    except GateStop as exc:
        print(json.dumps({"status":"BSA396_FAIL_CLOSED",
                          "errorCode":exc.code,
                          "workerStarted":False,
                          "mergeAuthorized":False}, sort_keys=True))
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
