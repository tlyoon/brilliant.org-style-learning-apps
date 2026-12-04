"""BSA280: classify academic failures, dispatch independent safe repairs.

Academic proofs remain separate from engineering recovery. A repeated original
textbook acceptance failure must not re-sign a failing source, replay unknown
provider requests, or rerun V1-V36 endlessly without any code/evidence change.
This module produces bounded decisions and NEVER academic PASS.
"""
from __future__ import annotations
from hashlib import sha256
import json
import re
from typing import Any

OWNER_V36_FAILURE_EVENT = "BSA355_OWNER_V36_CHILD_UNVERIFIED"
OWNER_V36_WRAPPER_CODE = "BSA276_NORMAL_OWNER_V36_WORKER_NOT_SUCCESSFUL"
_SAFE_FAILURE_CODE = re.compile(r"(?:BSA[0-9]{3}|V[0-9]{1,3})_[A-Z0-9_]{5,95}")

SAFETY_CODES=(
    "SOURCE_HASH_MISMATCH","SOURCE_SHA256_MISMATCH",
    "SOURCE_BINDING_MISMATCH","SOURCE_DOCUMENT_CHANGED",
    "HMAC_MISMATCH","RECEIPT_TAMPERED","SIGNATURE_INVALID",
    "ORIGINAL_SOURCE_UNAVAILABLE","UNTRUSTED_SOURCE",
    "FORGED_ACADEMIC","UNAUTHORIZED_PROVIDER_REPLAY",
    "BSA280_SOURCE_UNTRUSTED",
    "BSA264_ORIGINAL_SOURCE_OR_FROZEN_PACKAGE_INTEGRITY",
    "BSA264_SIGNED_ROOT_TASK_EVIDENCE_WRONG",
    "BSA264_PRIVATE_SIGNED_PARTITION_INTEGRITY",
    "BSA355_OWNER_V36_INDEPENDENT_READBACK_MISMATCH",
    "V21_EXACT_SIGNED_PREVIOUS_STAGE_REQUIRED",
    "V3_NATIVE_ADAPTER_PREVIEW_HASH_NOT_VERIFIED",
    "V3_NATIVE_ADAPTER_STAGED_PACKAGE_CHANGED",
    "V3_STALE_OR_FORGED_REVIEW_PROMPT",
)
TRANSIENT_CODES=(
    "CONNECTIONRESETERROR","CONNECTION REFUSED",
    "NETWORK_UNREACHABLE","TIMED OUT","TIMEOUTEXPIRED",
    "SERVERERROR","HTTP 502","HTTP 503","HTTP 504",
    "GH_UNAVAILABLE","SELENIUM TIMEOUT","ERR_CONNECTION",
    "BSA355_OWNER_V36_LOCK_ALREADY_HELD",
    "V13_GH_READ_TRANSIENT_","V13_GH_READ_RATE_LIMITED",
    "V6_GH_READ_TRANSIENT_", "V6_GH_READ_RATE_LIMITED",
)
PROOF_CODES=(
    "PROOF_PRODUCER_REQUIRED","NOT_IMPLEMENTED",
    "NEW_SOURCE_SPECIFIC_PROOF","MISSING_PROOF_HANDLER",
    "ACADEMIC_PROOF_HANDLER_MISSING","INDEPENDENT_SEMANTIC",
    "BLOCKED_PROOF_PRODUCER","SOURCE_BOUND_PER_GATE_PROOF",
)
LOCAL_DEFECT_CODES=(
    "TRACEBACK","MODULENOTFOUNDERROR","UNBOUNDLOCALERROR",
    "ATTRIBUTEERROR","IMPORTERROR","TYPEERROR","KEYERROR",
    "VALUEERROR","SYNTAXERROR","ASSERTIONERROR",
    "UNEXPECTED_EXIT","CHILD_PROCESS_FAILED",
)
CODEX_ENVIRONMENT_CODES=(
    "HELPER_UNKNOWN_ERROR","SETUP REFRESH HAD ERRORS",
    "FAILED TO CREATE UNIFIED EXEC PROCESS",
    "FAILED TO WRITE FILE","APPROVAL POLICY IS NEVER",
    "MCP TOOL CALL REQUIRES APPROVAL",
    "SANDBOX WRITE DENIED",
)

def safe_owner_failure_code(value: object) -> str | None:
    if isinstance(value, str) and _SAFE_FAILURE_CODE.fullmatch(value):
        return value
    return None


def source_free_worker_failure_code(exc: Exception) -> str:
    if isinstance(exc, (ValueError, RuntimeError)) and len(exc.args) == 1:
        if code := safe_owner_failure_code(exc.args[0]):
            return code
    return "BSA355_OWNER_V36_CHILD_EXCEPTION_REDACTED"


def exact_owner_failure_code(log_excerpt:str)->str|None:
    """Extract only a real bounded owner failure JSON marker, never private text.

    BSA294: the old 20KB diagnostic tail erased the BSA284 failure beneath
    a large source-free summary, leaving only MISSING_SCIENCE_PRODUCER.
    A specific signed/source-safe repair worker needs the actual fault code.
    Do not trust arbitrary generated code quotes as a failure event.
    """
    if not isinstance(log_excerpt,str):
        return None
    marker=None
    child_marker=None
    for line in log_excerpt[-1_000_000:].splitlines():
        line=line.strip()
        if (not line.startswith("{") or len(line)>3000
            or '"errorCode"' not in line):
            continue
        try:
            event=json.loads(line)
        except (ValueError,TypeError):
            continue
        if not isinstance(event, dict):
            continue
        code = safe_owner_failure_code(event.get("errorCode"))
        if code is None:
            continue
        if (event.get("status") == OWNER_V36_FAILURE_EVENT
                and event.get("academicAcceptanceAdvanced") is False
                and event.get("publicationAuthorized") is False):
            child_marker = code
            continue
        if (event.get("status") != "BSA276_ELIGIBLE_ACADEMIC_STEP_UNVERIFIED"
                or event.get("errorClass") not in ("ValueError", "KeyError")):
            continue
        if (event.get("errorClass")=="KeyError"
                and not code.startswith("BSA303_KEY_ERROR_")):
            continue
        marker = child_marker if code == OWNER_V36_WRAPPER_CODE and child_marker else code
        child_marker = None
    return marker


def _matches(text:str,codes:tuple[str,...])->bool:
    upper=text.upper()
    return any(x in upper for x in codes)

def classify_owner_failure(*,exit_code:int,log_excerpt:str)->str:
    """Safety classification has absolute precedence over retry instructions."""
    if type(exit_code) is not int:
        raise ValueError("BSA280_OWNER_EXIT_CODE_REQUIRED")
    if exit_code==0:
        return "OWNER_SUCCESS_VERIFY_SEPARATELY"
    code = exact_owner_failure_code(log_excerpt)
    excerpt = log_excerpt[-20000:] + "\n" + (code or "")
    if _matches(excerpt,SAFETY_CODES):
        return "SOURCE_OR_SIGNATURE_UNTRUSTED"
    if exit_code==125:
        # BSA283: parent heartbeat without child output is not progress.
        # This is an implementation/performance fault; never infer PASS.
        return "LOCAL_OWNER_IMPLEMENTATION_DEFECT"
    if code and _matches(code, TRANSIENT_CODES):
        return "TRANSIENT_OWNER_DEPENDENCY"
    if _matches(excerpt,PROOF_CODES):
        return "MISSING_SCIENCE_PRODUCER"
    if _matches(excerpt,LOCAL_DEFECT_CODES):
        return "LOCAL_OWNER_IMPLEMENTATION_DEFECT"
    if exit_code==124 or _matches(excerpt,TRANSIENT_CODES):
        return "TRANSIENT_OWNER_DEPENDENCY"
    return "UNCLASSIFIED_OWNER_FAILURE"

def classify_codegen_failure(*,exit_code:int,log_excerpt:str,
                             changed_files:bool)->str:
    if type(exit_code) is not int:
        raise ValueError("BSA280_CODEX_EXIT_CODE_REQUIRED")
    if _matches(log_excerpt[-20000:],CODEX_ENVIRONMENT_CODES):
        return "CODEX_LOCAL_SANDBOX_WRITE_OR_EXEC_FAILURE"
    if exit_code!=0:
        return "CODEX_EXECUTION_FAILED_PRESERVE_ANY_PATCH"
    if changed_files:
        return "CODEX_CODE_CHANGED_TESTS_AND_REVIEW_REQUIRED"
    return "CODEX_NO_CHANGE_NOT_ACADEMIC_PROGRESS"

def owner_recovery_plan(*,state:dict[str,Any],head:str,
                        exit_code:int,log_excerpt:str)->dict[str,Any]:
    """Persist repeated failure fingerprints without textbook/private raw text."""
    if not isinstance(state,dict) or len(head)!=40 or any(
            c not in "0123456789abcdef" for c in head):
        raise ValueError("BSA280_AUTHENTIC_OWNER_HEAD_REQUIRED")
    issue=classify_owner_failure(exit_code=exit_code,log_excerpt=log_excerpt)
    # Error logs contain timestamps, per-run elapsed seconds, temporary
    # names and child PIDs. Hash the *classified failure family*, not raw
    # changing tail bytes, or every identical recurrence would look new
    # and re-run the full 10-minute owner pipeline forever.
    fingerprint=sha256((head+"|"+str(exit_code)+"|"+issue).encode(
        "utf8")).hexdigest()
    prior=state.get("academicFailure")
    repeated=(isinstance(prior,dict)
              and prior.get("head")==head
              and prior.get("fingerprint")==fingerprint)
    count=(int(prior.get("count",0))+1 if repeated else 1)
    if issue=="SOURCE_OR_SIGNATURE_UNTRUSTED":
        mode="QUARANTINE_ACADEMIC_ACCEPTANCE_AND_SOURCE_WRITES"
    elif issue=="TRANSIENT_OWNER_DEPENDENCY" and count==1:
        mode="BOUNDED_RETRY_ON_NEXT_SCHEDULE"
    else:
        mode="DISPATCH_INDEPENDENT_SOURCE_SAFE_CODE_REPAIR"
    result={
        "head":head,"exitCode":exit_code,"classification":issue,
        "fingerprint":fingerprint,"count":min(count,1000),
        "mode":mode,"academicPASS":False,
        "replayUnknownProviderRequests":False,
        "publicationAuthorized":False,
    }
    state["academicFailure"]=result
    return result

def should_skip_unchanged_owner(state:dict[str,Any],head:str)->bool:
    failure=state.get("academicFailure")
    return (
        isinstance(failure,dict) and failure.get("head")==head
        and failure.get("mode")==
            "DISPATCH_INDEPENDENT_SOURCE_SAFE_CODE_REPAIR"
        and state.get("lastOwnerHead")!=head
    )

def needs_coding_recovery(*,classification:str,previous_failures:int)->bool:
    if previous_failures<0:
        raise ValueError("BSA280_INVALID_FAILURE_COUNT")
    return (classification in {
        "CODEX_LOCAL_SANDBOX_WRITE_OR_EXEC_FAILURE",
        "CODEX_NO_CHANGE_NOT_ACADEMIC_PROGRESS",
        "CODEX_EXECUTION_FAILED_PRESERVE_ANY_PATCH",
    } and previous_failures>=1)
