"""BSA384: a self-healing, exact-code, no-Codex Dell-115 development lane.

Only immutable, source-reviewed Python repair recipes shipped in the Git branch
may edit code. This controller cannot invent unreviewed scientific algorithms:
a genuinely novel producer remains an explicit, isolated dependency. Applied
repairs are checked in a separate local Git worktree; regressions, historical
recurrence contract, independent source-bound preflight and BOTH hosted GitHub
CI events gate private-branch integration. No public-branch merge or deployment.
"""
from __future__ import annotations

from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from typing import Any

from scripts import bosla_dell115_no_codex_controller as owner

RECIPE = "BSA384_A88_INDEPENDENT_PREFLIGHT_WIRING"
_BASE_CONTROLLER_SHA = "e2106aedddd62f242a1e90e4f0212dd65ebb9c13a2276b6279f0342b2044b88b"
_TARGET = "scripts/bosla_dell115_no_codex_controller.py"
_TRIGGER = "REBUILD_ORIGINAL_SOURCE_OWNER_AT_CURRENT_GIT_HEAD_FOR_A88"
_BRANCH_PREFIX = "feature/bsa384-a88-preflight-"
_SOURCE_TASK = "f71298b7d6a7154e1b612fbce6df33cd85a684f51f1966e485c2e320a301e32d"

# This exact single, already-reviewed patch makes A88's real original-source
# proof producer an executable normal owner stage. It does not sign anything.
_BEFORE = """            _write_next_work(head, code, science, signed)
            return state
"""
_AFTER = """            _write_next_work(head, code, science, signed)
            # Reviewed BSA384 deterministic repair: independently reprove the
            # original-source A88 science before attempting new-head admission.
            if signed is not None and evidence == "BSA382_SIGNED_OWNER_HISTORY_PRESENT":
                from scripts.bosla_dell115_autorepair import a88_preflight, RepairStop
                try:
                    state["a88OriginalSourcePreflight"] = a88_preflight(
                        current_head=head,
                        previous_signed_head=state.get("lastSignedHead"),
                        independently_signed_count=signed,
                        previous=state.get("a88OriginalSourcePreflight"),
                    )
                except RepairStop as exc:
                    # Quarantine only the proof step. Preserve independently
                    # verified previous receipts and keep other lanes working.
                    state["a88OriginalSourcePreflight"] = {
                        "status": exc.code, "academicAcceptanceAdvanced": False,
                        "publicationAuthorized": False,
                    }
            return state
"""

if _BEFORE == _AFTER or _BEFORE.count("            return state") != 1:
    raise RuntimeError("BSA384_APPROVED_REPAIR_BUNDLE_MALFORMED")


class RepairStop(RuntimeError):
    def __init__(self, code: str):
        if not re.fullmatch(r"BSA384_[A-Z0-9_]+", code):
            code = "BSA384_UNCLASSIFIED_REPAIR_STOP"
        super().__init__(code)
        self.code = code


def _sha(value: bytes) -> str:
    return sha256(value).hexdigest()


def _normalized_source_checkout(old: bytes) -> bytes:
    """Recheck EOL-only Git twins; never replace a source identity or claim."""
    if not isinstance(old,bytes):
        raise RepairStop("BSA384_REVIEWED_SOURCE_SHA_CHANGED")
    normalized=old.replace(b"\r\n",b"\n")
    if b"\r" in normalized:
        raise RepairStop("BSA384_REVIEWED_SOURCE_SHA_CHANGED")
    return normalized


def approved_code_patch(old: bytes) -> bytes:
    """Exact original content SHA, EOL-only Git twin and one approved hunk."""
    canonical=_normalized_source_checkout(old)
    if _sha(canonical) != _BASE_CONTROLLER_SHA:
        raise RepairStop("BSA384_REVIEWED_SOURCE_SHA_CHANGED")
    try:
        source = canonical.decode("utf8")
    except UnicodeDecodeError as exc:
        raise RepairStop("BSA384_REVIEWED_SOURCE_ENCODING_CHANGED") from exc
    if source.count(_BEFORE) != 1 or _AFTER in source:
        raise RepairStop("BSA384_REVIEWED_SOURCE_HUNK_CHANGED")
    output = source.replace(_BEFORE, _AFTER, 1).encode("utf8")
    if output == canonical or output.count(b"a88OriginalSourcePreflight") != 3:
        raise RepairStop("BSA384_APPROVED_PATCH_DID_NOT_CHANGE_CODE")
    return output


def a88_preflight(*, current_head: str, previous_signed_head: str | None,
                  independently_signed_count: int, previous: dict | None = None) -> dict:
    """Genuine independent Serway A88 preflight, NOT an academic admission.

    Source and 18-activity frozen candidate SHA are checked by the validated
    science producer itself. A reused result is only allowed for one exact
    Git HEAD and the same pinned source/candidate hashes, never signatures.
    """
    if not owner.SHA40.fullmatch(str(current_head)):
        raise RepairStop("BSA384_SOURCE_PREFLIGHT_HEAD_UNVERIFIED")
    if independently_signed_count < 86 or not owner.SHA40.fullmatch(str(previous_signed_head)):
        raise RepairStop("BSA384_SOURCE_PREFLIGHT_SIGNED_HISTORY_REQUIRED")
    if owner._source_preflight() != "BSA382_ORIGINAL_SOURCE_VERIFIED":
        raise RepairStop("BSA384_SOURCE_PREFLIGHT_INPUT_SHA_CHANGED")
    if (isinstance(previous, dict)
        and previous.get("status") == "BSA384_A88_ORIGINAL_SERWAY_REPROVEN_NOT_ADMITTED"
        and previous.get("head") == current_head
        and previous.get("sourceSha256") == owner.SOURCE_SHA
        and previous.get("candidateSha256") == owner.CANDIDATE_SHA
        and previous.get("historicalSignedHead") == previous_signed_head
        and previous.get("historicalAcceptedCount") == independently_signed_count
        and previous.get("taskId") == _SOURCE_TASK
        and previous.get("academicAcceptanceAdvanced") is False
        and previous.get("publicationAuthorized") is False):
        return previous
    from app_generator.validation.section91_mechanics_models_explanation_meaning_proof import (
        independently_prove_mechanics_models_explanation_meaning,
    )
    try:
        proof = independently_prove_mechanics_models_explanation_meaning(
            source_pdf=owner.SOURCE, candidate_path=owner.CANDIDATE,
        )
    except (ValueError, KeyError, TypeError, OSError) as exc:
        # Don't write the raw textbook, parsed explanation or error message.
        raise RepairStop("BSA384_SOURCE_A88_PRODUCER_FAILED") from exc
    if (proof.get("taskId") != _SOURCE_TASK
        or proof.get("sourceSha256") != owner.SOURCE_SHA
        or proof.get("candidateSha256") != owner.CANDIDATE_SHA
        or proof.get("newProviderCalls") != 0
        or proof.get("publicationAuthorized") is not False
        or proof.get("academicTaskAccepted") is not False):
        raise RepairStop("BSA384_A88_SOURCE_PROOF_RESULT_UNTRUSTED")
    return {
        "status": "BSA384_A88_ORIGINAL_SERWAY_REPROVEN_NOT_ADMITTED",
        "head": current_head,
        "historicalSignedHead": previous_signed_head,
        "historicalAcceptedCount": independently_signed_count,
        "taskId": proof["taskId"],
        "sourceSha256": proof["sourceSha256"],
        "candidateSha256": proof["candidateSha256"],
        "sourcePassageSha256": proof["sourcePassageSha256"],
        "newProviderCalls": 0,
        "academicAcceptanceAdvanced": False,
        "publicationAuthorized": False,
        "needsNewHeadSignedV36Rebuild": previous_signed_head != current_head,
    }


def _run_checked(argv: list[str], *, cwd: Path, timeout: int = 240) -> str:
    """Only selected executable programs, never shell or model API."""
    if (not argv or timeout > 900 or timeout < 1
        or Path(argv[0]).name.casefold() not in ("python.exe", "python", "git.exe", "git", "gh.exe", "gh")):
        raise RepairStop("BSA384_UNAPPROVED_REPAIR_SUBPROCESS")
    if any((a.casefold() in ("codex", "codex.exe", "codex.cmd", "--force", "--force-with-lease")
            or a in ("main", "gh-pages")) for a in argv):
        raise RepairStop("BSA384_CODEX_FORCE_PUBLIC_EXECUTION_FORBIDDEN")
    try:
        v = subprocess.run(argv, cwd=str(cwd), shell=False,
                           capture_output=True, encoding="utf8",
                           errors="replace", text=True, timeout=timeout,
                           creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    except (subprocess.TimeoutExpired, OSError) as exc:
        raise RepairStop("BSA384_REPAIR_SUBPROCESS_UNAVAILABLE_OR_TIMED_OUT") from exc
    if v.returncode:
        # No provider/PII raw stderr, or checkout path, in persisted state.
        raise RepairStop("BSA384_REPAIR_SUBPROCESS_NONZERO")
    # Preserve leading Git porcelain status columns; stripping spaces would
    # erase the staged/unstaged identity and break safe crash recovery.
    return v.stdout.rstrip("\r\n")


def _git(*a: str, cwd: Path = owner.ROOT, timeout: int = 90) -> str:
    return _run_checked([owner._bin("git"), *a], cwd=cwd, timeout=timeout)


def _gh(*a: str, timeout: int = 90) -> str:
    return _run_checked([owner._bin("gh"), *a], cwd=owner.ROOT, timeout=timeout)


def _path_for(head: str) -> Path:
    return Path.home()/"BoslaDevelopment"/"repairs"/("bsa384-a88-"+head[:10])


def _branch_for(head: str) -> str:
    return _BRANCH_PREFIX+head[:10]


def _manifest() -> Path:
    return owner.STATUS_DIR/"bsa384-repair.json"


def _read_manifest() -> dict | None:
    path = _manifest()
    if not path.exists():
        return None
    if path.is_symlink() or path.stat().st_size > 6000:
        raise RepairStop("BSA384_REPAIR_MANIFEST_UNSAFE")
    value = json.loads(path.read_text("utf8"))
    if (value.get("recipe") != RECIPE
        or not owner.SHA40.fullmatch(str(value.get("baseHead")))
        or value.get("status") not in (
            "REPAIR_PREPARED", "REPAIR_PR_SUBMITTED",
            "REPAIR_MERGED_WAIT_EXACT_CI", "REPAIR_COMPLETED",
        )):
        raise RepairStop("BSA384_REPAIR_MANIFEST_IDENTITY_CHANGED")
    return value


def _save(record: dict) -> dict:
    owner._atomic_json(_manifest(), record)
    with (owner.STATUS_DIR/"bsa384-repair-history.jsonl").open("a",encoding="utf8") as stream:
        stream.write(json.dumps({
            "date":owner.utcnow(),"recipe":RECIPE,"status":record["status"],
            "baseHead":record["baseHead"],"pr":record.get("prNumber"),
            "headSha":record.get("headSha"),"errorCode":record.get("errorCode"),
        },sort_keys=True)+"\n")
    return record


def _tests_and_gates(repo: Path) -> None:
    # Targeted tests + historical recurrence contract + syntax/content/lint.
    for argv in (
        [sys.executable,"-B","-m","unittest","discover","-s","tests",
         "-p","test_bsa384_dell115_autorepair.py","-q"],
        [sys.executable,"-B","-m","unittest","discover","-s","tests",
         "-p","test_bsa382_dell115_no_codex_controller.py","-q"],
        [sys.executable,"-B","scripts/check_regression_contract.py"],
        [sys.executable,"-B","scripts/lint.py"],
        [sys.executable,"-B","scripts/validate_content.py"],
        [owner._bin("git"),"diff","--check"],
    ):
        _run_checked(argv,cwd=repo,timeout=450)


def _prepare_verified_branch(base: str) -> dict:
    """Implement pre-reviewed code fix in a clean, non-public worktree."""
    if owner._repo_guard() != base or owner._ci_state(base) != "BSA382_EXACT_HOSTED_CI_PASSED":
        raise RepairStop("BSA384_BASE_CLEAN_EXACT_CI_REQUIRED")
    if owner._source_preflight() != "BSA382_ORIGINAL_SOURCE_VERIFIED":
        raise RepairStop("BSA384_UNVERIFIED_ORIGINAL_SERWAY")
    signed = owner._load_state()
    a88_preflight(
        current_head=base,
        previous_signed_head=signed.get("lastSignedHead"),
        independently_signed_count=signed.get("academicCountConfirmedOnDell", 0),
        previous=signed.get("a88OriginalSourcePreflight"),
    )
    original = owner.ROOT / _TARGET
    patch = approved_code_patch(original.read_bytes())
    worktree = _path_for(base)
    branch = _branch_for(base)
    if worktree.is_symlink():
        raise RepairStop("BSA384_REPAIR_WORKTREE_SYMLINK_UNTRUSTED")
    if not worktree.exists():
        worktree.parent.mkdir(parents=True, exist_ok=True)
        _git("worktree", "add", "-b", branch, str(worktree), base, timeout=180)
        dest = worktree / _TARGET
        if _sha(_normalized_source_checkout(dest.read_bytes())) != _BASE_CONTROLLER_SHA:
            raise RepairStop("BSA384_NEW_WORKTREE_SOURCE_SHA_CHANGED")
        dest.write_bytes(patch)
    # Resume an interrupted PRE_COMMIT or COMMITTED patch, but never reset,
    # delete or import arbitrary edits. Keep only the exact static approved
    # single-file result. This is the historical patch-repair defect fix.
    dest = worktree / _TARGET
    if dest.is_symlink() or not dest.is_file() or dest.read_bytes()!=patch:
        raise RepairStop("BSA384_RESUMED_REPAIR_PATCH_BYTES_CHANGED")
    if Path(_git("-C",str(worktree),"rev-parse","--show-toplevel")).resolve()!=worktree.resolve():
        raise RepairStop("BSA384_RESUMED_REPAIR_REPOSITORY_IDENTITY_CHANGED")
    if _git("-C",str(worktree),"branch","--show-current")!=branch:
        raise RepairStop("BSA384_RESUMED_REPAIR_BRANCH_CHANGED")
    head=_git("-C",str(worktree),"rev-parse","HEAD")
    if head==base:
        changes=_git("-C",str(worktree),"status","--porcelain").splitlines()
        if (len(changes)!=1 or changes[0][3:]!=_TARGET or
                changes[0][:2] not in (" M","M ","MM")):
            raise RepairStop("BSA384_RESUMED_REPAIR_HAS_UNTRUSTED_CHANGES")
        _tests_and_gates(worktree)
        _git("-C",str(worktree),"add","--",_TARGET)
        _git("-C",str(worktree),"diff","--cached","--check")
        changed = _git("-C",str(worktree),"diff","--cached","--name-only").splitlines()
        if changed != [_TARGET]:
            raise RepairStop("BSA384_REPAIR_HAS_OTHER_CHANGED_FILES")
        _git("-C",str(worktree),"commit","-m",
             "BSA384: automatic verified A88 original-source preflight wiring")
        head=_git("-C",str(worktree),"rev-parse","HEAD")
    else:
        if not owner.SHA40.fullmatch(head):
            raise RepairStop("BSA384_RESUMED_COMMITTED_SHA_UNTRUSTED")
        _git("-C",str(worktree),"merge-base","--is-ancestor",base,head)
        if _git("-C",str(worktree),"status","--porcelain"):
            raise RepairStop("BSA384_RESUMED_COMMIT_UNCOMMITTED_CHANGES")
        changed=_git("-C",str(worktree),"diff","--name-only",base,head).splitlines()
        if changed != [_TARGET]:
            raise RepairStop("BSA384_RESUMED_COMMIT_UNTRUSTED_FILES")
        _tests_and_gates(worktree)
    if not owner.SHA40.fullmatch(head):
        raise RepairStop("BSA384_COMMITTED_REPAIR_HEAD_INVALID")
    return _save({
        "recipe":RECIPE, "status":"REPAIR_PREPARED",
        "baseHead":base, "branch":branch, "headSha":head,
        "target":_TARGET, "prePatchSha256":_BASE_CONTROLLER_SHA,
        "postPatchSha256":_sha(patch), "noCodex":True,
        "scientificAcceptanceChanged":False,
    })


def _publish_prepared(record: dict) -> dict:
    branch = record["branch"]
    local = _path_for(record["baseHead"])
    if _git("-C",str(local),"rev-parse","HEAD") != record["headSha"]:
        raise RepairStop("BSA384_PREPARED_REPAIR_COMMIT_DRIFT")
    if _git("-C",str(local),"status","--porcelain"):
        raise RepairStop("BSA384_PREPARED_REPAIR_WORKTREE_DIRTY")
    _git("-C",str(local),"push","-u","origin",branch,timeout=120)
    # A PR may exist after an interrupted create; query it first.
    try:
        info = json.loads(_gh("pr","view",branch,"--repo",owner.REPO,
                              "--json","number,headRefOid,baseRefName",timeout=45))
    except RepairStop:
        _gh("pr","create","--repo",owner.REPO,"--head",branch,
            "--base",owner.DEV_BRANCH,
            "--title","BSA384: automatic original-source A88 proof preflight",
            "--body",
            "Reviewed SHA-pinned BSA384 deterministic repair. A88 Serway proof rechecked; no Codex, paid provider, fabricated signed science or public release.",
            timeout=80)
        info = json.loads(_gh("pr","view",branch,"--repo",owner.REPO,
                              "--json","number,headRefOid,baseRefName"))
    if (info.get("headRefOid") != record["headSha"]
        or info.get("baseRefName") != owner.DEV_BRANCH
        or type(info.get("number")) is not int):
        raise RepairStop("BSA384_PREPARED_REPAIR_PR_IDENTITY_CHANGED")
    return _save({**record,"prNumber":info["number"],"status":"REPAIR_PR_SUBMITTED"})


def _check_and_integrate(record: dict) -> dict:
    if owner._repo_guard() != record["baseHead"]:
        raise RepairStop("BSA384_REVIEWED_BASE_DRIFT_REQUIRES_REBASE")
    pr = json.loads(_gh("pr","view",str(record["prNumber"]),
                        "--repo",owner.REPO,
                        "--json","state,baseRefName,headRefName,headRefOid,mergeable,files,statusCheckRollup",
                        timeout=50))
    if (pr.get("state") != "OPEN" or pr.get("baseRefName") != owner.DEV_BRANCH
        or pr.get("headRefName") != record["branch"]
        or pr.get("headRefOid") != record["headSha"]
        or pr.get("mergeable") != "MERGEABLE"):
        raise RepairStop("BSA384_REVIEWED_REPAIR_PR_DRIFT")
    if [x.get("path") for x in pr.get("files",[])] != [_TARGET]:
        raise RepairStop("BSA384_AUTO_REPAIR_PR_CHANGED_OTHER_FILES")
    checks = pr.get("statusCheckRollup",[])
    if len(checks)<2 or any(x.get("status") != "COMPLETED" or
                            x.get("conclusion") != "SUCCESS" for x in checks):
        return record  # no merge until both exact reviewer/hosted checks pass
    if owner._ci_state(record["headSha"],record["branch"]) != "BSA382_EXACT_HOSTED_CI_PASSED":
        return record
    remote = _git("ls-remote","origin","refs/heads/"+owner.DEV_BRANCH).split()
    if len(remote)!=2 or remote[0]!=record["baseHead"]:
        raise RepairStop("BSA384_TARGET_HEAD_CHANGED_PREMERGE")
    _gh("pr","merge",str(record["prNumber"]),"--repo",owner.REPO,"--merge",
        "--subject","BSA384 verified immutable automatic repair: A88 source preflight",
        "--body","BSA384 pre-reviewed static source fix; both hosted checks green. Never GitHub main or academic PASS.",
        timeout=120)
    return _save({**record,"status":"REPAIR_MERGED_WAIT_EXACT_CI"})


def _reconcile_merged(record: dict) -> dict:
    # The ordinary controller's same-head CI-safe fast-forward will integrate.
    pr = json.loads(_gh("pr","view",str(record["prNumber"]),
                       "--repo",owner.REPO,
                       "--json","state,mergeCommit,baseRefName"))
    if pr.get("state") != "MERGED" or pr.get("baseRefName") != owner.DEV_BRANCH:
        raise RepairStop("BSA384_REPAIR_MERGE_RECEIPT_MISSING")
    merged = pr.get("mergeCommit",{}).get("oid")
    if not owner.SHA40.fullmatch(str(merged)):
        raise RepairStop("BSA384_REPAIR_MERGE_SHA_MISSING")
    if owner._repo_guard()!=merged:
        # Wait for exact postmerge push + PR CI then safe FF by core controller.
        return record
    if owner._ci_state(merged) != "BSA382_EXACT_HOSTED_CI_PASSED":
        return record
    return _save({**record,"status":"REPAIR_COMPLETED","mergeHead":merged})


def tick() -> dict[str,Any]:
    """Autonomous history-first repair + test + CI-gated private integration."""
    owner._host_guard()
    with owner.SingleFlight():
        prior = _read_manifest()
        head = owner._repo_guard()
        if prior is None:
            state = owner._load_state()
            if (state.get("state") != "BSA382_ACTIVE_DETERMINISTIC_ENGINEERING_NO_CODEX"
                or state.get("lastCI") != "BSA382_EXACT_HOSTED_CI_PASSED"
                or state.get("nextAction") != _TRIGGER
                or state.get("lastHead") != head
                or type(state.get("academicCountConfirmedOnDell")) is not int
                or state["academicCountConfirmedOnDell"] < 86):
                return {"status":"BSA384_NO_ELIGIBLE_APPROVED_REPAIR","academicAcceptanceAdvanced":False}
            # Historical signed proof registry is checked before a new remedy.
            history = owner.ROOT/"docs"/"recurrence_registry.json"
            if history.is_symlink() or not history.is_file() or history.stat().st_size>2_000_000:
                raise RepairStop("BSA384_TRUSTED_RECURRENCE_REGISTRY_MISSING")
            items=json.loads(history.read_text("utf8")).get("incidents",[])
            linked={row.get("id") for row in items if isinstance(row,dict)}
            if not {"BSA-20261202-381","BSA-20261202-382","BSA-20261202-383"}.issubset(linked):
                raise RepairStop("BSA384_PREVIOUS_SUCCESSFUL_REMEDIES_UNAVAILABLE")
            prior = _prepare_verified_branch(head)
        if prior["status"]=="REPAIR_PREPARED":
            prior=_publish_prepared(prior)
        if prior["status"]=="REPAIR_PR_SUBMITTED":
            prior=_check_and_integrate(prior)
        if prior["status"]=="REPAIR_MERGED_WAIT_EXACT_CI":
            prior=_reconcile_merged(prior)
        return {"status":"BSA384_"+prior["status"],
                "prNumber":prior.get("prNumber"),
                "baseHead":prior.get("baseHead"),
                "repairHead":prior.get("headSha"),
                "academicAcceptanceAdvanced":False,
                "noCodex":True,
                "publicationAuthorized":False}

def isolate_unresolved_blocker() -> dict[str, Any]:
    """History-first failure isolation; continue unrelated read-only lanes.

    Never reset a dirty checkout, re-sign source, replay external model calls,
    or pretend diagnostic checks are an engineering patch.
    """
    owner._host_guard()
    with owner.SingleFlight():
        state=owner._load_state()
        head=state.get("lastHead")
        code=state.get("lastErrorCode") or state.get("state")
        if not isinstance(code,str) or len(code)>120:
            code="BSA384_UNCLASSIFIED_OWNER_FAILURE"
        if not isinstance(head,str) or not owner.SHA40.fullmatch(head):
            head="0"*40
        family=("SOURCE_OR_RECEIPT_UNTRUSTED"
                if any(word in code for word in (
                    "HASH_MISMATCH","SIGNATURE","TAMPERED","SOURCE_UNTRUSTED"))
                else "MISSING_SCIENTIFIC_CODE_PRODUCER"
                if "PROOF" in code or "PRODUCER" in code
                else "TRANSIENT_BOUNDED_RETRY_NEXT_CYCLE"
                if any(word in code for word in ("TIMED_OUT","CI_RUNNING","GH_UNAVAILABLE"))
                else "UNVERIFIED_LOCAL_ENGINEERING_BLOCKER")
        prior_path=owner.STATUS_DIR/"bsa384-blocker.json"
        prior={}
        if prior_path.exists():
            if prior_path.is_symlink() or prior_path.stat().st_size>5000:
                raise RepairStop("BSA384_PRIOR_BLOCKER_RECORD_UNSAFE")
            prior=json.loads(prior_path.read_text("utf8"))
        fingerprint=sha256((head+"|"+code+"|"+family).encode("utf8")).hexdigest()
        repeated=prior.get("fingerprint")==fingerprint
        attempts=min(1000,prior.get("occurrences",0)+1) if repeated else 1
        lanes={}
        # Always continue independent source-free, read-only verification
        # even when the blocked academic operation remains quarantined.
        try:
            safe_read_only_lanes = owner._repo_guard()==head
        except owner.SafetyStop:
            safe_read_only_lanes = False
        if family!="SOURCE_OR_RECEIPT_UNTRUSTED" and safe_read_only_lanes:
            for lane,entry in (
                ("recurrence_contract","scripts/check_regression_contract.py"),
                ("content_structure","scripts/validate_content.py"),
            ):
                try:
                    _run_checked([sys.executable,"-B",entry],
                                 cwd=owner.ROOT,timeout=150)
                    lanes[lane]="VERIFIED_PASS_NO_ACADEMIC_ACCEPTANCE"
                except RepairStop as exc:
                    lanes[lane]=exc.code
        report={
            "status":"BSA384_BLOCKED_OPERATION_ISOLATED",
            "errorCode":code,"failureFamily":family,"fingerprint":fingerprint,
            "occurrences":attempts,"head":head,
            "independentLaneResults":lanes,
            "nextAction":(
                "RETRY_ONLY_AFTER_NEXT_SCHEDULE_READ_ONLY_PREFLIGHT"
                if family=="TRANSIENT_BOUNDED_RETRY_NEXT_CYCLE" else
                "SOURCE_HISTORY_QUARANTINED_NO_SIGNATURE_WRITES"
                if family=="SOURCE_OR_RECEIPT_UNTRUSTED" else
                "SOURCE_REVIEWED_NON_CODEX_CODE_PRODUCER_REQUIRED"
            ),
            "codexAllowed":False,
            "academicAcceptanceAdvanced":False,
            "publicationAuthorized":False,"recordedAt":owner.utcnow(),
        }
        owner._atomic_json(prior_path,report)
        return report
