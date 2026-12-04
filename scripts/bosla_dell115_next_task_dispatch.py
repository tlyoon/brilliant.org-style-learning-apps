"""BSA385: persistent Dell-115 no-Codex scientific development successor queue.

The previous BSA384 recipe successfully created/CI-merged its *first* repair,
then its terminal REPAIR_COMPLETED record was re-reported for many cycles.
This dispatcher runs independent eligible source-bound proof producers even
while formal V36 owner rebuild is unavailable. Tasks have exact task IDs,
source/hash/head bindings and a persistent fail-isolated checkpoint.

A proof preview is NOT an academic signature. Only the existing signed V36
owner chain can admit a task to the 429 acceptance count. The Yoga6-only owner
is NOT silently invoked or bypassed on Dell-115. Missing non-Codex model
authorization never triggers Codex, API spend, private PDF upload or publication.
"""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import re
from typing import Any

from scripts import bosla_dell115_no_codex_controller as owner
from scripts.bosla_dell115_autorepair import a88_preflight

_SCHEMA = "BSA385_PERSISTENT_NEXT_TASK_QUEUE_V1"
# Exact task IDs independently rederived from original Serway + frozen V20.
_TASKS = (
    ("A88_ORIGINAL_SERWAY_EXPLANATION_MEANING",
     "f71298b7d6a7154e1b612fbce6df33cd85a684f51f1966e485c2e320a301e32d"),
    ("INTERACTIVE09_HINT0_TRILINGUAL_MEANING",
     "13769f68f675611511ec61f68c74b8a3d798fd08618bbd7dd4c051d5b2b356bd"),
    ("INTERACTIVE09_HINT1_TRILINGUAL_MEANING",
     "4f4c1a4f4093b9cf91155be1c00e11878aea7954f4d717dbf0bb8300737c9575"),
)
_OWNER_PREREQUISITE = "REBUILD_AUTHENTIC_ORIGINAL_SOURCE_SIGNED_V36_AT_CURRENT_HEAD"
_MODEL_PREREQUISITE = "AUTHOR_NEW_PROOF_PRODUCER_WITH_AUTHORIZED_NON_CODEX_BACKEND"
_MAX_HANDLERS = 3
_SHA64 = re.compile(r"[0-9a-f]{64}\Z")


class DispatchStop(Exception):
    def __init__(self, code: str):
        if not re.fullmatch(r"BSA385_[A-Z0-9_]+", code):
            code = "BSA385_UNKNOWN_DISPATCH_FAILURE"
        super().__init__(code)
        self.code = code


def _file() -> Path:
    return owner.STATUS_DIR/"bsa385-next-task-state.json"


def _events() -> Path:
    return owner.STATUS_DIR/"bsa385-events.jsonl"


def _fingerprint(*, head: str, history_sha: str) -> str:
    if not owner.SHA40.fullmatch(head) or not _SHA64.fullmatch(history_sha):
        raise DispatchStop("BSA385_EVIDENCE_FINGERPRINT_IDENTITY_MISSING")
    return sha256((
        _SCHEMA+"|"+head+"|"+history_sha+"|"+owner.SOURCE_SHA+
        "|"+owner.CANDIDATE_SHA
    ).encode("utf8")).hexdigest()


def _read() -> dict:
    path=_file()
    if not path.exists():
        return {"schema":_SCHEMA,"runs":0,"completed":{},"blocked":{},
                "generation":None,"lastNewProofs":0}
    if path.is_symlink() or path.stat().st_size>60000:
        raise DispatchStop("BSA385_UNSAFE_DISPATCH_STATE")
    try:
        value=json.loads(path.read_text("utf8"))
    except (ValueError,OSError) as exc:
        raise DispatchStop("BSA385_DISPATCH_STATE_MALFORMED") from exc
    if (not isinstance(value,dict) or value.get("schema")!=_SCHEMA
        or not isinstance(value.get("completed"),dict)
        or not isinstance(value.get("blocked"),dict)
        or type(value.get("runs")) is not int
        or value["runs"]<0):
        raise DispatchStop("BSA385_DISPATCH_STATE_UNTRUSTED")
    return value


def _compact_verified_hint_witnesses() -> list[dict]:
    from app_generator.validation.section91_mechanics_models_hints_meaning_proof import (
        independently_prove_mechanics_models_hints_meaning,
    )
    try:
        result=independently_prove_mechanics_models_hints_meaning(
            source_pdf=owner.SOURCE,candidate_path=owner.CANDIDATE,
        )
    except (KeyError,ValueError,OSError,TypeError,IndexError,ArithmeticError) as exc:
        raise DispatchStop("BSA385_ORIGINAL_SOURCE_HINT_PRODUCER_REJECTED") from exc
    if (result.get("status")!=
            "BSA385_TWO_ORIGINAL_SERWAY_TRILINGUAL_HINT_PROOFS_REPRODUCED_NOT_ADMITTED"
        or result.get("taskCount")!=2
        or result.get("sourceSha256")!=owner.SOURCE_SHA
        or result.get("candidateSha256")!=owner.CANDIDATE_SHA
        or result.get("academicAcceptanceAdvanced") is not False
        or result.get("publicationAuthorized") is not False
        or result.get("newProviderCalls")!=0
        or result.get("taskIds")!=[_TASKS[1][1],_TASKS[2][1]]):
        raise DispatchStop("BSA385_INDEPENDENT_HINT_WITNESS_NOT_VALID")
    witnesses=[]
    for row in result["tasks"]:
        if (row.get("academicTaskAccepted") is not False
            or row.get("kind")!="TRILINGUAL_MEANING_EQUIVALENCE"
            or row.get("sourceScienceTaskId") is None):
            raise DispatchStop("BSA385_UNTRUSTED_HINT_TASK_EVIDENCE")
        # Only content-free hashes and task IDs are persisted.
        witnesses.append({
            "taskId":row["taskId"],
            "sourcePassageSha256":row["sourcePassageSha256"],
            "witnessSha256":sha256(json.dumps(
                row,sort_keys=True,ensure_ascii=False,separators=(",",":")
            ).encode("utf8")).hexdigest(),
        })
    return witnesses


def _selected_owner_context() -> tuple[dict,str,str]:
    """All original source and scientific history guards before dispatch."""
    owner._host_guard()
    head=owner._repo_guard()
    if owner._ci_state(head)!="BSA382_EXACT_HOSTED_CI_PASSED":
        raise DispatchStop("BSA385_CURRENT_HEAD_CI_NOT_GREEN")
    if owner._source_preflight()!="BSA382_ORIGINAL_SOURCE_VERIFIED":
        raise DispatchStop("BSA385_ORIGINAL_SOURCE_SHA_CHANGED")
    info=owner._load_state()
    signed=info.get("academicCountConfirmedOnDell")
    if (type(signed) is not int or signed<86 or signed>429
        or info.get("lastHead")!=head
        or info.get("lastSignedReadbackForCodeHead")!=head
        or not owner.SHA40.fullmatch(str(info.get("lastSignedHead")))
        or info.get("lastSignedEvidenceFingerprint")!=owner._history_fingerprint()):
        raise DispatchStop("BSA385_OWNER_SIGNED_READBACK_NOT_CURRENT_OR_AUTHENTIC")
    if info.get("codexAllowed") is not False:
        raise DispatchStop("BSA385_CODEX_FORBIDDEN")
    return info,head,_fingerprint(
        head=head,history_sha=info["lastSignedEvidenceFingerprint"],
    )


def _ready_a88(info: dict,head: str) -> dict:
    prior=info.get("a88OriginalSourcePreflight")
    if (not isinstance(prior,dict)
        or prior.get("status")!="BSA384_A88_ORIGINAL_SERWAY_REPROVEN_NOT_ADMITTED"
        or prior.get("head")!=head
        or prior.get("taskId")!=_TASKS[0][1]
        or prior.get("academicAcceptanceAdvanced") is not False):
        raise DispatchStop("BSA385_A88_REQUIRED_ORIGINAL_SOURCE_PREFLIGHT_MISSING")
    # Independently recompute, not merely trust a cached status.
    checked=a88_preflight(
        current_head=head,previous_signed_head=info["lastSignedHead"],
        independently_signed_count=info["academicCountConfirmedOnDell"],
        previous=None,
    )
    if (checked.get("taskId")!=prior["taskId"]
        or checked.get("sourcePassageSha256")!=prior.get("sourcePassageSha256")):
        raise DispatchStop("BSA385_A88_SOURCE_EVIDENCE_CHANGED")
    return {"taskId":checked["taskId"],
            "sourcePassageSha256":checked["sourcePassageSha256"],
            "witnessSha256":sha256(json.dumps(
                checked,sort_keys=True,separators=(",",":")
            ).encode("utf8")).hexdigest()}


def _existing_model_author() -> dict:
    """No fictitious autonomous GPT-6 session or accidental paid fallback."""
    return {
        "status":"NON_CODEX_MODEL_AUTHOR_NOT_CONFIGURED",
        "modelAvailable":False,
        "codeProducerInvoked":False,
        "costAuthorizedForProvider":False,
        "nextAction":_MODEL_PREREQUISITE,
        "noCodex":True,
    }


def _append_if_changed(*, old:dict, new:dict, fresh:list[str], failed:dict) -> None:
    owner._atomic_json(_file(),new)
    # Keep meaningful events only; never write a repeating success as progress.
    if (fresh or old.get("blocked")!=new.get("blocked")
        or old.get("generation")!=new.get("generation")):
        with _events().open("a",encoding="utf8") as stream:
            stream.write(json.dumps({
                "at":owner.utcnow(),
                "head":new["head"],"generation":new["generation"],
                "newSourceBoundProofPreviews":fresh,
                "quarantinedTasks":sorted(failed),
                "academicAcceptanceAdvanced":False,
                "formalV36Rebuilt":False,
            },sort_keys=True)+"\n")


def dispatch_next_tasks() -> dict[str,Any]:
    """Find+execute all locally eligible proof-producing successors in order.

    Quarantine exact source failures, continue independent approved tasks, and
    persist a deterministic not-academic-pass checkpoint on every invocation.
    No universal self-repair promise: missing novel model backend is explicit.
    """
    with owner.SingleFlight():
        info,head,generation=_selected_owner_context()
        prior=_read()
        if prior.get("generation")!=generation:
            progress={"schema":_SCHEMA,"generation":generation,
                      "head":head,"completed":{},"blocked":{},
                      "runs":0,"lastNewProofs":0}
        else:
            progress={**prior}
        completed=dict(progress["completed"])
        blocked=dict(progress["blocked"])
        new=[]
        failed={}
        # Fresh source proofs are meaningful only once per exact code+receipt
        # generation; the next run must not count cached results as advancement.
        if _TASKS[0][0] not in completed:
            try:
                confirmed=_ready_a88(info,head)
                completed[_TASKS[0][0]]=confirmed
                new.append(_TASKS[0][0])
            except DispatchStop as exc:
                failed[_TASKS[0][0]]=exc.code
                blocked[_TASKS[0][0]]=exc.code
        if _TASKS[0][0] in completed and any(
                name not in completed for name,_ in _TASKS[1:]):
            try:
                witnesses=_compact_verified_hint_witnesses()
                if len(witnesses)!=2:
                    raise DispatchStop("BSA385_TWO_VERIFIED_HINT_WITNESSES_REQUIRED")
                for i in (1,2):
                    name,ident=_TASKS[i]
                    if witnesses[i-1]["taskId"]!=ident:
                        raise DispatchStop("BSA385_HINT_TASK_ORDER_UNTRUSTED")
                    if name not in completed:
                        completed[name]=witnesses[i-1]
                        new.append(name)
            except DispatchStop as exc:
                for name,_ in _TASKS[1:]:
                    if name not in completed:
                        failed[name]=exc.code
                        blocked[name]=exc.code
        for key in completed:
            blocked.pop(key,None)
        # The exact V36 task cannot be admitted through A88 preview.
        # Only a genuinely new signed normal owner rebuild changes this.
        old_signed_head=info["lastSignedHead"]
        awaiting_owner=old_signed_head!=head
        outstanding=[
            {
                "name":"SIGNED_V36_REBUILD_CURRENT_GIT_HEAD",
                "state":"BLOCKED_MISSING_AUTHORIZED_DELL_NATIVE_OWNER",
                "dependsOn":_OWNER_PREREQUISITE,
            },
            {
                "name":"A88_FORMAL_ACADEMIC_ADMISSION",
                "state":"BLOCKED_UNTIL_AUTHENTIC_SIGNED_V36_AND_A87_READBACK",
                "dependsOn":"SIGNED_V36_REBUILD_CURRENT_GIT_HEAD",
            },
            {
                "name":"NEXT_UNSEEN_SCIENCE_CODE_AUTHOR",
                "state":"BLOCKED_MISSING_NON_CODEX_MODEL_AUTHOR",
                "dependsOn":_MODEL_PREREQUISITE,
            },
        ] if awaiting_owner else [
            {"name":"A88_FORMAL_ACADEMIC_ADMISSION",
             "state":"NOT_COMPLETED_IN_DELL_DISPATCHER",
             "dependsOn":"INDEPENDENT_SIGNED_OWNER_READBACK"},
            {"name":"NEXT_UNSEEN_SCIENCE_CODE_AUTHOR",
             "state":"BLOCKED_MISSING_NON_CODEX_MODEL_AUTHOR",
             "dependsOn":_MODEL_PREREQUISITE},
        ]
        progress.update({
            "schema":_SCHEMA,"head":head,"generation":generation,
            "runs":progress["runs"]+1,"lastRunAt":owner.utcnow(),
            "lastNewProofs":len(new),"completed":completed,"blocked":blocked,
            "activeTaskCursor":len(completed),
            "modelAuthoring":_existing_model_author(),
            "outstanding":outstanding,
            "formalAcademicAcceptedCount":info["academicCountConfirmedOnDell"],
            "historicalSignedHead":old_signed_head,
            "academicAcceptanceAdvanced":False,
            "publicationAuthorized":False,
            "noCodex":True,
            "status":("BSA385_NEW_SOURCE_BOUND_PROOFS_REPRODUCED_NO_ACADEMIC_ADMISSION"
                      if new else
                      "BSA385_NO_NEW_ELIGIBLE_PROOF_AUTHORIZED_OWNER_OR_MODEL_REQUIRED"),
        })
        if len(new)>_MAX_HANDLERS:
            raise DispatchStop("BSA385_BOUNDED_PROOF_DISPATCH_EXCEEDED")
        _append_if_changed(old=prior,new=progress,fresh=new,failed=failed)
        next_work=owner.STATUS_DIR/"next-work.json"
        if next_work.is_file() and not next_work.is_symlink():
            work=json.loads(next_work.read_text("utf8"))
            if (work.get("verifiedDevelopmentHead")==head
                and work.get("noCodex") is True
                and work.get("publicDeploymentAuthorized") is False):
                owner._atomic_json(next_work,{
                    **work,"lastDispatchedVerifiedCodeHead":head,
                    "nextScienceTasks":outstanding,
                    "completedSourceBoundProofPreviews":len(completed),
                    "newSourceBoundProofPreviewsThisCycle":len(new),
                    "formalScientificAcceptances":info["academicCountConfirmedOnDell"],
                    "codeAuthoringProviderReady":False,
                    "nextDispatcherStatus":progress["status"],
                })
        return {
            "status":progress["status"],
            "verifiedDevelopmentHead":head,
            "sourceBoundProofPreviewsCompleted":len(completed),
            "newSourceBoundProofPreviewsThisCycle":len(new),
            "blockedOperations":outstanding,
            "academicProofTasksAccepted":info["academicCountConfirmedOnDell"],
            "academicAcceptanceAdvanced":False,
            "independentScienceVerified":True,
            "noCodex":True,"publicationAuthorized":False,
        }
