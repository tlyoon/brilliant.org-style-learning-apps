"""BSA394: mandatory Dell-115-only Bosla universal-contract session gate.

Read-only by default. No scheduler creation, no Codex, no unapproved model
calls, no automatic sync-to-main and no changes to signed academic evidence.
Only explicit --admit commands can enter the existing audited academic runner.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import tomllib
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
CONTRACT = Path("docs/BOSLA_UNIVERSAL_DEVELOPMENT_CONTRACT_v8.md")
PIN = Path("docs/bosla_universal_contract_pin.json")
CHECKPOINT = Path("docs/CONTINUATION_CHECKPOINT_LATEST.md")
REGISTRY = Path("docs/recurrence_registry.json")
LEDGER = Path("docs/FAILURE_TO_FIX_LEDGER.md")
NORMAL_RECOVERY = Path("docs/normal_pipeline_recovery_contract.json")
UNIVERSAL_SOURCE_PIN = Path("docs/universal_master_source_pin.json")
STATUS_DIR = Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData/Local"))) / "Microvid" / "BoslaDell115NoCodex"
STOP_MARKER = STATUS_DIR / "DEVELOPMENT_SUSPENDED_BY_USER_20261204.json"
DEV_BRANCH = "feature/bsa237-v16-pr-security-a11y"
REPO = "tlyoon/brilliant.org-style-learning-apps"
_REMOTE = "https://github.com/" + REPO + ".git"
_SHA40 = re.compile(r"[0-9a-f]{40}\Z")
_SHA64 = re.compile(r"[0-9a-f]{64}\Z")
_FORBIDDEN = ("codex", "operator", "yoga6", "hp", "zenbook")


class ContractStop(ValueError):
    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


def _verified_file(path: Path, *, max_bytes: int = 2_000_000) -> bytes:
    if path.is_symlink() or not path.is_file() or path.stat().st_size > max_bytes:
        raise ContractStop("BSA394_CONTRACT_FILE_MISSING_UNSAFE_OR_OVERSIZED")
    return path.read_bytes()


def verify_contract(root: Path) -> dict[str, Any]:
    """Require exact versioned contract+SHA pin, and mandatory continuity files.

    A different contract requires an independently reviewed matching pin
    update; never silently adopt a contract edited by another process.
    """
    raw = _verified_file(root / PIN, max_bytes=8192)
    try:
        pin = json.loads(raw.decode("utf-8-sig"))
    except (UnicodeError, ValueError) as exc:
        raise ContractStop("BSA394_INVALID_CONTRACT_PIN") from exc
    invariant = {
        "schemaVersion": 1,
        "contractVersion": "8.0",
        "authority": "BOSLA_DELL115_EXCLUSIVE_NO_CODEX",
        "path": CONTRACT.as_posix(),
        "authorizedHost": "DELL-115",
        "codexAllowed": False,
        "scheduledRestartAuthorized": False,
        "developmentBranch": DEV_BRANCH,
        "authoritativeBranch": "main",
        "project": REPO,
    }
    if any(pin.get(k) != v for k,v in invariant.items()):
        raise ContractStop("BSA394_UNTRUSTED_CONTRACT_POLICY")
    raw = _verified_file(root / CONTRACT, max_bytes=100_000)
    digest = sha256(raw).hexdigest()
    if (not isinstance(pin.get("sha256"), str)
            or not _SHA64.fullmatch(pin["sha256"])
            or pin["sha256"] != digest):
        raise ContractStop("BSA394_CONTRACT_AMENDMENT_REQUIRES_REVIEWED_PIN")
    for p in (Path("AGENTS.md"), CHECKPOINT, REGISTRY, LEDGER, NORMAL_RECOVERY):
        _verified_file(root/p, max_bytes=3_000_000)
    readme = (root/"AGENTS.md").read_text(encoding="utf8")
    # BSA403: archived Dell-only authority must remain independently
    # verifiable even after newer global/portable handoffs prepend notes.
    # This historic verifier is NOT a current Dell-only development gate.
    anchors = [line for line in readme.splitlines()
               if line.startswith("- BSA394 4 DEC:")
               and "docs/BOSLA_UNIVERSAL_DEVELOPMENT_CONTRACT_v8.md" in line]
    if len(anchors) != 1:
        raise ContractStop("BSA394_CONTRACT_NOT_MANDATORY_AT_ENTRY")
    return {
        "status":"BSA394_AUTHENTIC_UNIVERSAL_CONTRACT_VERIFIED",
        "contractVersion":pin["contractVersion"],
        "contractSha256":digest,
        "authorizedHost":pin["authorizedHost"],
        "codexAllowed":False,
        "scheduledRestartAuthorized":False,
    }


def verify_universal_master_source(root: Path) -> dict[str, Any]:
    """Bind the portable global master to Bosla's separate execution policy.

    The shared master never sets a global PC restriction. This pinned snapshot
    must be refreshed from live Google Drive and reviewed when the source
    revision changes; Drive sync alone is not a live revision attestation.
    """
    from app_generator.runtime.universal_development_scope import (
        ContractScopeStop, verify_universal_master, enforce_project_authority,
    )
    try:
        source_pin = json.loads(
            _verified_file(root / UNIVERSAL_SOURCE_PIN, max_bytes=8192)
            .decode("utf-8-sig")
        )
        if (source_pin.get("schemaVersion") != 1
                or source_pin.get("authorityType") != "project-independent-global-master"
                or source_pin.get("sourceFileId") != "17g84vOa3B0GNRgle294BzpR8HQfe48ev"
                or source_pin.get("sourceFileName") != "7auto_cont_dev_prompt_v7.1.md"
                or source_pin.get("projectSpecificPolicy") != PIN.as_posix()
                or source_pin.get("schedulerAuthorizedByThisPin") is not False):
            raise ContractStop("BSA395_UNTRUSTED_UNIVERSAL_MASTER_SOURCE_PIN")
        master = verify_universal_master(
            Path(source_pin["sourceLocalPath"]),
            pinned_sha256=source_pin["verifiedSourceSha256"],
            drive_file_id=source_pin["sourceFileId"],
        )
        project_pin = json.loads(
            _verified_file(root / PIN, max_bytes=8192).decode("utf-8-sig")
        )
        execution = enforce_project_authority(
            {
                "project": project_pin["project"],
                "authorizedDevelopmentHosts": [project_pin["authorizedHost"]],
                "codexAllowed": project_pin["codexAllowed"],
                "scheduleAuthorized": project_pin["scheduledRestartAuthorized"],
            },
            project=REPO,
            host=socket.gethostname(),
            tool="native-python-controller",
        )
    except ContractScopeStop as exc:
        raise ContractStop("BSA395_" + exc.code) from exc
    except (OSError, ValueError, KeyError, TypeError) as exc:
        if isinstance(exc, ContractStop):
            raise
        raise ContractStop("BSA395_UNIVERSAL_MASTER_READ_OR_POLICY_FAILED") from exc
    return {
        **master,
        "projectHost": execution["host"],
        "project": REPO,
        "projectPCRestrictionIsNotUniversal": True,
        "needsLiveDriveRevisionCheckOnNewSession": True,
    }


def require_dell_host(root: Path, *, env: dict[str,str] | None=None,
                      os_name: str | None=None, home: Path | None=None) -> None:
    actual = os.environ if env is None else env
    platform = os.name if os_name is None else os_name
    if (platform != "nt" or actual.get("COMPUTERNAME", "").upper() != "DELL-115"
            or socket.gethostname().upper() != "DELL-115"):
        raise ContractStop("BSA394_WRONG_HOST_NO_PC_FALLBACK")
    home = Path.home() if home is None else home
    expected = (home/"BoslaDevelopment"/"repo").resolve()
    if (root.is_symlink() or root.resolve() != expected
            or any(x in str(root.resolve()).casefold() for x in ("my drive","onedrive"))):
        raise ContractStop("BSA394_LOCAL_DELL_REPOSITORY_REQUIRED")


def _git(root: Path,*args: str, timeout: int=50) -> str:
    done = subprocess.run(["git",*args],cwd=root,text=True,
                          capture_output=True,timeout=timeout,check=False)
    if done.returncode!=0:
        raise ContractStop("BSA394_GIT_QUERY_FAILED")
    return done.stdout.strip()


def _remote_sha(root: Path, ref: str) -> str:
    raw = _git(root,"ls-remote","origin","refs/heads/"+ref)
    fields = raw.split()
    if len(fields)!=2 or fields[1]!="refs/heads/"+ref or not _SHA40.fullmatch(fields[0]):
        raise ContractStop("BSA394_AUTHORITATIVE_REMOTE_BRANCH_NOT_FOUND")
    return fields[0]


def _main_contains_development(root: Path, main: str, development: str) -> bool:
    """Prove exact ancestry, never infer integration from unequal head SHAs."""
    result=subprocess.run(
        ["git","merge-base","--is-ancestor",development,main],
        cwd=root,text=True,capture_output=True,timeout=30,check=False)
    if result.returncode not in (0,1):
        raise ContractStop("BSA394_AUTHORITATIVE_MAIN_ANCESTRY_UNVERIFIED")
    return result.returncode==0


def _report_pending_prs(root: Path) -> list[str]:
    # Only information local to the checked-out branch; do not claim a PR is merged
    # just because a commit is locally reachable or an unrelated check passed.
    return [row.strip() for row in _git(root,"branch","--list",
                                        "feature/bsa39*").splitlines() if row.strip()]


def assess_no_gain_cycles(rows: list[dict], *, threshold: int=3) -> dict:
    """Escalate exact same-head signed academic stagnation in a bounded window."""
    valid = [r for r in rows if isinstance(r,dict)
             and isinstance(r.get("lastHead"),str)
             and isinstance(r.get("academicCountConfirmedOnDell"),int)
             and r.get("lastFinishedAt")]
    if not valid:
        return {"state":"NO_VERIFIED_CYCLE_HISTORY","consecutiveNoGain":0}
    last = valid[-1]
    frontier = (last["lastHead"],last["academicCountConfirmedOnDell"])
    count = 0
    for row in reversed(valid):
        if (row.get("lastHead"),row.get("academicCountConfirmedOnDell")) != frontier:
            break
        count+=1
    if count>=threshold:
        return {
            "state":"BSA394_STALLED_SCIENTIFIC_FRONTIER_ARCHITECTURE_REVIEW_REQUIRED",
            "consecutiveNoGain":count,
            "academicCount":frontier[1],
            "verifiedHead":frontier[0],
            "recommendedRoute":"STOP_IDENTICAL_RETRIES_REVIEW_EXISTING_ADMISSION_WIRING",
            "scientificAcceptanceAdvanced":False,
        }
    return {"state":"BSA394_NO_GAIN_UNDER_THRESHOLD",
            "consecutiveNoGain":count,"academicCount":frontier[1]}


def _read_progress_history() -> dict:
    path=STATUS_DIR/"history.jsonl"
    if path.is_symlink():
        raise ContractStop("BSA394_UNSAFE_CYCLE_HISTORY")
    if not path.is_file():
        return {"state":"NO_VERIFIED_CYCLE_HISTORY","consecutiveNoGain":0}
    # Cap readback to recent entries; failure never reclassifies a science
    # receipt, and the old full ledger is never rewritten.
    with path.open(encoding="utf8") as stream:
        tail=stream.readlines()[-12:]
    rows=[]
    for line in tail:
        try:
            rows.append(json.loads(line))
        except (ValueError,UnicodeError):
            raise ContractStop("BSA394_MALFORMED_CYCLE_HISTORY")
    return assess_no_gain_cycles(rows)


def _read_state() -> dict:
    path=STATUS_DIR/"state.json"
    if path.is_symlink() or not path.is_file():
        return {"academicCountConfirmedOnDell":None}
    try:
        return json.loads(_verified_file(path,max_bytes=100_000).decode("utf8"))
    except (UnicodeError,ValueError) as exc:
        raise ContractStop("BSA394_STALE_OR_INVALID_SCIENCE_CHECKPOINT") from exc


def preflight(root: Path=ROOT, *, network: bool=True) -> dict[str,Any]:
    """Normal-entrypoint read-only mandatory handover; never starts a job."""
    require_dell_host(root)
    contract=verify_contract(root)
    global_master=verify_universal_master_source(root)
    try:
        config=tomllib.loads(_verified_file(root/"config/configure_project.toml").decode("utf8"))
    except (UnicodeError,ValueError) as exc:
        raise ContractStop("BSA394_INVALID_PROJECT_CONFIG") from exc
    if str(config.get("project",{}).get("native_gemini_review_host","")).upper()!="DELL-115":
        raise ContractStop("BSA394_LEGACY_OTHER_PC_PROVIDER_HOST_NOT_RETIRED")
    if _git(root,"remote","get-url","origin")!=_REMOTE:
        raise ContractStop("BSA394_WRONG_GITHUB_REMOTE")
    branch=_git(root,"branch","--show-current")
    if branch!=DEV_BRANCH:
        raise ContractStop("BSA394_NOT_AUTHORITATIVE_DEVELOPMENT_BRANCH")
    if _git(root,"status","--porcelain"):
        raise ContractStop("BSA394_DIRTY_AUTHORITATIVE_DEVELOPMENT_CHECKOUT")
    head=_git(root,"rev-parse","HEAD")
    if not _SHA40.fullmatch(head):
        raise ContractStop("BSA394_INVALID_CODE_HEAD")
    local=_read_state()
    zeno=_read_progress_history()
    out={
        **contract,"universalMaster":global_master,
        "status":"BSA394_DELL_ONLY_SESSION_READY_FOR_MANUAL_WORK",
        "developmentHead":head,"mainHead":None,"mainIntegrationRequired":None,
        "lastSignedHead":local.get("lastSignedHead"),
        "scienceAcceptedFromPriorIndependentReadback":local.get("academicCountConfirmedOnDell"),
        "progressDiagnosis":zeno,
        "noCodex":True,"noCrossPC":True,
        "automaticSchedulingEnabled":False,
        "oldStopMarkerPreserved":STOP_MARKER.is_file(),
    }
    if network:
        development=_remote_sha(root,DEV_BRANCH)
        main=_remote_sha(root,"main")
        if development!=head:
            raise ContractStop("BSA394_DEVELOPMENT_BRANCH_HAS_UNFETCHED_REMOTE_ADVANCEMENT")
        out["mainHead"]=main
        # A canonical main merge necessarily has a different SHA. Fetch its
        # current object, then prove actual ancestry of the reviewed dev
        # commit. No force push, write-tree merge, or publication occurs.
        _git(root,"fetch","--no-tags","origin","main",timeout=120)
        fetched=_git(root,"rev-parse","FETCH_HEAD")
        if fetched!=main:
            raise ContractStop("BSA394_MAIN_CHANGED_DURING_INTEGRATION_READBACK")
        out["mainIntegrationRequired"]=not _main_contains_development(root,main,head)
        out["mainAncestryVerified"]=True
    return out


def _admit_explicitly(root: Path=ROOT) -> dict:
    """Explicit ONE manual scientific admission request, no background task."""
    info=preflight(root)
    if info["developmentHead"]!=info["lastSignedHead"]:
        raise ContractStop("BSA394_AUTHENTIC_SAME_HEAD_V36_REQUIRED")
    from scripts import bosla_dell115_no_codex_controller as owner
    if owner._ci_state(info["developmentHead"])!="BSA382_EXACT_HOSTED_CI_PASSED":
        raise ContractStop("BSA394_EXACT_TWO_HOSTED_CI_RUNS_REQUIRED")
    if owner._source_preflight()!="BSA382_ORIGINAL_SOURCE_VERIFIED":
        raise ContractStop("BSA394_ORIGINAL_SELECTED_TEXTBOOK_NOT_VERIFIED")
    from scripts.auto_advance_bosla_academic_frontier import main as academic_main
    result_code=academic_main(["--max-steps","24"])
    if result_code!=0:
        raise ContractStop("BSA394_MANUAL_ADMISSION_REPORTED_STOP")
    from app_generator.runtime.v3_mechanics_models_explanation_meaning_academic_admission import (
        verify_mechanics_models_explanation_meaning_across_git_heads,
    )
    independent=verify_mechanics_models_explanation_meaning_across_git_heads(
        private=owner.PRIVATE)
    count=independent.get("independentlyAcceptedAcademicTasks")
    if type(count) is not int or count < 88:
        raise ContractStop("BSA394_NO_INDEPENDENT_A88_ACCEPTANCE_READBACK")
    if independent.get("currentGitHead") != info["developmentHead"]:
        raise ContractStop("BSA394_INDEPENDENT_READBACK_HEAD_MISMATCH")
    return {"status":"BSA394_INDEPENDENT_SOURCE_BOUND_A88_ACCEPTED",
            "verifiedAcademicCount":count,"currentGitHead":independent["currentGitHead"],
            "resultCode":result_code,"scientificAcceptanceRequiresIndependentReadback":False}


def main(argv: list[str] | None=None) -> int:
    p=argparse.ArgumentParser(description=__doc__)
    mode=p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--preflight",action="store_true")
    mode.add_argument("--admit-a88",action="store_true")
    args=p.parse_args(argv)
    try:
        if args.preflight:
            result=preflight()
        else:
            result=_admit_explicitly()
        print(json.dumps(result,sort_keys=True))
        return 0
    except (ContractStop,OSError,subprocess.TimeoutExpired) as exc:
        code=exc.code if isinstance(exc,ContractStop) else "BSA394_PRECHECK_IO_OR_TIMEOUT"
        print(json.dumps({"status":"BSA394_MANUAL_ENTRY_BLOCKED",
                          "errorCode":code,"scientificAcceptanceAdvanced":False,
                          "automaticSchedulingEnabled":False,
                          "codexAllowed":False},sort_keys=True))
        return 3


if __name__=="__main__":
    raise SystemExit(main())
