"""Reviewed engineering backlog: genuine unmet objectives, not invented faults.

This is a deterministic intake for protected source review objectives. It never
runs a model, accepts a raw prompt, grants permission, or changes a scheduler.
Only typed, bounded evidence can produce a non-authorizing L1/L3 repair case.
"""
from __future__ import annotations

import ast
from hashlib import sha256
import json
from pathlib import Path
import re
from types import SimpleNamespace

from app_generator.runtime.bsa449_headless_launch import run_captured_without_console

KIND = "BSA498_REVIEWED_ENGINEERING_BACKLOG"
POLICY = "docs/bosla_bsa498_engineering_backlog_policy.json"
PROJECT = "tlyoon/brilliant.org-style-learning-apps"
MAX_TASKS = 24
SEED_SOURCE = "scripts/bosla_bsa496_technical_recovery_lane.py"
SEED_TEST = "tests/test_bsa496_technical_recovery_lane.py"
SHA40 = re.compile(r"[0-9a-f]{40}\Z")
SHA64 = re.compile(r"[0-9a-f]{64}\Z")
SYMBOL = re.compile(r"[A-Za-z_][A-Za-z0-9_]{0,79}\Z")
CALL = re.compile(r"[A-Za-z_][A-Za-z0-9_]{0,79}(?:\.[A-Za-z_][A-Za-z0-9_]{0,79}){0,3}\Z")
SOURCE = re.compile(r"app_generator/validation/[a-z][a-z0-9_]{0,100}\.py\Z")
TEST = re.compile(r"tests/test_[a-z][a-z0-9_]{0,100}\.py\Z")
FORBIDDEN = ("authoriz", "credential", "signer", "signing", "secret", "permission",
             "authentic", "admission", "approval", "bsa415", "policy", "reviewer")
POLICY_FLAGS = {
    "schemaVersion": 1, "project": PROJECT, "mode": "protected-reviewed-backlog",
    "maxTasks": MAX_TASKS, "requiresCurrentCleanProtectedMain": True,
    "requiresIndependentObjectiveEvidence": True, "modelAuthorizationGranted": False,
    "protectedMergeAuthorized": False, "academicAuthorizationGranted": False,
    "newSchedulerAuthorized": False, "studentPublicationAuthorized": False,
    "rawExternalInstructionsAllowed": False, "replayUnknownSendAllowed": False,
}


def _technical():
    from scripts import bosla_bsa496_technical_recovery_lane as technical
    return technical


def _digest(value):
    return _technical().digest(value)


def _normal(data: bytes) -> bytes:
    return data.replace(b"\r\n", b"\n")


def validate_entry(entry: dict) -> None:
    if type(entry) is not dict or type(entry.get("priority")) is not int or not 1 <= entry["priority"] <= 100:
        raise ValueError("BSA498_INVALID_BACKLOG_PRIORITY")
    kind = entry.get("kind")
    if kind == "PROBE_SUMMARY_INTEGRITY":
        if (set(entry) != {"kind", "sourcePath", "testPath", "priority"}
                or entry["sourcePath"] != SEED_SOURCE or entry["testPath"] != SEED_TEST):
            raise ValueError("BSA498_INVALID_REVIEWED_PROBE_OBJECTIVE")
    elif kind == "REQUIRED_VALIDATION_CALL":
        # Generic data-only reviewed objectives: no arbitrary code, commands,
        # free text, protected policy paths or authorization/signer targets.
        if (set(entry) != {"kind", "sourcePath", "testPath", "priority", "function", "requiredCall"}
                or not SOURCE.fullmatch(str(entry["sourcePath"]))
                or not TEST.fullmatch(str(entry["testPath"]))
                or not SYMBOL.fullmatch(str(entry["function"]))
                or not CALL.fullmatch(str(entry["requiredCall"]))
                or any(word in (entry["sourcePath"] + entry["testPath"] + entry["function"] +
                               entry["requiredCall"]).lower() for word in FORBIDDEN)):
            raise ValueError("BSA498_UNSAFE_DECLARATIVE_OBJECTIVE")
    else:
        raise ValueError("BSA498_UNKNOWN_REVIEWED_OBJECTIVE")


def task_id(entry: dict) -> str:
    validate_entry(entry)
    # Identity is semantic, not the source revision, priority, test filename,
    # task label or new receipt. Renaming/reprioritizing cannot replay a Send.
    identity = {key: entry[key] for key in ("kind", "sourcePath", "function", "requiredCall")
                if key in entry}
    return _digest({"domain": KIND, "objective": identity})


def issue(entry: dict) -> str:
    return "BSA498_BACKLOG_" + task_id(entry)[:32]


def policy_entries(raw: bytes) -> list[dict]:
    obj = json.loads(raw)
    if (type(obj) is not dict or set(obj) != set(POLICY_FLAGS) | {"tasks"}
            or any(type(obj[k]) is not type(v) or obj[k] != v for k, v in POLICY_FLAGS.items())
            or type(obj["tasks"]) is not list or len(obj["tasks"]) > MAX_TASKS):
        raise ValueError("BSA498_PROTECTED_BACKLOG_POLICY_INVALID")
    for entry in obj["tasks"]:
        validate_entry(entry)
    keys = [task_id(entry) for entry in obj["tasks"]]
    if len(keys) != len(set(keys)):
        raise ValueError("BSA498_DUPLICATE_SEMANTIC_BACKLOG_OBJECTIVE")
    return sorted(obj["tasks"], key=lambda x: (x["priority"], task_id(x)))


def _git_bytes(root: Path, main: str, path: str) -> bytes:
    if not SHA40.fullmatch(main):
        raise ValueError("BSA498_INVALID_PROTECTED_HEAD")
    # Call only with fixed policy/validated source paths; never user commands.
    result = run_captured_without_console(
        ["git", "show", main + ":" + path], cwd=root, timeout=25)
    if result.returncode or not isinstance(result.stdout, str):
        raise ValueError("BSA498_GIT_EVIDENCE_UNAVAILABLE")
    data = _normal(result.stdout.encode("utf-8"))
    if not 0 < len(data) <= 250000:
        raise ValueError("BSA498_GIT_EVIDENCE_SIZE")
    return data


def _current_bytes(root: Path, main: str, path: str) -> bytes:
    actual = _normal(_technical()._safe_file(root, path).read_bytes())
    if actual != _git_bytes(root, main, path):
        raise ValueError("BSA498_CURRENT_GIT_BLOB_MISMATCH")
    return actual


def _observe(entry: dict, source: bytes, root: Path) -> dict:
    """Read-only independent capability inspection; never execute arbitrary code."""
    validate_entry(entry)
    if entry["kind"] == "PROBE_SUMMARY_INTEGRITY":
        technical = _technical()
        if Path(technical.__file__).resolve() != (root / SEED_SOURCE).resolve():
            raise ValueError("BSA498_WRONG_IMPORTED_PROBE_IMPLEMENTATION")
        # Fixed synthetic stdout/stderr summaries passed to the real production
        # classifier with a non-executing runner; no model or external command.
        cases = {
            "genuinePass": "Ran 8 tests in 0.1s\n\nOK\n",
            "allSkipped": "Ran 8 tests in 0.1s\n\nOK (skipped=8)\n",
            "contradictory": "Ran 8 tests in 0.1s\n\nFAILED (failures=1)\n",
        }
        return {key: technical._probe(root, "test_bsa495_preflight_recovery.py",
                    lambda *_a, **_kw: SimpleNamespace(returncode=0, stderr=summary))[0]
                for key, summary in cases.items()}
    try:
        tree = ast.parse(source.decode("utf-8"))
    except (SyntaxError, UnicodeError) as exc:
        raise ValueError("BSA498_UNVERIFIABLE_VALIDATION_SOURCE") from exc
    functions = [node for node in tree.body
                 if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
                 and node.name == entry["function"]]
    if len(functions) != 1:
        return {"functionPresent": False, "requiredCallPresent": False}
    matches = []
    # Only the function's own body, not an unrelated nested function/class.
    pending = list(functions[0].body)
    while pending:
        node = pending.pop()
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
            continue
        if isinstance(node, ast.Call):
            expr = node.func
            parts = []
            while isinstance(expr, ast.Attribute):
                parts.append(expr.attr)
                expr = expr.value
            if isinstance(expr, ast.Name):
                matches.append(".".join([expr.id] + list(reversed(parts))))
        pending.extend(ast.iter_child_nodes(node))
    return {"functionPresent": True, "requiredCallPresent": entry["requiredCall"] in matches}


def _assessment(entry: dict, obs: dict) -> str:
    if type(obs) is not dict:
        raise ValueError("BSA498_MALFORMED_OBJECTIVE_EVIDENCE")
    if entry["kind"] == "PROBE_SUMMARY_INTEGRITY":
        if set(obs) != {"genuinePass", "allSkipped", "contradictory"} or any(
                value not in ("PASSED", "UNVERIFIED", "ASSERTION_FAILED") for value in obs.values()):
            raise ValueError("BSA498_MALFORMED_PROBE_EVIDENCE")
        if obs["genuinePass"] != "PASSED":
            return "UNVERIFIED"
        return "SATISFIED" if obs["allSkipped"] == obs["contradictory"] == "UNVERIFIED" else "OPEN"
    if (set(obs) != {"functionPresent", "requiredCallPresent"}
            or any(type(v) is not bool for v in obs.values())
            or (not obs["functionPresent"] and obs["requiredCallPresent"])):
        raise ValueError("BSA498_MALFORMED_AST_EVIDENCE")
    if not obs["functionPresent"]:
        return "UNVERIFIED"
    return "SATISFIED" if obs["requiredCallPresent"] else "OPEN"


def _intent(main: str, entry: dict, policy_sha: str, source_sha: str, test_sha: str) -> dict:
    return {"mainSha": main, "taskId": task_id(entry), "entry": entry,
            "policySha256": policy_sha, "sourceSha256": source_sha, "testSha256": test_sha}


def _evidence(intent: dict, observation: dict) -> dict:
    return {**intent, "observation": observation, "assessment": "OPEN"}


def validate_case(case: dict) -> None:
    evidence = case.get("engineeringBacklogEvidence")
    if (case.get("caseKind") != KIND or type(evidence) is not dict
            or set(evidence) != {"mainSha", "taskId", "entry", "policySha256",
                                "sourceSha256", "testSha256", "observation", "assessment"}):
        raise ValueError("BSA498_UNVERIFIED_BACKLOG_CASE")
    entry = evidence["entry"]
    validate_entry(entry)
    if (evidence["mainSha"] != case.get("currentProtectedMainSha")
            or not SHA40.fullmatch(str(evidence["mainSha"]))
            or any(not SHA64.fullmatch(str(evidence[k])) for k in ("policySha256", "sourceSha256", "testSha256"))
            or evidence["taskId"] != task_id(entry)
            or case.get("canonicalTaskId") != task_id(entry)
            or case.get("observedRootCause") != issue(entry)
            or case.get("technicalEvidenceSha256") != _digest(evidence)
            or evidence["assessment"] != "OPEN" or _assessment(entry, evidence["observation"]) != "OPEN"
            or any(case.get(k) is not None for k in ("originalSourceSha256", "frozenCandidateSha256",
                                                      "sourceProofEvidenceSha256"))
            or case.get("historicalRegisteredRemedyIds") != []
            or case.get("noIdenticalRepairReplay") is not True
            or case.get("normalHandlerExecutionVerified") is not True):
        raise ValueError("BSA498_UNVERIFIED_BACKLOG_CASE")


def _case(evidence: dict, count: int) -> dict:
    entry = evidence["entry"]
    row = {
        "schemaVersion": 1, "caseKind": KIND, "currentProtectedMainSha": evidence["mainSha"],
        "academicAcceptedBefore": count, "canonicalTaskId": task_id(entry),
        "originalSourceSha256": None, "frozenCandidateSha256": None,
        "sourceProofEvidenceSha256": None, "engineeringBacklogEvidence": evidence,
        "technicalEvidenceSha256": _digest(evidence), "observedRootCause": issue(entry),
        "dependencyClass": "ENGINEERING_REPAIR_REQUIRED",
        "nextAuthorizedAction": "IMPLEMENT_REVIEWED_UNMET_ENGINEERING_OBJECTIVE",
        "normalHandlerExecutionVerified": True, "historicalRegisteredRemedyIds": [],
        "requiresNewSourceCodePR": True, "noIdenticalRepairReplay": True,
        "rawModelCodeMayExecute": False, "newProviderCalls": 0, "newScheduledTasks": 0,
        "newAcademicAdmissions": 0, "studentPublicationAuthorized": False,
    }
    validate_case(row)
    return row


def _paths(owner: Path, intent: dict) -> tuple[Path, Path]:
    folder = owner / "BoslaBSA498" / intent["mainSha"]
    return (folder / (intent["taskId"] + "-intent.json"),
            folder / (intent["taskId"] + "-terminal.json"))


def reopen_case(owner: Path, case: dict, root: Path | None = None, *, live=False) -> None:
    """Reopen durable evidence; verify historic Git policy/source at real effect gates."""
    validate_case(case)
    technical = _technical()
    e = case["engineeringBacklogEvidence"]
    intent = {k: e[k] for k in ("mainSha", "taskId", "entry", "policySha256", "sourceSha256", "testSha256")}
    before, after = _paths(owner, intent)
    expected = {"intentSha256": _digest(intent), "assessment": "OPEN", "observation": e["observation"]}
    if technical._read(before) != intent or technical._read(after) != expected:
        raise ValueError("BSA498_ORIGINAL_BACKLOG_EVIDENCE_MISMATCH")
    if live and root is None:
        raise ValueError("BSA498_CURRENT_ROOT_REQUIRED")
    if root is not None:
        get = _current_bytes if live else _git_bytes
        policy = get(root, e["mainSha"], POLICY)
        source = get(root, e["mainSha"], e["entry"]["sourcePath"])
        test = get(root, e["mainSha"], e["entry"]["testPath"])
        if (sha256(policy).hexdigest() != e["policySha256"]
                or e["entry"] not in policy_entries(policy)
                or sha256(source).hexdigest() != e["sourceSha256"]
                or sha256(test).hexdigest() != e["testSha256"]):
            raise ValueError("BSA498_HISTORICAL_BACKLOG_SOURCE_CHANGED")
        if live and (_observe(e["entry"], source, root) != e["observation"]):
            raise ValueError("BSA498_LIVE_BACKLOG_OBJECTIVE_CHANGED")


def discover(*, root: Path, state_dir: Path, main: str, count: int, verify_head) -> dict:
    """One bounded, deterministic discovery per protected head and objective."""
    if (not SHA40.fullmatch(str(main)) or type(count) is not int or not 0 <= count <= 429
            or verify_head() is not True):
        raise ValueError("BSA498_CURRENT_PROTECTED_SOURCE_REQUIRED")
    technical = _technical()
    raw = _current_bytes(root, main, POLICY)
    entries = policy_entries(raw)
    rows, created = [], 0
    for entry in entries:
        if verify_head() is not True:
            raise ValueError("BSA498_MAIN_DRIFT_BEFORE_DISCOVERY")
        source = _current_bytes(root, main, entry["sourcePath"])
        # Target test must be reviewed, tracked and have real bytes; does not
        # need to fail to admit a reviewed unmet capability.
        test = _current_bytes(root, main, entry["testPath"])
        intent = _intent(main, entry, sha256(raw).hexdigest(), sha256(source).hexdigest(),
                         sha256(test).hexdigest())
        before, after = _paths(state_dir.parent, intent)
        if after.exists() or after.is_symlink():
            terminal = technical._read(after)
            if (technical._read(before) != intent or set(terminal) != {"intentSha256", "assessment", "observation"}
                    or terminal["intentSha256"] != _digest(intent)
                    or terminal["assessment"] != _assessment(entry, terminal["observation"])):
                raise ValueError("BSA498_IMMUTABLE_BACKLOG_JOURNAL_CONTRADICTION")
        elif not technical._put(before, intent):
            rows.append({"taskId": intent["taskId"], "status": "INTERRUPTED_NO_REPEAT"})
            continue
        else:
            obs = _observe(entry, source, root)
            assessment = _assessment(entry, obs)
            if (verify_head() is not True or _current_bytes(root, main, POLICY) != raw
                    or _current_bytes(root, main, entry["sourcePath"]) != source
                    or _current_bytes(root, main, entry["testPath"]) != test):
                raise ValueError("BSA498_SOURCE_DRIFT_AFTER_DISCOVERY")
            terminal = {"intentSha256": _digest(intent), "assessment": assessment, "observation": obs}
            technical._put(after, terminal)
        rows.append({"taskId": intent["taskId"], "status": terminal["assessment"]})
        if terminal["assessment"] != "OPEN":
            continue
        if verify_head() is not True:
            raise ValueError("BSA498_MAIN_MOVED_BEFORE_CASE_PUBLICATION")
        row = _case(_evidence(intent, terminal["observation"]), count)
        created += technical._put(state_dir / "bsa460-recovery-cases" /
                                  ("case-" + _digest(row) + ".json"), row)
    return {"status": "BSA498_REVIEWED_BACKLOG_DISCOVERY_COMPLETED",
            "checks": rows, "newCases": created,
            "newCodeWorkerStarted": False, "newModelRequests": 0,
            "newAcademicAdmissions": 0, "newScheduledTasks": 0, "studentPublicationAuthorized": False}


def decision_fields(case: dict) -> dict:
    validate_case(case)
    return {"technicalCaseKind": KIND, "technicalTaskId": case["canonicalTaskId"],
            "technicalBacklogEntry": case["engineeringBacklogEvidence"]["entry"],
            "technicalPolicyPath": POLICY}


def prompt_for(status: dict) -> str:
    entry = status.get("technicalBacklogEntry")
    validate_entry(entry)
    if (status.get("technicalCaseKind") != KIND or status.get("technicalTaskId") != task_id(entry)
            or status.get("issue") != issue(entry) or status.get("technicalPolicyPath") != POLICY):
        raise ValueError("BSA498_UNVERIFIED_BACKLOG_PROMPT")
    if entry["kind"] == "PROBE_SUMMARY_INTEGRITY":
        objective = ("Improve only the source-free unittest summary classifier in _probe: "
                     "require a consistent successful summary and at least one actually executed test; "
                     "all-skipped and contradictory exit-zero summaries are UNVERIFIED. "
                     "Keep actual positive pass, genuine assertion failure and environmental hold behavior. "
                     "Add adversarial tests for each case. Never change journal, replay or authorization gates.")
    else:
        objective = ("Implement the reviewed missing validation capability in " + entry["function"] +
                     " through a real call to " + entry["requiredCall"] +
                     ". Verify its meaningful behavior with adversarial tests, not a dummy call.")
    return ("Independently reviewed source-free engineering objective, NOT the quarantined A107 case. "
            + objective + " Only proposed edits to " + entry["sourcePath"] + " and " + entry["testPath"] +
            " are in scope; do not modify the backlog policy, credentials, merge or authorization paths. "
            "Stable task ID: " + task_id(entry) + ".\n")
