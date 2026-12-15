"""BSA449: windowless, receipt-producing entrypoint for existing BSA400 task.

Future approved Task Scheduler action (NOT applied by this module):
    <same-conda-environment>/pythonw.exe -B -m scripts.bosla_bsa449_windowless_supervisor --once

This is not a new scheduler; neither installing nor switching a task is
authorized simply by importing this module. Controller still enforces its
own academic/signed-evidence and singleflight authorization boundaries.
"""
from __future__ import annotations

from contextlib import redirect_stdout, redirect_stderr
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import tempfile
import traceback

from app_generator.runtime.bsa449_headless_launch import HeadlessLaunchHold

ROOT = Path(__file__).resolve().parents[1]
STATE = (Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData/Local")))
         / "Microvid" / "BoslaBSA449")
CONTROLLER = ROOT / "scripts" / "bosla_bsa400_continuation_supervisor.py"
LOG_NAME = "windowless-controller.log"
RECEIPT_NAME = "last.json"
MAX_LOG_BYTES = 2_000_000


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _atomic_json(path: Path, data: dict) -> None:
    if path.is_symlink() or path.parent.is_symlink():
        raise HeadlessLaunchHold("BSA449_UNSAFE_RECEIPT_PATH")
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=".bsa449-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as out:
            json.dump(data, out, indent=2, sort_keys=True, ensure_ascii=True)
            out.write("\n")
            out.flush()
            os.fsync(out.fileno())
        os.replace(tmp, path)
    finally:
        Path(tmp).unlink(missing_ok=True)


def _prepare_log(directory: Path) -> Path:
    if directory.is_symlink():
        raise HeadlessLaunchHold("BSA449_UNSAFE_LOG_DIRECTORY")
    directory.mkdir(parents=True, exist_ok=True)
    log = directory / LOG_NAME
    previous = directory / "windowless-controller.previous.log"
    if log.is_symlink() or previous.is_symlink():
        raise HeadlessLaunchHold("BSA449_UNSAFE_LOG_PATH")
    if log.exists() and log.stat().st_size > MAX_LOG_BYTES:
        log.replace(previous)
    return log


def collect_quiet_host_preflight(*, root: Path, evidence: dict,
                                 record: dict, probe=None) -> None:
    """Attach real measured BSA488 evidence to L1; never fake eligibility.

    Only executed in the normal pythonw cycle; injected probes are test-only.
    A failure records a hold without affecting BSA475 or BSA400.
    """
    master = evidence.get("master")
    if (type(master) is not dict
            or master.get("remoteFreshnessVerifiedThisCycle") is not True
            or master.get("transportAuthenticated") is not True):
        record["quietHostPreflight"] = {
            "status": "BSA488_FRESH_REMOTE_MASTER_REQUIRED", "newModelRequests": 0,
        }
        return
    try:
        if probe is None:
            from scripts.bosla_bsa488_quiet_host_witness import probe
        measured = probe(root=root)
        if (type(measured) is not dict
                or measured.get("attestationKind") !=
                    "BSA488_SEPARATE_PROCESS_NATIVE_WINDOWS_QUIET_PROBE"
                or measured.get("physicalOccupiedDesktopTestPassed") is not True
                or measured.get("independentWitnessVerified") is not True
                or measured.get("newModelRequests") != 0
                or measured.get("newAcademicAdmissions") != 0
                or measured.get("studentPublicationAuthorized") is not False):
            raise HeadlessLaunchHold("BSA488_WITNESSED_PROOF_INVALID")
        evidence["quiet_host"] = measured
        record["quietHostPreflight"] = {
            "status": "BSA488_NATIVE_QUIET_TEST_MEASURED",
            "sourceMainSha": measured["sourceMainSha"],
            "verifiedAtUtc": measured["verifiedAtUtc"],
            "newModelRequests": 0,
            "newAcademicAdmissions": 0,
        }
    except Exception as exc:
        record["quietHostPreflight"] = {
            "status": "BSA488_NATIVE_QUIET_TEST_HELD",
            "reason": (str(exc)[:100]
                       if type(exc).__name__ in
                       ("QuietHostHold", "HeadlessLaunchHold")
                       else type(exc).__name__),
            "newModelRequests": 0,
            "newAcademicAdmissions": 0,
        }


def run_once(
    argv: list[str] | None = None, *,
    controller_main=None,
    state: Path | None = None,
    platform: str | None = None,
    executable: str | None = None,
    postmerge_precycle=None,
) -> int:
    """Require the GUI-subsystem pythonw and forward only reviewed --once."""
    args = sys.argv[1:] if argv is None else argv
    platform = os.name if platform is None else platform
    executable = sys.executable if executable is None else executable
    if (platform != "nt" or Path(executable).name.casefold() != "pythonw.exe"):
        raise HeadlessLaunchHold("BSA449_PYTHONW_REQUIRED")
    if args != ["--once"]:
        raise HeadlessLaunchHold("BSA449_UNREVIEWED_ENTRY_ARGUMENTS")
    if not CONTROLLER.is_file() or CONTROLLER.is_symlink():
        raise HeadlessLaunchHold("BSA449_CONTROLLER_SOURCE_UNVERIFIED")

    directory = STATE if state is None else state
    log_path = _prepare_log(directory)
    receipt_path = directory / RECEIPT_NAME
    source_sha = sha256(CONTROLLER.read_bytes()).hexdigest()
    record = {
        "schemaVersion": 1,
        "status": "BSA449_STARTED_NOT_YET_ACCEPTED",
        "controllerSourceSha256": source_sha,
        "actualControllerInvoked": False,
        "postmergeRecoveryStatus": None,
        "entryModule": "scripts.bosla_bsa449_windowless_supervisor",
        "controllerModule": "scripts.bosla_bsa400_continuation_supervisor",
        "pid": os.getpid(),
        "startedUtc": utc_now(),
        "noNewScheduledTask": True,
        "headlessRuntimeVerificationClaimed": False,
        "academicAcceptanceAdvancedByLauncher": False,
        "publicationAuthorizedByLauncher": False,
        "logPath": str(log_path),
    }
    _atomic_json(receipt_path, record)
    return_code = 70

    with log_path.open("a", encoding="utf-8", buffering=1) as log:
        with redirect_stdout(log), redirect_stderr(log):
            print("BSA449 started", record["startedUtc"], flush=True)
            try:
                # BSA482 L1 is a sibling of BSA475, not its child. A failed
                # refresh must not prevent independently grounded engineering
                # task discovery. No Codex, provider Send or creative worker
                # is started; the actual academic/runtime gates remain intact.
                if controller_main is None and postmerge_precycle is None:
                    try:
                        from scripts.bosla_bsa482_acyclic_engineering import precycle
                        # BSA485: optional, genuinely remote and credentialed
                        # READ-ONLY source evidence. Never infer fresh Drive
                        # metadata from a local mirror or a cached chat receipt.
                        # An unprovisioned ADC leaves L3 held; L2 still runs.
                        l1_evidence = {}
                        try:
                            from scripts.bosla_bsa485_authenticated_master_transport import (
                                fetch_current_authenticated_master,
                            )
                            from app_generator.runtime.bsa487_scoped_google_adc import (
                                scoped_drive_adc,
                            )
                            with scoped_drive_adc(directory):
                                live_master = fetch_current_authenticated_master(ROOT)
                            l1_evidence["master"] = live_master
                            record["liveMasterTransport"] = {
                                "status": "BSA485_CURRENT_GOOGLE_DRIVE_SOURCE_ATTESTED",
                                "sourceSha256": live_master["sha256"],
                                "verifiedAtUtc": live_master["verifiedAtUtc"],
                                "noModelRequest": True,
                            }
                        except (OSError, ValueError, TypeError, ImportError) as master_exc:
                            record["liveMasterTransport"] = {
                                "status": "BSA485_NONINTERACTIVE_AUTH_TRANSPORT_HELD",
                                "reason": (str(master_exc)[:110]
                                           if type(master_exc).__name__ == "MasterTransportHold"
                                           else type(master_exc).__name__),
                                "noModelRequest": True,
                            }
                        collect_quiet_host_preflight(
                            root=ROOT, evidence=l1_evidence, record=record)
                        record["independentEngineeringBootstrap"] = precycle(
                            root=ROOT, state_dir=directory.parent / "BoslaBSA400",
                            runtime_evidence=l1_evidence)
                        # BSA489: create one immutable, non-authorizing repair
                        # request for the distinct L3 engineering executor.
                        # BSA400's no-Codex role and all Send gates remain intact.
                        try:
                            from scripts.bosla_bsa489_engineering_handoff import (
                                prepare as prepare_l3_handoff,
                            )
                            record["engineeringHandoff"] = prepare_l3_handoff(
                                selected=record["independentEngineeringBootstrap"],
                                state_dir=directory.parent / "BoslaBSA400",
                                owner_state=directory.parent)
                        except Exception as handoff_exc:
                            record["engineeringHandoff"] = {
                                "status": "BSA489_HANDOFF_HELD",
                                "reason": (str(handoff_exc)[:110]
                                           if type(handoff_exc).__name__ == "HandoffHold"
                                           else type(handoff_exc).__name__),
                                "newCodeWorkerStarted": False,
                                "modelRequests": 0,
                                "newAcademicAdmissions": 0,
                            }

                    except (OSError, ValueError, TypeError, KeyError, ImportError) as l1_error:
                        # L1 failure must not swallow an independent BSA475
                        # source refresh or an authorized BSA400 read-only tick.
                        record["independentEngineeringBootstrap"] = {
                            "status": "BSA482_L1_UNAVAILABLE_OTHER_LANES_CONTINUE",
                            "reason": type(l1_error).__name__,
                            "newCodeWorkerStarted": False,
                            "codexInvoked": False,
                            "academicAdmissions": 0,
                        }
                # BSA475: this L1 recovery executes BEFORE loading BSA400,
                # avoiding a stale-source circular dependency after an external
                # protected-main merge. Existing synthetic controller injections
                # never initiate real GitHub or filesystem effects.
                if postmerge_precycle is not None or controller_main is None:
                    if postmerge_precycle is None:
                        from scripts.bosla_bsa475_postmerge_continuation import (
                            precycle as postmerge_precycle,
                        )
                    recovery = postmerge_precycle(
                        root=ROOT, state=directory.parent / "BoslaBSA475")
                    print("BSA475 precycle", json.dumps(recovery, sort_keys=True),
                          flush=True)
                    record["postmergeRecoveryStatus"] = recovery.get("status")
                    if (type(recovery) is not dict
                            or recovery.get("newAcademicAdmissions") != 0
                            or recovery.get("studentPublicationAuthorized") is not False
                            or recovery.get("newScheduledTasks") != 0
                            or recovery.get("codexInvoked") is not False):
                        raise HeadlessLaunchHold("BSA475_UNTRUSTED_RECOVERY_RESULT")
                    stage = recovery.get("status")
                    if stage in (
                            "BSA475_PROTECTED_MAIN_REFRESHED",
                            "BSA475_PR_BRANCH_UPDATE_SUBMITTED"):
                        # Source may have changed in this Python process.
                        # Never import or dispatch the old BSA400 code.
                        return_code = 0
                    elif stage == "BSA475_RECOVERY_HELD_NO_UNSAFE_RETRY":
                        return_code = 3
                    elif stage not in (
                            "BSA475_CURRENT_SOURCE_READY",
                            "BSA475_PR_CONFLICTS_ISOLATED",
                            "BSA475_PR_CONFLICT_ISOLATED",
                            "BSA475_PR_PENDING_CI",
                            "BSA475_PR_UPDATE_NOT_ELIGIBLE",
                            "BSA475_REFRESH_ALREADY_RECONCILED"):
                        raise HeadlessLaunchHold("BSA475_UNKNOWN_RECOVERY_STAGE")
                    else:
                        if controller_main is None:
                            from scripts.bosla_bsa400_continuation_supervisor import main
                            controller_main = main
                        record["actualControllerInvoked"] = True
                        returned = controller_main(["--once"])
                        if type(returned) is not int or not 0 <= returned <= 255:
                            raise HeadlessLaunchHold("BSA449_UNTRUSTED_CONTROLLER_EXIT")
                        return_code = returned
                else:
                    record["actualControllerInvoked"] = True
                    returned = controller_main(["--once"])
                    if type(returned) is not int or not 0 <= returned <= 255:
                        raise HeadlessLaunchHold("BSA449_UNTRUSTED_CONTROLLER_EXIT")
                    return_code = returned
            except SystemExit as exc:
                return_code = exc.code if type(exc.code) is int else 70
                if not 0 <= return_code <= 255:
                    return_code = 70
            except BaseException:
                traceback.print_exc(file=log)
                return_code = 70
            print("BSA449 finished", utc_now(), "exit=", return_code, flush=True)

    recovery_only = (return_code == 0 and not record["actualControllerInvoked"]
                     and record["postmergeRecoveryStatus"] in (
                         "BSA475_PROTECTED_MAIN_REFRESHED",
                         "BSA475_PR_BRANCH_UPDATE_SUBMITTED"))
    record.update(
        status=("BSA449_POSTMERGE_RECOVERY_EXIT_ZERO" if recovery_only else
                "BSA449_CONTROLLER_EXIT_ZERO" if return_code == 0 else
                "BSA449_CONTROLLER_REVIEW_HOLD" if return_code == 3 else
                "BSA449_CONTROLLER_FAILED_OR_HELD"),
        finishedUtc=utc_now(), exitCode=return_code,
    )
    _atomic_json(receipt_path, record)
    return return_code


if __name__ == "__main__":
    raise SystemExit(run_once())
