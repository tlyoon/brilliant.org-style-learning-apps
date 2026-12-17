"""BSA491: independent resident L3 consumer; no extra Windows scheduler.

This is not the old BSA400/449 no-Codex task, a scientific reviewer or an
authorization by itself. An owner-context pythonw.exe --loop process rechecks
original BSA489 handoffs and dynamically reloads the BSA490 worker after a
verified clean GitHub main refresh. It never loops on a model Send: a completed
or uncertain same-case attempt is reconciled, not retried. A process must
actually be launched and observed before autonomy may be claimed.
"""
from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timezone
import importlib
import json
import os
from pathlib import Path
import sys
import tempfile
import time

from scripts import bosla_portable_development_governor as governor

ROOT = Path(__file__).resolve().parents[1]
OWNER_STATE = Path(os.environ.get(
    "LOCALAPPDATA", str(Path.home() / "AppData" / "Local"))) / "Microvid"
STATE = OWNER_STATE / "BoslaBSA491"
INTERVAL = 900


class ResidentHold(ValueError):
    """No verified independent L3 execution; do not impersonate progress."""


def _atomic(state: Path, value: dict) -> None:
    if state.is_symlink() or state.parent.is_symlink():
        raise ResidentHold("BSA491_UNSAFE_OWNER_STATE")
    state.mkdir(parents=True, exist_ok=True)
    dest = state / "last.json"
    if dest.is_symlink():
        raise ResidentHold("BSA491_UNSAFE_RESIDENT_RECEIPT")
    fd, temp = tempfile.mkstemp(dir=state, prefix=".bsa491-")
    try:
        with os.fdopen(fd, "w", encoding="utf8") as out:
            json.dump(value, out, ensure_ascii=True, sort_keys=True)
            out.write("\n")
            out.flush()
            os.fsync(out.fileno())
        os.replace(temp, dest)
    finally:
        Path(temp).unlink(missing_ok=True)


def _read(path: Path) -> dict | None:
    if not path.exists() and not path.is_symlink():
        return None
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 20000:
        raise ResidentHold("BSA491_UNSAFE_PRIOR_RECEIPT")
    try:
        obj = json.loads(path.read_text(encoding="utf8"))
    except (ValueError, OSError) as exc:
        raise ResidentHold("BSA491_MALFORMED_PRIOR_RECEIPT") from exc
    if type(obj) is not dict:
        raise ResidentHold("BSA491_NONOBJECT_PRIOR_RECEIPT")
    return obj


def _current_request(owner: Path, main: str) -> str | None:
    folder = owner / "BoslaBSA489" / "requests"
    if folder.is_symlink():
        raise ResidentHold("BSA491_UNSAFE_HANDOFF_DIRECTORY")
    if not folder.is_dir():
        return None
    paths = list(folder.glob("request-*.json"))
    if len(paths) > 256:
        raise ResidentHold("BSA491_UNBOUNDED_HANDOFFS")
    current = []
    for path in paths:
        if path.is_symlink() or not path.is_file() or path.stat().st_size > 12000:
            raise ResidentHold("BSA491_UNSAFE_HANDOFF")
        try:
            entry = json.loads(path.read_text(encoding="utf8"))
        except (UnicodeError, OSError, ValueError) as exc:
            raise ResidentHold("BSA491_UNREADABLE_HANDOFF") from exc
        if type(entry) is not dict:
            raise ResidentHold("BSA491_MALFORMED_HANDOFF")
        if entry.get("protectedMainSha") == main:
            current.append(entry.get("caseSha256"))
    if not current:
        return None
    if len(current) != 1 or type(current[0]) is not str or len(current[0]) != 64:
        raise ResidentHold("BSA491_AMBIGUOUS_CURRENT_HANDOFF")
    return current[0]


def tick(*, root: Path = ROOT, owner_state: Path = OWNER_STATE,
         state: Path = STATE, consumer=None,
         current_main: str | None = None) -> dict:
    """Exactly one independent resident cycle. No terminal and no new task."""
    now = datetime.now(timezone.utc).isoformat()
    result = {
        "schemaVersion": 1, "checkedAtUtc": now,
        "status": "BSA491_L3_IDLE_NO_SOURCE_BOUND_REQUEST",
        "newCodeWorkerStarted": False, "newScheduledTasks": 0,
        "newAcademicAdmissions": 0, "protectedMergeAuthorized": False,
        "studentPublicationAuthorized": False,
    }
    try:
        if consumer is None and (os.name != "nt"
                                or Path(sys.executable).name.casefold()
                                   != "pythonw.exe"):
            raise ResidentHold("BSA491_OWNER_CONTEXT_PYTHONW_REQUIRED")
        if current_main is None:
            source = governor.git_reconcile(root, fetch=False)
            current_main = source["mainSha"]
            if (source.get("localSha") != current_main
                    or source.get("branch") not in ("main", "")):
                raise ResidentHold("BSA491_REPO_REFRESH_PENDING")
        case_sha = _current_request(owner_state, current_main)
        if case_sha is not None:
            if consumer is None:
                # BSA493 is a historical, source-bound read/reconciliation,
                # not a creative worker. No model may be sent or resent by
                # this path. The resident reloads this *separate* module on
                # each tick even when its original BSA491 process is old.
                from scripts import bosla_bsa493_historical_uncertain_codex_recovery
                importlib.invalidate_caches()
                historical = importlib.reload(
                    bosla_bsa493_historical_uncertain_codex_recovery)
                classification = historical.reconcile(
                    owner_state=owner_state, case_sha=case_sha,
                    main_sha=current_main)
                stage = classification.get("status")
                if stage == "BSA493_AGED_UNCERTAIN_CODEX_DEFERRED_NO_RESEND":
                    result.update(
                        status="BSA491_OLD_UNKNOWN_CODEX_SEND_DEFERRED_NO_REPLAY",
                        caseSha256=case_sha,
                        originalClaimSha256=classification["claimSha256"],
                        reconciliationSha256=classification["reconciliationSha256"],
                        mayReplayOriginalCase=False,
                        nextSafeAction="SELECT_DIFFERENT_VERIFIED_SOURCE_BOUND_TASK",
                        modelExecution=None, newCodeWorkerStarted=False,
                    )
                    _atomic(state, result)
                    return result
                if stage in (
                        "BSA493_ORIGINAL_CODEX_PROCESS_STILL_ACTIVE",
                        "BSA493_ORIGINAL_OUTCOME_TOO_RECENT_TO_DEFER",
                        "BSA493_ORIGINAL_SEND_ALREADY_HAS_TERMINAL_RECEIPT"):
                    result.update(
                        status="BSA491_OLD_CODEX_CASE_REQUIRES_REVIEW_NO_REPLAY",
                        caseSha256=case_sha, reason=stage,
                        mayReplayOriginalCase=False,
                        newCodeWorkerStarted=False,
                    )
                    _atomic(state, result)
                    return result
            prev = _read(owner_state / "BoslaBSA490" / "last.json")
            if (prev and prev.get("sourceMainSha") == current_main
                    and prev.get("caseSha256") == case_sha
                    and prev.get("status") ==
                        "BSA490_CROSS_HEAD_TASK_QUARANTINED_NO_SEND"
                    and prev.get("mayReplay") is False):
                result.update(
                    status="BSA491_CROSS_HEAD_CANONICAL_TASK_QUARANTINED",
                    caseSha256=case_sha,
                    canonicalTaskId=prev.get("canonicalTaskId"),
                    mayReplayOriginalCase=False,
                    reconciliationSha256=prev.get("reconciliationSha256"),
                    nextSafeAction="SELECT_DIFFERENT_VERIFIED_SOURCE_BOUND_TASK")
            elif (prev and prev.get("sourceMainSha") == current_main
                    and prev.get("caseSha256") == case_sha
                    and prev.get("mayReplay") is False):
                result.update(
                    status="BSA491_PREVIOUS_L3_SEND_NOT_REPLAYED",
                    caseSha256=case_sha)
            else:
                # Reload ONLY after source is proved current. This permits
                # this already running independent resident to pick up a
                # protected-main BSA490 correction without a second scheduler.
                if consumer is None:
                    from scripts import bosla_bsa490_independent_l3_executor
                    importlib.invalidate_caches()
                    worker = importlib.reload(bosla_bsa490_independent_l3_executor)
                    consumer = worker.run_once
                outcome = consumer(root=root, owner_state=owner_state)
                if type(outcome) is not dict:
                    raise ResidentHold("BSA491_L3_WORKER_UNVERIFIED_OUTCOME")
                host = outcome.get("hostObservation")
                real = (type(host) is dict
                        and host.get("modelProcessStarted") is True
                        and host.get("quietHostObserved") is True
                        and outcome.get("modelExitCode") == 0)
                quarantined = (
                    outcome.get("status") ==
                    "BSA490_CROSS_HEAD_TASK_QUARANTINED_NO_SEND")
                result.update(
                    status=("BSA491_CROSS_HEAD_CANONICAL_TASK_QUARANTINED"
                            if quarantined else
                            ("BSA491_REAL_L3_CODE_WORKER_COMPLETED"
                             if real else "BSA491_L3_WORKER_FAILED_OR_HELD")),
                    caseSha256=case_sha,
                    canonicalTaskId=(outcome.get("canonicalTaskId")
                                     if quarantined else None),
                    mayReplayOriginalCase=(False if quarantined else None),
                    reconciliationSha256=(outcome.get("reconciliationSha256")
                                          if quarantined else None),
                    nextSafeAction=(outcome.get("nextSafeAction")
                                    if quarantined else None),
                    newCodeWorkerStarted=bool(real),
                    modelExecution=outcome.get("modelExecution"),
                    hostQuietObserved=(type(host) is dict
                                       and host.get("quietHostObserved") is True),
                )
    except Exception as exc:
        result.update(
            status="BSA491_L3_BOUNDED_HOLD",
            reason=(str(exc)[:125] if type(exc).__name__ in
                    ("ResidentHold", "L3ConsumeHold") else type(exc).__name__),
            newCodeWorkerStarted=False)
    _atomic(state, result)
    return result


@contextmanager
def _singleflight(path: Path):
    """Real OS lock for one resident; not a stale PID receipt."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_symlink():
        raise ResidentHold("BSA491_UNSAFE_RESIDENT_LOCK")
    with path.open("a+b") as stream:
        stream.seek(0, 2)
        if stream.tell() == 0:
            stream.write(b"0")
            stream.flush()
        stream.seek(0)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        try:
            yield
        finally:
            stream.seek(0)
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl
                fcntl.flock(stream, fcntl.LOCK_UN)


def main(argv: list[str] | None = None) -> int:
    import argparse
    cli = argparse.ArgumentParser(description=__doc__)
    group = cli.add_mutually_exclusive_group(required=True)
    group.add_argument("--once", action="store_true")
    group.add_argument("--loop", action="store_true")
    options = cli.parse_args(argv)
    if os.name != "nt" or Path(sys.executable).name.casefold() != "pythonw.exe":
        raise ResidentHold("BSA491_NATIVE_OWNER_PYTHONW_ONLY")
    with _singleflight(STATE / "supervisor.lock"):
        if options.once:
            reply = tick()
            return 0 if reply["status"] in (
                "BSA491_L3_IDLE_NO_SOURCE_BOUND_REQUEST",
                "BSA491_PREVIOUS_L3_SEND_NOT_REPLAYED",
                "BSA491_REAL_L3_CODE_WORKER_COMPLETED") else 3
        next_tick = time.monotonic()
        while True:
            delay = next_tick - time.monotonic()
            if delay > 0:
                time.sleep(delay)
            tick()
            next_tick = max(time.monotonic(), next_tick + INTERVAL)


if __name__ == "__main__":
    raise SystemExit(main())
