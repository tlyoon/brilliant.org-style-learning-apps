"""BSA488: finite, source-authorized *no-Send* quiet-host preflight.

This is a bounded real-Windows observation, NOT a Codex model worker,
independent model-Send witness, PR approval, academic review or scheduler.
It can be invoked inside an existing headless BSA449 tick. It never grants
itself BSA483 permissions, even when a no-Send trial succeeds.
"""
from __future__ import annotations

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re

from scripts import bosla_portable_development_governor as governor
from scripts import bosla_bsa483_engineering_role_gate as role
from scripts import bosla_bsa495_preflight_recovery as recovery

NODE = Path(r"C:\Program Files\nodejs\node.exe")
CODEX = Path.home() / "AppData" / "Roaming" / "npm" / "node_modules" / "@openai" / "codex" / "bin" / "codex.js"
NODE_SHA = "3602f2bb1a10f2cbab4c36886218a33c1ab3db87290e73b033c46c77147d0237"
CODEX_SHA = "0e0c66f50074965a40cbd12f625b0a35963baf41bbd8c201a93e32fddbe2e073"
HEX40 = re.compile(r"[0-9a-f]{40}\Z")
POSITIVE = "BSA484_ACTUAL_INPUT_DESKTOP_VERSION_QUIET"


class NativePreflightHold(ValueError):
    """Unsafe preflight state; never authorize an actual model Send."""


def _safe_prior(path: Path, main: str) -> dict | None:
    if not path.exists() and not path.is_symlink():
        return None
    if (path.is_symlink() or not path.is_file() or path.stat().st_size > 6000
            or path.stat().st_size == 0):
        raise NativePreflightHold("BSA488_PRIOR_RECEIPT_UNSAFE")
    try:
        obj = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeError) as exc:
        raise NativePreflightHold("BSA488_PRIOR_RECEIPT_INVALID") from exc
    if (type(obj) is not dict or obj.get("schemaVersion") != 1
            or obj.get("sourceMainSha") != main
            or obj.get("nodeSha256") != NODE_SHA
            or obj.get("codexJsSha256") != CODEX_SHA
            or obj.get("modelRequests") != 0
            or obj.get("independentWitnessVerified") is not False
            or obj.get("modelSendAuthorized") is not False
            or obj.get("newScheduledTasks") != 0):
        raise NativePreflightHold("BSA488_PRIOR_RECEIPT_SCOPE_MISMATCH")
    status = obj.get("status")
    if not (
        (status == "BSA488_NO_SEND_HOST_OBSERVED"
         and obj.get("noSendInputDesktopObserved") is True
         and obj.get("reason") == "BSA488_SEPARATE_REAL_SEND_WITNESS_REQUIRED")
        or
        (status == "BSA488_HOST_PREFLIGHT_HELD"
         and obj.get("noSendInputDesktopObserved") is False
         and obj.get("reason") in (
             "BSA488_NO_SEND_HOST_TRIAL_NOT_ACCEPTED",
             "BSA488_NO_SEND_HOST_TRIAL_FAILED_CLOSED",
         ))
    ):
        raise NativePreflightHold("BSA488_PRIOR_OBSERVATION_INCONSISTENT")
    return obj


def run_once(*, root: Path, state: Path, master: dict | None,
             probe_runner=None, now: datetime | None = None,
             binary_node: Path | None = None,
             binary_codex: Path | None = None) -> dict:
    """Bounded, journaled recovery of a no-Send version observation.

    Reuse earlier accepted or opaque terminal receipts. Only three explicitly
    safe version-only attempts per reviewed exact head, at 15-minute intervals.
    Actual model Send still requires an independent witnessed acceptance,
    model availability, global cross-PC claim and isolated worktree.
    """
    result = {
        "schemaVersion": 1, "status": "BSA488_HOST_PREFLIGHT_HELD",
        "modelRequests": 0, "modelSendAuthorized": False,
        "independentWitnessVerified": False, "newCodeWorkerStarted": False,
        "newAcademicAdmissions": 0, "studentPublicationAuthorized": False,
        "newScheduledTasks": 0,
    }
    from app_generator.runtime.bsa500_ui_only import codex_paused, PAUSED
    if codex_paused(state.parent):
        return {**result, "status": PAUSED, "reason": PAUSED}
    if (type(master) is not dict
            or master.get("contractVerificationMode") != role.MASTER_STATUS
            or master.get("remoteFreshnessVerifiedThisCycle") is not True):
        return {**result, "reason": "BSA488_CURRENT_REMOTE_MASTER_REQUIRED"}
    try:
        scope = role.verified_source_scope(root)
        git = governor.git_reconcile(root, fetch=False)
        main = git["mainSha"]
    except (OSError, ValueError, KeyError, TypeError, role.EngineeringRoleHold,
            governor.GateStop) as exc:
        return {**result, "reason": "BSA488_SOURCE_NOT_INDEPENDENTLY_VERIFIED"}
    if (scope.get("l3SourceDevelopmentAuthorized") is not True
            or not isinstance(main, str) or not HEX40.fullmatch(main)
            or git.get("localSha") != main
            or git.get("branch") not in ("", "main")):
        return {**result, "reason": "BSA488_EXACT_CURRENT_MAIN_REQUIRED"}
    if state.is_symlink() or state.parent.is_symlink():
        raise NativePreflightHold("BSA488_UNSAFE_STATE_DIRECTORY")
    state.mkdir(parents=True, exist_ok=True)
    path = state / ("no-send-" + main + ".json")
    prior = _safe_prior(path, main)
    if prior is not None:
        return {**prior, "reusedPriorTrial": True}
    if os.name != "nt" and probe_runner is None:
        return {**result, "reason": "BSA488_REAL_WINDOWS_INPUT_DESKTOP_REQUIRED"}
    native_clock = now is None
    if native_clock:
        now = datetime.now(timezone.utc)
    if now.tzinfo is None or now.utcoffset() is None:
        raise NativePreflightHold("BSA488_AWARE_CLOCK_REQUIRED")
    attempt = recovery.begin(state=state, main=main, node=NODE_SHA,
                             codex=CODEX_SHA, now=now)
    if attempt["status"] == "COOLDOWN":
        return {**result, "reason": "BSA495_SAFE_PREFLIGHT_RETRY_COOLDOWN",
                "sourceMainSha": main,
                "retryNotBeforeUtc": attempt["retryNotBeforeUtc"]}
    if attempt["status"] in ("TERMINAL", "EXHAUSTED"):
        body = {**attempt["result"]}
        if attempt["status"] == "EXHAUSTED":
            body["retryExhausted"] = True
            body["failureDisposition"] = "BSA495_SAFE_PREFLIGHT_RETRY_EXHAUSTED"
    else:
        from scripts.bosla_bsa484_actual_input_desktop_witness import (
            run_pinned_version_probe, QuietProbeHold,
        )
        probe = run_pinned_version_probe if probe_runner is None else probe_runner
        observed = None
        prelaunch_code = None
        try:
            observed = probe(
                node=NODE if binary_node is None else binary_node,
                codex_js=CODEX if binary_codex is None else binary_codex,
                expected_node_sha256=NODE_SHA,
                expected_codex_js_sha256=CODEX_SHA,
                timeout_seconds=7.0,
            )
            accepted = (type(observed) is dict
                        and observed.get("status") == POSITIVE
                        and observed.get("actualInputDesktopProbePassed") is True
                        and observed.get("noModelRequest") is True
                        and observed.get("codexInvoked") is False
                        and observed.get("independentWitnessVerified") is False)
            reason = ("BSA488_SEPARATE_REAL_SEND_WITNESS_REQUIRED" if accepted
                      else "BSA488_NO_SEND_HOST_TRIAL_NOT_ACCEPTED")
            disposition = ("ACCEPTED" if accepted else
                           recovery.observation_disposition(observed))
        except QuietProbeHold as exc:
            accepted = False
            reason = "BSA488_NO_SEND_HOST_TRIAL_FAILED_CLOSED"
            if str(exc) in recovery.PRELAUNCH:
                prelaunch_code = str(exc)
                disposition = "PRELAUNCH_NO_EFFECT"
            else:
                disposition = "VERSION_PROBE_FAILED_CLOSED"
        except (OSError, ValueError, TypeError, RuntimeError):
            accepted = False
            reason = "BSA488_NO_SEND_HOST_TRIAL_FAILED_CLOSED"
            disposition = "UNKNOWN_OR_UNSAFE_VERSION_PROBE_FAILURE"
        # Persist only bounded observational fields, not arbitrary provider
        # text or logs. A held observation is never equivalent to a PASS.
        keys = (
            "status", "observedInputDesktop", "foregroundInitiallyPresent",
            "sampleCount", "foregroundChanged", "ownedVisibleWindowCount",
            "cliOrDescendantTookFocus", "childInventoryComplete",
            "inventoryMethod", "jobTotalProcesses", "jobActiveProcesses",
            "jobObservedUniqueProcesses",
            "sourceBinaryHashesMatched", "onlyVersionFlagExecuted",
            "launchedWithoutShell", "windowsCreateNoWindow", "exitCode",
            "noModelRequest", "codexInvoked", "independentWitnessVerified",
            "realModelSendQuietHostAccepted",
        )
        observation = ({k: observed[k] for k in keys
                        if k in observed and type(observed[k]) in (str, int, bool)
                        and (type(observed[k]) is not str or len(observed[k]) <= 120)}
                       if type(observed) is dict else {})
        finished = datetime.now(timezone.utc) if native_clock else now
        body = {
            **result,
            "status": ("BSA488_NO_SEND_HOST_OBSERVED" if accepted
                       else "BSA488_HOST_PREFLIGHT_HELD"),
            "reason": reason, "sourceMainSha": main,
            "checkedUtc": finished.astimezone(timezone.utc).isoformat(),
            "nodeSha256": NODE_SHA, "codexJsSha256": CODEX_SHA,
            "noSendInputDesktopObserved": accepted,
            "reusedPriorTrial": False,
            "failureDisposition": disposition,
            "observation": observation,
        }
        if prelaunch_code is not None:
            body["prelaunchFailureCode"] = prelaunch_code
        recovery.finish(attempt, result=body, disposition=disposition, now=finished)
        if disposition in recovery.RETRYABLE:
            if attempt["scope"]["attempt"] < recovery.MAX_ATTEMPTS:
                return {**body,
                        "reason": ("BSA488_INPUT_DESKTOP_UNAVAILABLE_RETRY_NEXT_EXISTING_TICK"
                                   if disposition == "PRELAUNCH_NO_EFFECT" else
                                   "BSA495_COMPLETE_NO_SEND_UNATTRIBUTED_FOCUS_CHANGE_RETRY"),
                        "retryNotBeforeUtc": (finished + recovery.COOLDOWN).isoformat()}
            body["retryExhausted"] = True
            body["failureDisposition"] = "BSA495_SAFE_PREFLIGHT_RETRY_EXHAUSTED"
    # Terminal result is write-once. An interrupted canonical write may be
    # helped only by reopening the completed journal, never a second probe.
    try:
        with path.open("x", encoding="utf-8") as f:
            json.dump(body, f, sort_keys=True, ensure_ascii=True)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
    except FileExistsError:
        old = _safe_prior(path, main)
        if old != body:
            raise NativePreflightHold("BSA488_CONCURRENT_PREFLIGHT_UNCERTAIN_NO_REPLAY")
        return {**old, "reusedPriorTrial": True}
    return body
