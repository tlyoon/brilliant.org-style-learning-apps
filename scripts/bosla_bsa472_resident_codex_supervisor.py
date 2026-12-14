"""BSA472: resident, headless, 900-second local-first BOSLA monitor.

Run once via --once or keep ONE process alive using --loop. It NEVER creates
a scheduled task, changes BSA400, merges GitHub, signs science or publishes.
Model use is conditional, budgeted and read-only; the reviewed project policy
must *actually* authorize Codex first. A proposal is NOT a controller nudge
until an independently reviewed consumer performs and verifies the effect.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
POLICY = ROOT / "docs" / "bosla_portable_development_policy_v9.json"
REPO = "tlyoon/brilliant.org-style-learning-apps"
DEFAULT_STATE = Path.home() / "BoslaDevelopment" / "BSA472ResidentMonitor"
NATIVE = (Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) /
          "Microvid" / "BoslaBSA400" / "last-completed.json")
INTERVAL = 900
SHA40 = re.compile(r"^[0-9a-f]{40}$")
SHA64 = re.compile(r"^[0-9a-f]{64}$")
MANUAL_TOKENS = (
    "INDEPENDENT_GITHUB_APPROVAL_REQUIRED",
    "REVIEWER_UNPROVISIONED",
    "INDEPENDENT_REVIEWER_NOT_PROVISIONED",
    "OWNER_AUTHORIZATION_REQUIRED",
    "MISSING_PERMISSION",
)
KNOWN_LOCAL_TOKENS = ("CI_FAILURE", "TEST_FAILURE", "KNOWN_REPAIR")
ALLOWED_NUDGES = frozenset((
    "SOURCE_AUDIT", "RUN_OFFLINE_QA", "RECONCILE_PRIOR_EFFECT",
    "REVIEW_TEST_RESULTS", "VERIFY_EXACT_HEAD_CI",
))
MAX_DAILY_CODEX = 2
MIN_CODEX_GAP_SECONDS = 3600
MAX_OUTPUT = 20_000
ENV_QUIET = {"CI": "1", "NO_COLOR": "1", "GIT_TERMINAL_PROMPT": "0",
             "GCM_INTERACTIVE": "never", "TERM": "dumb"}


class MonitorHold(ValueError):
    """A monitoring claim is unverifiable; no automatic external effect."""


def _read(path: Path, limit: int = 800_000) -> dict:
    path = Path(path)
    if path.is_symlink() or not path.is_file() or path.stat().st_size > limit:
        raise MonitorHold("BSA472_MISSING_OR_UNTRUSTED_EVIDENCE")
    try:
        value = json.loads(path.read_text(encoding="utf8"))
    except (OSError, ValueError) as exc:
        raise MonitorHold("BSA472_MALFORMED_EVIDENCE") from exc
    if type(value) is not dict:
        raise MonitorHold("BSA472_NONOBJECT_EVIDENCE")
    return value


def _atomic(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_symlink() or path.parent.is_symlink():
        raise MonitorHold("BSA472_UNSAFE_OUTPUT_PATH")
    import tempfile
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".bsa472-")
    try:
        with os.fdopen(fd, "w", encoding="utf8") as f:
            json.dump(value, f, sort_keys=True, indent=2, allow_nan=False)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        Path(tmp).unlink(missing_ok=True)


def _hash(value: dict) -> str:
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"),
                     ensure_ascii=True, allow_nan=False).encode("utf8")
    return sha256(raw).hexdigest()


def _quiet_run(argv: list[str], *, timeout: float = 12,
               stdin: str | None = None, cwd: Path | None = None):
    """Fixed CLI arguments, no shell, no GUI, and no credential prompting."""
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    return subprocess.run(
        argv, cwd=cwd, input=stdin, text=True, encoding="utf8",
        errors="replace", capture_output=True, timeout=timeout,
        stdin=subprocess.DEVNULL if stdin is None else None,
        creationflags=flags, env={**os.environ, **ENV_QUIET})


def _github_get(endpoint: str) -> dict:
    if not re.fullmatch(r"[A-Za-z0-9_./?=&-]{1,200}", endpoint):
        raise MonitorHold("BSA472_UNSAFE_GITHUB_QUERY")
    try:
        p = _quiet_run(["gh", "api", "repos/" + REPO + "/" + endpoint],
                       timeout=12)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise MonitorHold("BSA472_GITHUB_UNAVAILABLE") from exc
    if p.returncode or len(p.stdout) > 350_000:
        raise MonitorHold("BSA472_GITHUB_RESPONSE_UNVERIFIED")
    try:
        value = json.loads(p.stdout)
    except ValueError as exc:
        raise MonitorHold("BSA472_GITHUB_JSON_INVALID") from exc
    if type(value) is not dict:
        raise MonitorHold("BSA472_GITHUB_OBJECT_REQUIRED")
    return value


def observe(*, controller: Path = NATIVE, pr_number: int = 314,
            remote: bool = True) -> dict:
    """Read source receipts, not ChatGPT or model-generated progress claims."""
    original = _read(controller)
    main = original.get("currentMainSha")
    academic = original.get("scientificAccepted")
    if (not isinstance(main, str) or not SHA40.fullmatch(main)
            or type(academic) is not int or not 0 <= academic <= 429
            or original.get("newAcademicAdmissions") not in (0, None)):
        raise MonitorHold("BSA472_NATIVE_FRONTIER_UNVERIFIED")
    integration = original.get("standingReviewedCodeIntegration") or {}
    holds = integration.get("technicalReviewHolds") or []
    if not isinstance(holds, list):
        raise MonitorHold("BSA472_MALFORMED_CODE_REVIEW_HOLDS")
    reasons = [str(x.get("reason", ""))[:200] for x in holds[:80]
               if type(x) is dict]
    remote_status = {"observed": False}
    if remote:
        try:
            pr = _github_get("pulls/" + str(pr_number))
            head = (pr.get("head") or {}).get("sha")
            if (type(head) is not str or not SHA40.fullmatch(head)
                    or pr.get("number") != pr_number):
                raise MonitorHold("BSA472_PR_HEAD_NOT_VERIFIED")
            remote_status = {
                "observed": True, "pr": pr_number, "head": head,
                "prState": pr.get("state"), "merged": pr.get("merged_at") is not None,
                "mergeable": pr.get("mergeable"),
                "baseSha": (pr.get("base") or {}).get("sha"),
                "baseRef": (pr.get("base") or {}).get("ref"),
                "changedFiles": pr.get("changed_files"),
                "ci": "UNKNOWN",
            }
            # CI is read-only. Missing/unavailable checks never imply green.
            for event in ("push", "pull_request"):
                result = _github_get("actions/runs?head_sha=" + head +
                                     "&event=" + event + "&per_page=12")
                rows = result.get("workflow_runs")
                if (type(rows) is not list or result.get("total_count", 0) > 12):
                    raise MonitorHold("BSA472_INCOMPLETE_CI_RUN_PAGE")
                matching = [x for x in rows
                            if x.get("head_sha") == head and x.get("event") == event]
                latest = {}
                for run in matching:
                    identity = run.get("workflow_id")
                    if identity is None:
                        raise MonitorHold("BSA472_UNIDENTIFIED_WORKFLOW")
                    rank = (str(run.get("created_at") or ""),
                            int(run.get("run_attempt") or 0))
                    if identity not in latest or rank > latest[identity][0]:
                        latest[identity] = (rank, run)
                remote_status[event] = [
                    {"state": entry[1].get("status"),
                     "conclusion": entry[1].get("conclusion")}
                    for entry in latest.values()]
            statuses = (remote_status["push"] +
                        remote_status["pull_request"])
            if not remote_status["push"] or not remote_status["pull_request"]:
                remote_status["ci"] = "UNKNOWN"
            elif any(s["conclusion"] in ("failure", "cancelled",
                                          "timed_out", "action_required")
                     for s in statuses):
                remote_status["ci"] = "FAILED"
            elif all(s["state"] == "completed" and
                     s["conclusion"] == "success" for s in statuses):
                remote_status["ci"] = "GREEN"
            elif any(s["state"] in ("queued", "in_progress", "requested",
                                    "waiting", "pending") for s in statuses):
                remote_status["ci"] = "PENDING"
        except MonitorHold as exc:
            remote_status = {"observed": False, "error": str(exc)}
    # A missing scientific or protected-release authority must not mask
    # independently eligible, original-GitHub-bound technical source QA.
    candidate = None
    if (remote_status.get("observed") is True
            and remote_status.get("ci") == "GREEN"
            and remote_status.get("prState") == "open"
            and remote_status.get("merged") is False
            and remote_status.get("baseRef") == "main"
            and remote_status.get("baseSha") == main
            and remote_status.get("mergeable") is True
            and type(remote_status.get("changedFiles")) is int
            and 1 <= remote_status["changedFiles"] <= 40):
        candidate = {"action": "SOURCE_AUDIT",
                     "evidenceSha256": _hash({
                         "main": main, "pr": pr_number,
                         "head": remote_status["head"],
                         "changedFiles": remote_status["changedFiles"],
                         "ci": "GREEN", "action": "SOURCE_AUDIT"}),
                     "pr": pr_number, "head": remote_status["head"]}
    return {
        "observedUtc": datetime.now(timezone.utc).isoformat(),
        "controllerCompletedUtc": original.get("completedUtc"),
        "controllerStatus": original.get("status"),
        "mainSha": main, "academicCount": academic,
        "newAcademicAdmissions": 0,
        "controllerCodeStatus": integration.get("status"),
        "holds": reasons, "github": remote_status,
        "verifiedNudgeCandidate": candidate,
    }


def _safe_candidate(snapshot: dict) -> dict | None:
    """Proposal eligibility only; never grants effect or code-review authority."""
    candidate, github = snapshot.get("verifiedNudgeCandidate"), snapshot.get("github")
    if (type(candidate) is not dict or type(github) is not dict
            or github.get("observed") is not True
            or github.get("ci") != "GREEN"
            or candidate.get("action") not in ALLOWED_NUDGES
            or type(candidate.get("evidenceSha256")) is not str
            or SHA64.fullmatch(candidate["evidenceSha256"]) is None):
        return None
    if candidate["action"] == "SOURCE_AUDIT":
        main, head, num = snapshot.get("mainSha"), github.get("head"), github.get("pr")
        count = github.get("changedFiles")
        if (type(main) is not str or type(head) is not str
                or SHA40.fullmatch(main) is None or SHA40.fullmatch(head) is None
                or type(num) is not int or type(count) is not int
                or not 1 <= count <= 40
                or github.get("prState") != "open" or github.get("merged") is not False
                or github.get("baseRef") != "main" or github.get("baseSha") != main
                or github.get("mergeable") is not True
                or candidate.get("pr") != num or candidate.get("head") != head
                or candidate["evidenceSha256"] != _hash({
                    "main": main, "pr": num, "head": head,
                    "changedFiles": count, "ci": "GREEN",
                    "action": "SOURCE_AUDIT"})):
            return None
    return candidate


def _source_scope_audit(snapshot: dict) -> dict:
    """Perform a bounded original-GitHub *read-only* code scope audit.

    This is real independent L1 work while protected release is held, not
    scientific review, an owner authorization, code approval, or a merge.
    """
    candidate = _safe_candidate(snapshot)
    if candidate is None or candidate["action"] != "SOURCE_AUDIT":
        raise MonitorHold("BSA475_UNVERIFIED_SOURCE_AUDIT_CANDIDATE")
    github, main = snapshot["github"], snapshot["mainSha"]
    pr_number, expected_head = candidate["pr"], candidate["head"]
    current = _github_get("pulls/" + str(pr_number))
    if (current.get("number") != pr_number
            or (current.get("head") or {}).get("sha") != expected_head
            or (current.get("base") or {}).get("sha") != main
            or (current.get("base") or {}).get("ref") != "main"
            or current.get("state") != "open"
            or current.get("merged_at") is not None
            or current.get("changed_files") != github["changedFiles"]):
        raise MonitorHold("BSA475_ORIGINAL_PR_CHANGED_DURING_SOURCE_AUDIT")
    endpoint = "repos/" + REPO + "/pulls/" + str(pr_number) + "/files?per_page=100"
    try:
        proc = _quiet_run(["gh", "api", endpoint], timeout=20)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise MonitorHold("BSA475_ORIGINAL_CHANGED_PATHS_UNAVAILABLE") from exc
    if proc.returncode or len(proc.stdout) > 400_000:
        raise MonitorHold("BSA475_ORIGINAL_CHANGED_PATHS_UNAVAILABLE")
    try:
        files = json.loads(proc.stdout)
    except (ValueError, UnicodeDecodeError) as exc:
        raise MonitorHold("BSA475_ORIGINAL_CHANGED_PATHS_INVALID") from exc
    if (type(files) is not list or
            len(files) != github["changedFiles"] or not 1 <= len(files) <= 40):
        raise MonitorHold("BSA475_UNBOUNDED_OR_INCOMPLETE_CHANGED_PATHS")
    seen = set()
    result = []
    for row in files:
        if type(row) is not dict:
            raise MonitorHold("BSA475_MALFORMED_CHANGED_PATH_RECORD")
        name, status = row.get("filename"), row.get("status")
        if (type(name) is not str or not 1 <= len(name) <= 240
                or name in seen or name.startswith("/")
                or "\\" in name or ".." in name.split("/")
                or any(ord(ch) < 32 or ord(ch) > 126 for ch in name)
                or status not in ("added", "modified", "removed", "renamed",
                                  "copied", "changed")):
            raise MonitorHold("BSA475_UNTRUSTED_CHANGED_PATH")
        seen.add(name)
        result.append({"filename": name, "status": status})
    result.sort(key=lambda row: row["filename"])
    return {
        "status": "BSA475_SOURCE_SCOPE_AUDITED_NO_RELEASE_AUTHORITY",
        "candidateDigest": candidate["evidenceSha256"],
        "protectedMainSha": main, "pr": pr_number, "head": expected_head,
        "files": result, "changedFiles": len(result),
        "containsDeletionOrRename": any(
            row["status"] in ("removed", "renamed") for row in result),
        "authorizationGranted": False,
        "independentAcademicReviewGranted": False,
        "studentPublicationAuthorized": False,
        "newAcademicAdmissions": 0,
        "codexCalls": 0,
    }


def decide(snapshot: dict, previous: dict | None = None) -> dict:
    """Pure, deterministic 15m decision. No effect permission from a model."""
    if type(snapshot) is not dict:
        raise MonitorHold("BSA472_UNVERIFIED_SNAPSHOT")
    main, academic = snapshot.get("mainSha"), snapshot.get("academicCount")
    if (type(main) is not str or not SHA40.fullmatch(main)
            or type(academic) is not int or not 0 <= academic <= 429):
        raise MonitorHold("BSA472_INVALID_OBSERVED_FRONTIER")
    github = snapshot.get("github") or {}
    holds = snapshot.get("holds") or []
    if type(github) is not dict or type(holds) is not list:
        raise MonitorHold("BSA472_INVALID_REMOTE_OR_HOLDS")
    identity = {
        "mainSha": main, "academicCount": academic,
        "controllerStatus": snapshot.get("controllerStatus"),
        "controllerCodeStatus": snapshot.get("controllerCodeStatus"),
        "prHead": github.get("head"), "prState": github.get("prState"),
        "ci": github.get("ci"), "holds": holds,
    }
    fingerprint = _hash(identity)
    same = bool(previous and previous.get("fingerprint") == fingerprint)
    repeats = (min(1000, int(previous.get("unchangedTicks", 0)) + 1)
               if same else 0)
    action, cause, model = "OBSERVE_ONLY", "No verified new effect", None
    if snapshot.get("activeCodex") is True:
        action, cause = "WAIT_ACTIVE_CODEX", "Existing Codex invocation still active"
    elif not github.get("observed"):
        action, cause = "READBACK_REMOTE", "Cannot verify latest GitHub state"
    elif github.get("ci") == "PENDING":
        action, cause = "WAIT_HOSTED_CI", "Latest exact-head CI is still running"
    elif github.get("ci") != "GREEN" and github.get("ci") != "FAILED":
        action, cause = "READBACK_CI", "Exact-head CI not completely verified"
    elif github.get("ci") == "FAILED":
        proof = snapshot.get("localRepair")
        if (type(proof) is dict and proof.get("fingerprint") == fingerprint
                and proof.get("status") == "FAILED"):
            action, cause, model = (
                "CONDITIONAL_CODEX", "A verified local repair failed", True)
        else:
            action, cause = "LOCAL_REPAIR_CANDIDATE", "Run registered fix before Codex"
    elif _safe_candidate(snapshot) is not None:
        # Source QA remains eligible even when code/science release is held.
        action, cause = "PROPOSE_BOUNDED_NUDGE", "Independent eligible lane found"
    elif any(any(token in str(reason) for token in MANUAL_TOKENS)
             for reason in holds + [snapshot.get("controllerStatus")]):
        action, cause = "EXTERNAL_AUTH_ONCE", "Verified external authority is missing"
    elif repeats >= 2 and (
            type(snapshot.get("engineeringBlocker")) is dict
            and snapshot["engineeringBlocker"].get("independentlyVerified") is True
            and type(snapshot["engineeringBlocker"].get("sourceSha256")) is str
            and SHA64.fullmatch(snapshot["engineeringBlocker"]["sourceSha256"])):
        action, cause, model = (
            "CONDITIONAL_CODEX", "New source-grounded engineering blocker", True)
    elif repeats >= 2:
        action, cause = "QUIET_IDLE_NO_MODEL", "Same evidence; no novel blocker"
    else:
        action, cause = "WAIT_FOR_EVIDENCE", "No externally witnessed progress"
    return {
        "status": "BSA472_BOUNDED_MONITOR_DECISION",
        "action": action, "reason": cause, "fingerprint": fingerprint,
        "unchangedTicks": repeats, "modelEligible": model is True,
        "nextActionIsProposalOnly": True,
        "newScheduledTasks": 0, "newAcademicAdmissions": 0,
        "studentPublicationAuthorized": False, "authorizesEffect": False,
    }


def codex_permission(policy_path: Path = POLICY) -> bool:
    """Existing authenticated source policy remains a hard stop."""
    policy = _read(policy_path, 32_000)
    if policy.get("project") != REPO:
        raise MonitorHold("BSA472_WRONG_POLICY_PROJECT")
    return (policy.get("codexAllowed") is True
            and policy.get("headlessBackgroundDevelopmentRequired") is True
            and policy.get("visibleConsoleLaunchAllowedByDefault") is False)


def model_route(previous: dict, *, now: datetime) -> dict:
    """Budget is additive and fail-closed; model cannot authorize itself."""
    history = previous.get("codexHistory") or []
    if type(history) is not list or len(history) > 150:
        raise MonitorHold("BSA472_UNTRUSTED_USAGE_HISTORY")
    today = now.astimezone(timezone.utc).date().isoformat()
    used = [x for x in history if type(x) is dict and
            x.get("dateUtc") == today]
    if len(used) >= MAX_DAILY_CODEX:
        return {"allowed": False, "reason": "BSA472_DAILY_BUDGET_EXHAUSTED"}
    if used:
        last = max(float(x.get("epoch", 0)) for x in used)
        if now.timestamp() - last < MIN_CODEX_GAP_SECONDS:
            return {"allowed": False, "reason": "BSA472_CODEX_COOLDOWN"}
    model = "gpt-6.2-sol" if not used else "gpt-6.3-astra"
    effort = "medium" if not used else "high"
    return {"allowed": True, "model": model, "effort": effort}


def _model_diagnosis(snapshot: dict, *, model: str, effort: str,
                     out: Path, timeout: int = 480) -> dict:
    """Read-only analysis. Never run an LLM-authored shell or merge command."""
    # Avoid shell/.cmd launch on occupied Windows desktops.
    if os.name == "nt":
        node = Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "nodejs/node.exe"
        entry = (Path(os.environ.get("APPDATA", str(Path.home()))) /
                 "npm/node_modules/@openai/codex/bin/codex.js")
        if not node.is_file() or not entry.is_file():
            raise MonitorHold("BSA472_PINNED_HEADLESS_CODEX_UNAVAILABLE")
        executable = [str(node), str(entry)]
    else:
        executable = ["codex"]
    args = executable + ["exec", "-m", model, "-c",
            'model_reasoning_effort="' + effort + '"',
            "-c", 'approval_policy="never"', "-s", "read-only",
            "-C", str(ROOT), "--ignore-user-config",
            "--skip-git-repo-check", "--ephemeral", "--json",
            "-o", str(out), "-"]
    prompt = (
        "You are a bounded NON-AUTHORIZING BOSLA engineering observer. "
        "Read the supplied locally verified evidence. Reply with a minimal "
        "diagnosis, exact original-source checks and a safe next-action proposal. "
        "Do NOT sign science, grant code review, impersonate an owner, execute "
        "code, change permissions, merge, deploy, publish or fabricate progress. "
        "If an external trust root is missing, say so once. "
        "Never treat your output as an independent review.\n"
        + json.dumps(snapshot, sort_keys=True))
    try:
        process = _quiet_run(args, timeout=timeout, stdin=prompt, cwd=ROOT)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise MonitorHold("BSA472_HEADLESS_CODEX_EXECUTION_FAILED") from exc
    if process.returncode or not out.is_file():
        raise MonitorHold("BSA472_CODEX_RESPONSE_UNVERIFIED")
    return {"status": "BSA472_READ_ONLY_MODEL_PROPOSAL",
            "outputSha256": sha256(out.read_bytes()).hexdigest(),
            "outputBytes": out.stat().st_size,
            "newAcademicAdmissions": 0, "authorizesEffect": False}


@contextmanager
def _singleflight(path: Path):
    """OS file lock, not a scheduled-task mutex or a stale PID guess."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a+b") as file:
        file.seek(0)
        if os.name == "nt":
            import msvcrt
            try:
                msvcrt.locking(file.fileno(), msvcrt.LK_NBLCK, 1)
            except OSError as exc:
                raise MonitorHold("BSA472_RESIDENT_MONITOR_ALREADY_RUNNING") from exc
            try:
                yield
            finally:
                file.seek(0)
                msvcrt.locking(file.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            try:
                fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError as exc:
                raise MonitorHold("BSA472_RESIDENT_MONITOR_ALREADY_RUNNING") from exc
            try:
                yield
            finally:
                fcntl.flock(file, fcntl.LOCK_UN)


def tick(*, state_dir: Path = DEFAULT_STATE, controller: Path = NATIVE,
         remote: bool = True, now: datetime | None = None) -> dict:
    """One pass; no controller effect unless a separately reviewed consumer exists."""
    now = now or datetime.now(timezone.utc)
    state_dir = Path(state_dir)
    state_file = state_dir / "last-monitor.json"
    previous = _read(state_file) if state_file.is_file() else {}
    history = previous.get("codexHistory", [])
    try:
        snapshot = observe(controller=controller, remote=remote)
        decision = decide(snapshot, previous)
        extra = {}
        if decision["action"] == "CONDITIONAL_CODEX":
            if not remote or not snapshot["github"].get("observed"):
                extra["codexHold"] = "BSA472_REMOTE_SOURCE_NOT_VERIFIED"
            elif not codex_permission():
                extra["codexHold"] = "BSA472_AUTHENTICATED_CODEX_POLICY_DENIES"
            else:
                route = model_route(previous, now=now)
                if not route["allowed"]:
                    extra["codexHold"] = route["reason"]
                elif any(x.get("fingerprint") == decision["fingerprint"]
                         for x in history if type(x) is dict):
                    extra["codexHold"] = "BSA472_IDENTICAL_MODEL_PROMPT_NO_REPLAY"
                else:
                    history.append({
                        "dateUtc": now.date().isoformat(),
                        "epoch": now.timestamp(),
                        "fingerprint": decision["fingerprint"],
                        "model": route["model"], "effort": route["effort"],
                    })
                    # Persist budget allocation BEFORE external model effect.
                    _atomic(state_file, {**previous, "codexHistory": history,
                                         "modelEffectPending": True})
                    out = state_dir / "last-codex-proposal.md"
                    extra["codex"] = _model_diagnosis(
                        snapshot, model=route["model"],
                        effort=route["effort"], out=out)
        action = decision["action"]
        # BSA475: executable, source-bound and read-only L1 work despite
        # unrelated missing scientific or release authorization.
        candidate = _safe_candidate(snapshot)
        if (action == "PROPOSE_BOUNDED_NUDGE" and candidate is not None
                and candidate["action"] == "SOURCE_AUDIT"):
            target = (state_dir / ("source-audit-" +
                                  candidate["evidenceSha256"] + ".json"))
            try:
                if target.exists():
                    audit = _read(target, 100_000)
                    if (audit.get("candidateDigest") !=
                            candidate["evidenceSha256"]
                            or audit.get("status") !=
                            "BSA475_SOURCE_SCOPE_AUDITED_NO_RELEASE_AUTHORITY"
                            or audit.get("authorizationGranted") is not False):
                        raise MonitorHold("BSA475_PRIOR_AUDIT_RECEIPT_INVALID")
                    extra["sourceAuditExecutedThisTick"] = False
                else:
                    audit = _source_scope_audit(snapshot)
                    _atomic(target, audit)
                    extra["sourceAuditExecutedThisTick"] = True
                extra["sourceAuditStatus"] = audit["status"]
                extra["sourceAuditReceipt"] = str(target)
            except (MonitorHold, OSError, ValueError, TypeError) as exc:
                extra["sourceAuditHold"] = str(exc)[:160]
                extra["sourceAuditExecutedThisTick"] = False
        request = None
        if action in ("EXTERNAL_AUTH_ONCE", "PROPOSE_BOUNDED_NUDGE"):
            request = {
                "kind": action, "reason": decision["reason"],
                "fingerprint": decision["fingerprint"],
                "createdUtc": now.isoformat(),
                "isDeliveryConfirmed": False,
                "isControllerDispatchConfirmed": False,
                "authorizesEffect": False,
            }
            request_path = state_dir / (
                "request-" + decision["fingerprint"] + ".json")
            if not request_path.exists():
                _atomic(request_path, request)
            extra["requestFile"] = str(request_path)
            extra["requestIsProposalOnly"] = True
        report = {
            **decision, **extra, "checkedUtc": now.isoformat(),
            "controllerEvidenceUtc": snapshot.get("controllerCompletedUtc"),
            "codexHistory": history[-150:],
            "headless": True, "intervalSeconds": INTERVAL,
            "usingScheduledTask": False,
            "modelEffectPending": False,
        }
    except (MonitorHold, OSError, ValueError, TypeError, KeyError) as exc:
        report = {
            "status": "BSA472_EVIDENCE_HELD",
            "errorCode": str(exc)[:160], "checkedUtc": now.isoformat(),
            "codexHistory": history[-150:],
            "authorizesEffect": False, "headless": True,
            "usingScheduledTask": False, "newScheduledTasks": 0,
            "newAcademicAdmissions": 0,
            "studentPublicationAuthorized": False,
        }
    _atomic(state_file, report)
    return report


def loop(*, interval: int = INTERVAL,
         state_dir: Path = DEFAULT_STATE, remote: bool = True) -> None:
    """One resident process; monotonic ticks, no catch-up storm or OS scheduler."""
    if interval < INTERVAL:
        raise MonitorHold("BSA472_INTERVAL_TOO_SHORT")
    with _singleflight(state_dir / "supervisor.lock"):
        deadline = time.monotonic()
        while True:
            wait = deadline - time.monotonic()
            if wait > 0:
                time.sleep(wait)
            tick(state_dir=state_dir, remote=remote)
            deadline = max(time.monotonic(), deadline + interval)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--once", action="store_true")
    mode.add_argument("--loop", action="store_true")
    parser.add_argument("--state-dir", type=Path, default=DEFAULT_STATE)
    parser.add_argument("--no-remote", action="store_true")
    args = parser.parse_args(argv)
    if args.once:
        with _singleflight(args.state_dir / "supervisor.lock"):
            result = tick(state_dir=args.state_dir,
                          remote=not args.no_remote)
        print(json.dumps(result, sort_keys=True))
        return 0 if result["status"] != "BSA472_EVIDENCE_HELD" else 3
    loop(state_dir=args.state_dir, remote=not args.no_remote)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
