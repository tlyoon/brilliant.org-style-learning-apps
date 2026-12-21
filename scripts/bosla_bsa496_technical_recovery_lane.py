"""Independent technical regression work discovery, not academic task relabelling.

The owner-authorized L1/L3 source-code lane can repair reproducible failures
of reviewed source-free regressions even when the academic queue is held.
No source PDF, provider call, model permission, scheduler, or science signoff.
"""
from __future__ import annotations

from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from app_generator.runtime.bsa449_headless_launch import (
    console_python_for_captured_child, run_captured_without_console,
)

KIND = "BSA496_VERIFIED_TECHNICAL_REGRESSION"
# Fixed, reviewed, source-free suites. Never run a command supplied by a report.
PROBES = {
    "BSA496_PREFLIGHT_RECOVERY_REGRESSION": "test_bsa495_preflight_recovery.py",
    "BSA496_SUCCESSOR_RECOVERY_REGRESSION": "test_bsa495_successor_recovery.py",
}
SHA40 = re.compile(r"[0-9a-f]{40}\Z")
SHA64 = re.compile(r"[0-9a-f]{64}\Z")


def canonical(body: dict) -> bytes:
    return json.dumps(body, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True, allow_nan=False).encode("ascii")


def digest(body: dict) -> str:
    return sha256(canonical(body)).hexdigest()


def task_id(issue: str) -> str:
    if issue not in PROBES:
        raise ValueError("BSA496_UNREVIEWED_TECHNICAL_PROBE")
    # Stable across main revisions, failure counts, and signed frontier.
    return digest({"domain": KIND, "probe": issue})


def _safe_file(root: Path, relative: str) -> Path:
    path = root / relative
    if (path.resolve() != path.absolute() or not path.is_file()
            or not 0 < path.stat().st_size <= 250000):
        raise ValueError("BSA496_UNSAFE_PROBE_SOURCE")
    return path


def _put(path: Path, value: dict) -> bool:
    """Complete fsynced, create-only publication. No overwrite or resend."""
    if (path.parent.resolve() != path.parent.absolute() or path.is_symlink()):
        raise ValueError("BSA496_UNSAFE_JOURNAL")
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = canonical(value)
    fd, temporary = tempfile.mkstemp(dir=path.parent, prefix=".bsa496-")
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(raw)
            handle.flush()
            os.fsync(handle.fileno())
        try:
            os.link(temporary, path)
        except FileExistsError:
            if (path.is_symlink() or not path.is_file()
                    or path.stat().st_size != len(raw)
                    or path.read_bytes() != raw):
                raise ValueError("BSA496_IMMUTABLE_JOURNAL_CONFLICT")
            return False
        return True
    finally:
        Path(temporary).unlink(missing_ok=True)


def _read(path: Path) -> dict:
    if (path.resolve() != path.absolute() or not path.is_file()
            or not 0 < path.stat().st_size <= 12000):
        raise ValueError("BSA496_UNSAFE_JOURNAL")
    row = json.loads(path.read_text(encoding="ascii"))
    if type(row) is not dict:
        raise ValueError("BSA496_INVALID_JOURNAL")
    return row


def validate_case(case: dict) -> None:
    """A technical case has NO academic source or candidate identity."""
    issue = case.get("observedRootCause")
    evidence = case.get("technicalRegressionEvidence")
    if (case.get("caseKind") != KIND or issue not in PROBES
            or type(evidence) is not dict
            or set(evidence) != {"probe", "testPath", "testSourceSha256",
                                 "mainSha", "exitCode", "failureCount"}
            or evidence["probe"] != issue
            or evidence["testPath"] != "tests/" + PROBES[issue]
            or not SHA64.fullmatch(str(evidence["testSourceSha256"]))
            or evidence["mainSha"] != case.get("currentProtectedMainSha")
            or not SHA40.fullmatch(str(evidence["mainSha"]))
            or type(evidence["exitCode"]) is not int or evidence["exitCode"] != 1
            or type(evidence["failureCount"]) is not int
            or not 1 <= evidence["failureCount"] <= 999
            or case.get("canonicalTaskId") != task_id(issue)
            or case.get("technicalEvidenceSha256") != digest(evidence)
            or any(case.get(key) is not None for key in (
                "originalSourceSha256", "frozenCandidateSha256",
                "sourceProofEvidenceSha256"))
            or case.get("historicalRegisteredRemedyIds") != []
            or case.get("noIdenticalRepairReplay") is not True
            or case.get("normalHandlerExecutionVerified") is not True):
        raise ValueError("BSA496_UNVERIFIED_TECHNICAL_REGRESSION_CASE")


def is_technical_case(case: dict) -> bool:
    from scripts import bosla_bsa498_verified_engineering_backlog as backlog
    return case.get("caseKind") in (KIND, backlog.KIND)


def candidate_rank(case: dict) -> tuple:
    from scripts import bosla_bsa498_verified_engineering_backlog as backlog
    if case.get("caseKind") == backlog.KIND:
        backlog.validate_case(case)
        return (2, case["engineeringBacklogEvidence"]["entry"]["priority"], case["canonicalTaskId"])
    return (1 if case.get("caseKind") == KIND else 0, 0, "")


def decision_fields(case: dict) -> dict:
    from scripts import bosla_bsa498_verified_engineering_backlog as backlog
    if case.get("caseKind") == backlog.KIND:
        return backlog.decision_fields(case)
    validate_case(case)
    return {"technicalCaseKind": KIND,
            "technicalProbePath": case["technicalRegressionEvidence"]["testPath"],
            "technicalTaskId": case["canonicalTaskId"]}


def reopen_case(owner: Path, case: dict, root: Path | None = None) -> None:
    from scripts import bosla_bsa498_verified_engineering_backlog as backlog
    if case.get("caseKind") == backlog.KIND:
        backlog.reopen_case(owner, case, root)
        return
    validate_case(case)
    evidence = case["technicalRegressionEvidence"]
    issue = evidence["probe"]
    folder = owner / "BoslaBSA496" / evidence["mainSha"]
    intent = {"mainSha": evidence["mainSha"], "probe": issue,
              "testSourceSha256": evidence["testSourceSha256"]}
    expected = {"intentSha256": digest(intent), "status": "ASSERTION_FAILED",
                "failureCount": evidence["failureCount"]}
    if (_read(folder / (issue + "-intent.json")) != intent
            or _read(folder / (issue + "-terminal.json")) != expected):
        raise ValueError("BSA496_TECHNICAL_PROBE_EVIDENCE_UNVERIFIED")
    if root is not None:
        # Historical source comes from the actual Git object, not a mutable
        # current test file or a caller-supplied source hash.
        result = run_captured_without_console(
            ["git", "show", evidence["mainSha"] + ":" + evidence["testPath"]],
            cwd=root, timeout=25)
        if (result.returncode != 0 or
                sha256(result.stdout.encode("utf-8")).hexdigest()
                 != evidence["testSourceSha256"]):
            raise ValueError("BSA496_HISTORICAL_PROBE_SOURCE_CHANGED")


def _case(evidence: dict, count: int) -> dict:
    issue = evidence["probe"]
    result = {
        "schemaVersion": 1, "caseKind": KIND,
        "currentProtectedMainSha": evidence["mainSha"],
        "academicAcceptedBefore": count,
        "canonicalTaskId": task_id(issue),
        "originalSourceSha256": None, "frozenCandidateSha256": None,
        "sourceProofEvidenceSha256": None,
        "technicalRegressionEvidence": evidence,
        "technicalEvidenceSha256": digest(evidence),
        "observedRootCause": issue,
        "dependencyClass": "ENGINEERING_REPAIR_REQUIRED",
        "nextAuthorizedAction": "REPRODUCE_SOURCE_FREE_REGRESSION_AND_REPAIR_CODE",
        "normalHandlerExecutionVerified": True,
        "historicalRegisteredRemedyIds": [],
        "requiresNewSourceCodePR": True, "noIdenticalRepairReplay": True,
        "rawModelCodeMayExecute": False, "newProviderCalls": 0,
        "newScheduledTasks": 0, "newAcademicAdmissions": 0,
        "studentPublicationAuthorized": False,
    }
    validate_case(result)
    return result


def _probe(root: Path, test: str, runner) -> tuple[str, int]:
    result = runner(
        [console_python_for_captured_child(sys.executable), "-B", "-m",
         "unittest", "discover", "-s", "tests", "-p", test],
        cwd=root, timeout=120)
    # A positive return code alone, or a 'Ran N tests' line, is NOT a
    # genuine pass. Reconcile one complete terminal unittest summary with
    # the exit status and counts. No raw output is persisted.
    output = getattr(result, "stderr", None)
    exit_code = getattr(result, "returncode", None)
    if (type(output) is not str or len(output) > 2_000_000
            or type(exit_code) is not int or exit_code not in (0, 1)):
        return "UNVERIFIED", 0
    lines = [line.strip() for line in output.splitlines() if line.strip()]
    runs = [line for line in lines if line.startswith("Ran ")]
    verdicts = [line for line in lines if re.match(r"^(?:OK|FAILED)\b", line)]
    if len(runs) != 1 or len(verdicts) != 1 or not lines or lines[-1] != verdicts[0]:
        return "UNVERIFIED", 0
    match = re.fullmatch(r"Ran ([1-9][0-9]{0,8}) tests? in [0-9]+(?:\.[0-9]+)?s", runs[0])
    if not match or lines.index(runs[0]) >= len(lines) - 1:
        return "UNVERIFIED", 0
    count = int(match.group(1))
    if any(line.startswith("ERROR:") for line in lines):
        return "UNVERIFIED", 0
    if exit_code == 0:
        passed = re.fullmatch(r"OK(?: \(skipped=([1-9][0-9]{0,8})\))?", verdicts[0])
        skipped = int(passed.group(1) or 0) if passed else count
        if (passed and skipped < count
                and not any(line.startswith("FAIL:") for line in lines)):
            return "PASSED", 0
        return "UNVERIFIED", 0
    failed = re.fullmatch(
        r"FAILED \(failures=([1-9][0-9]{0,2})(?:, skipped=([1-9][0-9]{0,8}))?\)", verdicts[0])
    if failed:
        failures = int(failed.group(1))
        skipped = int(failed.group(2) or 0)
        if failures + skipped <= count:
            return "ASSERTION_FAILED", failures
    return "UNVERIFIED", 0

def discover(*, root: Path, state_dir: Path, main: str, count: int,
             verify_head, runner=run_captured_without_console) -> dict:
    """Run each fixed probe at most once per exact head; select no model.

    The caller independently checks real current clean protected source
    before and after each test. A PRE intent without terminal stays held.
    Prior receipts are immutable, including successful probes.
    """
    if (not SHA40.fullmatch(str(main)) or type(count) is not int
            or not 0 <= count <= 429 or verify_head() is not True):
        raise ValueError("BSA496_CURRENT_PROTECTED_SOURCE_REQUIRED")
    journal = state_dir.parent / "BoslaBSA496" / main
    results = []
    created = 0
    for issue, test in PROBES.items():
        source = _safe_file(root, "tests/" + test)
        pin = sha256(source.read_bytes().replace(b'\r\n', b'\n')).hexdigest()
        intent = {"mainSha": main, "probe": issue, "testSourceSha256": pin}
        before = journal / (issue + "-intent.json")
        after = journal / (issue + "-terminal.json")
        if after.exists() or after.is_symlink():
            terminal = _read(after)
            if (_read(before) != intent or terminal.get("intentSha256") != digest(intent)
                    or set(terminal) != {"intentSha256", "status", "failureCount"}
                    or terminal.get("status") not in (
                        "PASSED", "ASSERTION_FAILED", "UNVERIFIED")
                    or type(terminal.get("failureCount")) is not int
                    or (terminal["status"] != "ASSERTION_FAILED"
                        and terminal["failureCount"] != 0)):
                raise ValueError("BSA496_TERMINAL_RECEIPT_CONTRADICTION")
        elif not _put(before, intent):
            results.append({"probe": issue, "status": "INTERRUPTED_NO_REPEAT"})
            continue
        else:
            try:
                status, failures = _probe(root, test, runner)
            except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired):
                status, failures = "UNVERIFIED", 0
            if (verify_head() is not True
                    or sha256(_safe_file(root, "tests/" + test).read_bytes().replace(b'\r\n', b'\n')).hexdigest() != pin):
                raise ValueError("BSA496_SOURCE_DRIFT_AFTER_PROBE")
            terminal = {"intentSha256": digest(intent), "status": status,
                        "failureCount": failures}
            _put(after, terminal)
        results.append({"probe": issue, "status": terminal["status"]})
        if terminal["status"] != "ASSERTION_FAILED":
            continue
        evidence = {"probe": issue, "testPath": "tests/" + test,
                    "testSourceSha256": pin, "mainSha": main, "exitCode": 1,
                    "failureCount": terminal["failureCount"]}
        row = _case(evidence, count)
        filename = "case-" + digest(row) + ".json"
        if verify_head() is not True:
            raise ValueError("BSA496_MAIN_MOVED_BEFORE_CASE_PUBLICATION")
        created += _put(state_dir / "bsa460-recovery-cases" / filename, row)
    return {"status": "BSA496_TECHNICAL_PROBES_COMPLETED",
            "checks": results, "newCases": created, "newModelRequests": 0,
            "newAcademicAdmissions": 0, "newScheduledTasks": 0,
            "newCodeWorkerStarted": False, "studentPublicationAuthorized": False}


def select_without_academic_case(*, root: Path, state_dir: Path, main: str,
                                 count: int, plan: dict, decide, read) -> tuple:
    """Re-screen technical cases without requiring any academic BSA460 case.

    A pre-existing handoff pins the sole current request, even if it is
    academic. BSA465 independently checks claims, PRs, quotas and owner role.
    """
    from app_generator.runtime import bsa465_conditional_codex_invocation as gate
    from scripts import bosla_bsa494_cross_revision_task_reconciliation as cross
    owner = state_dir.parent
    requests = owner / "BoslaBSA489" / "requests"
    if requests.resolve() != requests.absolute():
        raise ValueError("BSA496_UNSAFE_REQUEST_DIR")
    pending = []
    if requests.is_dir():
        paths = sorted(requests.glob("request-*.json"))
        if len(paths) > 256:
            raise ValueError("BSA496_UNBOUNDED_REQUESTS")
        for path in paths:
            request = read(path, limit=12000)
            if path.name != "request-" + gate.sha(request) + ".json":
                raise ValueError("BSA496_TAMPERED_REQUEST")
            if request.get("protectedMainSha") == main:
                pending.append(request["caseSha256"])
    if len(pending) > 1:
        raise ValueError("BSA496_COMPETING_CURRENT_REQUESTS")
    candidates = []
    paths = sorted((state_dir / gate.PROTECTED_CASE_DIR).glob("case-*.json"))
    if len(paths) > 256:
        raise ValueError("BSA496_UNBOUNDED_CASES")
    for path in paths:
        row = read(path, limit=12000)
        key = gate.sha(row)
        if path.name != "case-" + key + ".json":
            raise ValueError("BSA496_TAMPERED_CASE")
        if (not is_technical_case(row)
                or row.get("currentProtectedMainSha") != main
                or row.get("academicAcceptedBefore") != count
                or (pending and key != pending[0])):
            continue
        reopen_case(owner, row, root)
        history = cross.inspect(owner_state=owner, main_sha=main,
                                case_sha=key, root=root)
        if history.get("status") not in (cross.DISTINCT_OK, cross.NO_PRIOR):
            continue
        repair = {"casePath": str(path), "caseSha256": key,
                  "cause": row["observedRootCause"],
                  "normalRegisteredHandlerExecuted": True,
                  "engineeringTaskPrepared": True,
                  "dependencyClass": row["dependencyClass"],
                  "newAcademicAdmissions": 0, "studentPublicationAuthorized": False}
        selected = decide(repair)
        if (selected.get("caseSha256") == key
                and selected.get("sourceMainSha") == main
                and selected.get("status") in (gate.STATUS_READY, gate.STATUS_DISABLED)
                and selected.get("codexLaunchPerformed") is False
                and selected.get("newAcademicAdmissions") == 0
                and selected.get("studentPublicationAuthorized") is False):
            candidates.append((candidate_rank(row), selected, row.get("caseKind")))
    if not candidates:
        return plan, {"status": "BSA496_NO_ELIGIBLE_TECHNICAL_CASE",
                      "newCodeWorkerStarted": False, "newModelRequests": 0}
    _, chosen, chosen_kind = min(candidates, key=lambda item: (item[0], item[1]["caseSha256"]))
    from scripts import bosla_bsa498_verified_engineering_backlog as backlog
    selected_status = ("BSA498_VERIFIED_BACKLOG_CASE_SELECTED"
                       if chosen_kind == backlog.KIND
                       else "BSA496_VERIFIED_TECHNICAL_CASE_SELECTED")
    return chosen, {"status": selected_status,
                    "selectedCaseSha256": chosen["caseSha256"],
                    "newCodeWorkerStarted": False, "newModelRequests": 0}
