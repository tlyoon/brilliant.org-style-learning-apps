"""Bounded historical retry of genuinely no-model native host preflights.

Reuses BSA484/BSA488's exact version-only observer. A preflight is not a
model Send. A genuine pre-launch failure or fully observed unattributed
foreground change may be retried, but an uncertain launch, incomplete
inventory, popup, unverified process or changed binaries never may.
No authority, model claims, science or scheduler are created here.
"""
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import re

MAX_ATTEMPTS = 3
COOLDOWN = timedelta(minutes=15)
PRELAUNCH = frozenset((
    "BSA484_REAL_INPUT_DESKTOP_OBSERVER_UNAVAILABLE",
    "BSA484_FOREGROUND_UNAVAILABLE_BEFORE_LAUNCH",
))
RETRYABLE = frozenset(("PRELAUNCH_NO_EFFECT", "UNATTRIBUTED_FOREGROUND_CHANGE"))
HEX40 = re.compile(r"[0-9a-f]{40}\Z")


class PreflightRecoveryHold(ValueError):
    """Incomplete, invalid or unsafe historical recovery evidence."""


def _stamp(value):
    try:
        parsed = datetime.fromisoformat(value)
    except (TypeError, ValueError) as exc:
        raise PreflightRecoveryHold("BSA495_BAD_TIMESTAMP") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise PreflightRecoveryHold("BSA495_BAD_TIMESTAMP")
    return parsed.astimezone(timezone.utc)


def _read(path):
    if path.is_symlink() or not path.is_file() or not 0 < path.stat().st_size <= 12000:
        raise PreflightRecoveryHold("BSA495_UNSAFE_ATTEMPT_JOURNAL")
    try:
        result = json.loads(path.read_text(encoding="utf8"))
    except (OSError, ValueError, UnicodeError) as exc:
        raise PreflightRecoveryHold("BSA495_INVALID_ATTEMPT_JOURNAL") from exc
    if type(result) is not dict:
        raise PreflightRecoveryHold("BSA495_INVALID_ATTEMPT_JOURNAL")
    return result


def _write(path, value):
    # Never overwrite a previous effect intent or terminal observation.
    try:
        with path.open("x", encoding="utf8") as handle:
            json.dump(value, handle, sort_keys=True, ensure_ascii=True, allow_nan=False)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
    except FileExistsError as exc:
        raise PreflightRecoveryHold("BSA495_CONCURRENT_OR_UNCERTAIN_ATTEMPT") from exc


def observation_disposition(observed):
    """Classify only complete evidence, not a bare optimistic status."""
    if type(observed) is not dict:
        return "UNVERIFIED_OBSERVATION"
    if (observed.get("ownedVisibleWindowCount", 0) not in (0, None)
            or observed.get("cliOrDescendantTookFocus") is True):
        return "OWNED_WINDOW_OR_FOCUS_SAFETY_HOLD"
    if observed.get("childInventoryComplete") is False:
        return "INCOMPLETE_DESCENDANT_INVENTORY_HOLD"
    # A no-Send version test with independently complete observations but
    # unattributed foreground movement is not a PASS. A new bounded test later
    # might succeed. Never use this disposition for ambiguous process state.
    if (observed.get("status") == "BSA484_ACTUAL_INPUT_DESKTOP_NOT_ACCEPTED"
            and observed.get("observedInputDesktop") == "Default"
            and observed.get("foregroundInitiallyPresent") is True
            and type(observed.get("sampleCount")) is int
            and observed["sampleCount"] >= 5
            and observed.get("foregroundChanged") is True
            and type(observed.get("ownedVisibleWindowCount")) is int
            and observed["ownedVisibleWindowCount"] == 0
            and observed.get("cliOrDescendantTookFocus") is False
            and observed.get("childInventoryComplete") is True
            and observed.get("sourceBinaryHashesMatched") is True
            and observed.get("onlyVersionFlagExecuted") is True
            and observed.get("launchedWithoutShell") is True
            and observed.get("windowsCreateNoWindow") is True
            and type(observed.get("exitCode")) is int
            and observed["exitCode"] == 0
            and observed.get("noModelRequest") is True
            and observed.get("codexInvoked") is False
            and observed.get("independentWitnessVerified") is False
            and observed.get("realModelSendQuietHostAccepted") is False):
        return "UNATTRIBUTED_FOREGROUND_CHANGE"
    return "UNVERIFIED_OR_UNSAFE_VERSION_OBSERVATION"


def _scope(main, node, codex, number):
    return {"schemaVersion": 1, "sourceMainSha": main, "nodeSha256": node,
            "codexJsSha256": codex, "attempt": number, "modelRequests": 0,
            "modelSendAuthorized": False, "newAcademicAdmissions": 0,
            "studentPublicationAuthorized": False, "newScheduledTasks": 0}


def begin(*, state, main, node, codex, now):
    """Return next attempt intent or the original bounded hold/terminal result.

    Persist BEFORE the version-only process, so a crash cannot silently retry.
    Legacy BSA488 receipts are handled by its caller without modification.
    """
    if not HEX40.fullmatch(str(main)):
        raise PreflightRecoveryHold("BSA495_INVALID_HEAD")
    utc = _stamp(now.isoformat())
    directory = state / "bounded-preflight-attempts" / main
    if any(p.is_symlink() for p in (directory, directory.parent, state)):
        raise PreflightRecoveryHold("BSA495_UNSAFE_ATTEMPT_DIRECTORY")
    directory.mkdir(parents=True, exist_ok=True)
    previous = None
    for i in range(1, MAX_ATTEMPTS + 1):
        scope = _scope(main, node, codex, i)
        intent_path = directory / ("intent-%02d.json" % i)
        result_path = directory / ("terminal-%02d.json" % i)
        if not intent_path.exists() and not intent_path.is_symlink():
            if result_path.exists() or result_path.is_symlink():
                raise PreflightRecoveryHold("BSA495_ORPHAN_TERMINAL")
            # A hole in the bounded journal must not cause a second launch.
            if any((directory / ("%s-%02d.json" % (kind, j))).exists()
                   or (directory / ("%s-%02d.json" % (kind, j))).is_symlink()
                   for j in range(i + 1, MAX_ATTEMPTS + 1)
                   for kind in ("intent", "terminal")):
                raise PreflightRecoveryHold("BSA495_ATTEMPT_SEQUENCE_GAP")
            if previous is not None and utc < previous + COOLDOWN:
                return {"status": "COOLDOWN", "retryNotBeforeUtc":
                        (previous + COOLDOWN).isoformat()}
            intent = {**scope, "kind": "BSA495_VERSION_ONLY_INTENT",
                      "createdUtc": utc.isoformat()}
            _write(intent_path, intent)
            return {"status": "RUN", "scope": scope, "directory": directory,
                    "createdUtc": intent["createdUtc"]}
        intent = _read(intent_path)
        if (any(intent.get(k) != v for k, v in scope.items())
                or intent.get("kind") != "BSA495_VERSION_ONLY_INTENT"):
            raise PreflightRecoveryHold("BSA495_INTENT_SCOPE_MISMATCH")
        created = _stamp(intent.get("createdUtc"))
        if previous is not None and created < previous + COOLDOWN:
            raise PreflightRecoveryHold("BSA495_ATTEMPT_COOLDOWN_VIOLATION")
        if utc < created:
            raise PreflightRecoveryHold("BSA495_CLOCK_REGRESSED")
        if not result_path.exists() and not result_path.is_symlink():
            raise PreflightRecoveryHold("BSA495_PRIOR_VERSION_OUTCOME_UNKNOWN_NO_RETRY")
        terminal = _read(result_path)
        if (any(terminal.get(k) != v for k, v in scope.items())
                or terminal.get("kind") != "BSA495_VERSION_ONLY_TERMINAL"
                or terminal.get("intentCreatedUtc") != intent["createdUtc"]):
            raise PreflightRecoveryHold("BSA495_TERMINAL_SCOPE_MISMATCH")
        checked = _stamp(terminal.get("checkedUtc"))
        if not created <= checked <= utc:
            raise PreflightRecoveryHold("BSA495_INCONSISTENT_TERMINAL_CLOCK")
        disposition = terminal.get("disposition")
        body = terminal.get("result")
        if type(body) is not dict or any(body.get(k) != v for k, v in scope.items()
                                         if k != "attempt"):
            raise PreflightRecoveryHold("BSA495_RESULT_SCOPE_MISMATCH")
        if (body.get("independentWitnessVerified") is not False
                or body.get("newCodeWorkerStarted") is not False):
            raise PreflightRecoveryHold("BSA495_RESULT_AUTHORITY_CONTRADICTION")
        if disposition not in RETRYABLE:
            if disposition == "ACCEPTED":
                if (body.get("status") != "BSA488_NO_SEND_HOST_OBSERVED"
                        or body.get("noSendInputDesktopObserved") is not True
                        or body.get("reason") != "BSA488_SEPARATE_REAL_SEND_WITNESS_REQUIRED"):
                    raise PreflightRecoveryHold("BSA495_INVALID_POSITIVE_TERMINAL")
            elif (body.get("status") != "BSA488_HOST_PREFLIGHT_HELD"
                  or body.get("noSendInputDesktopObserved") is not False
                  or body.get("reason") not in (
                      "BSA488_NO_SEND_HOST_TRIAL_NOT_ACCEPTED",
                      "BSA488_NO_SEND_HOST_TRIAL_FAILED_CLOSED")):
                raise PreflightRecoveryHold("BSA495_INVALID_HELD_TERMINAL")
            return {"status": "TERMINAL", "result": body}
        if (body.get("status") != "BSA488_HOST_PREFLIGHT_HELD"
                or body.get("noSendInputDesktopObserved") is not False):
            raise PreflightRecoveryHold("BSA495_RETRY_CANNOT_FALSIFY_SUCCESS")
        if disposition == "PRELAUNCH_NO_EFFECT":
            if body.get("prelaunchFailureCode") not in PRELAUNCH:
                raise PreflightRecoveryHold("BSA495_UNPROVEN_PRELAUNCH_FAILURE")
        elif observation_disposition(body.get("observation")) != disposition:
            raise PreflightRecoveryHold("BSA495_UNPROVEN_TRANSIENT_OBSERVATION")
        previous = checked
    return {"status": "EXHAUSTED", "result": body}


def finish(attempt, *, result, disposition, now):
    """Store one immutable outcome before publishing any canonical BSA488 file."""
    if attempt.get("status") != "RUN":
        raise PreflightRecoveryHold("BSA495_NO_CURRENT_ATTEMPT")
    scope = attempt["scope"]
    checked = _stamp(now.isoformat())
    if checked < _stamp(attempt["createdUtc"]):
        raise PreflightRecoveryHold("BSA495_CLOCK_REGRESSED")
    terminal = {**scope, "kind": "BSA495_VERSION_ONLY_TERMINAL",
                "intentCreatedUtc": attempt["createdUtc"],
                "checkedUtc": checked.isoformat(), "disposition": disposition,
                "result": result}
    _write(attempt["directory"] / ("terminal-%02d.json" % scope["attempt"]), terminal)
