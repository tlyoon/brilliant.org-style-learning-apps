"""BSA410: source-bound full science prompt/hints 102-104 admissions.

Precondition: BSA409 reviewed merge and genuine 101st original Serway proof.
Independent source V36, registry, exact 101/102/103 predecessor, distinct
private HMAC receipts, cross-main readback. This code is WIP until rebased,
hosted CI green and real owner source evidence. No general AI author.
"""
from __future__ import annotations
import json
from pathlib import Path

from app_generator.runtime.v3_academic_proof_registry_receipt import (
    _STATUS as _REGISTRY_STATUS,verify_registry_audit,
)
from app_generator.runtime.v3_first_academic_proof_admission import _bound_inputs
from app_generator.runtime.v3_five_stage_completion import _hash
from app_generator.runtime.v3_incremental_signed_science_progress import (
    TOTAL,validate_independent_stage,
)
from app_generator.runtime.v3_long_horizon_development import (
    _SHA40,_read_signed,read_long_horizon_development,
)
from app_generator.runtime.v3_mechanics_models_accessibility_academic_admission import (
    _source as _access_source,verify_accessibility1,
    _CONFIG as _ACCESS_CONFIG,
)
from app_generator.runtime.v3_native_release_adapter import _v6_checkpoint
from app_generator.runtime.v3_revised_source_proof_rebinding import _signed
from app_generator.validation.full_semantic_proof_queue import SHA
from app_generator.validation.section91_formal_physics import (
    _SOURCE_SHA,_CANDIDATE_SHA,_digest,
)
from app_generator.validation.section91_mechanics_models_prompt_hints_full_science_proof import (
    _ACTIVITY,_PATHS,_KIND,independently_prove_prompt_and_hints_science,
)

_CONFIG={
    i:{
        "count":102+i,
        "frontier":
          f"BOSLA_ACADEMIC_MECHANICS_MODELS_FULL_HINTS_STEP{i}_FRONTIER_V1.json",
        "receipt":
          f"BOSLA_ACADEMIC_MECHANICS_MODELS_FULL_HINTS_STEP{i}_A{102+i}_V1.json",
        "key":f"mechanicsModelsFullHintsStep{i}ReceiptSha256",
        "previousKey":(_ACCESS_CONFIG[1]["key"] if i==0 else
                       f"mechanicsModelsFullHintsStep{i-1}ReceiptSha256"),
    } for i in range(3)
}
_FRONTIER0=_CONFIG[0]["frontier"]
_FRONTIER1=_CONFIG[1]["frontier"]
_FRONTIER2=_CONFIG[2]["frontier"]


def _prior(*,private:Path,head:str,index:int)->dict:
    before=verify_accessibility1(private=private) if index==0 else _verify(
        private=private,index=index-1)
    validate_independent_stage(
        result=before,head=head,expected_count=_CONFIG[index]["count"]-1)
    if not SHA.fullmatch(str(before.get(_CONFIG[index]["previousKey"]))):
        raise ValueError("BSA410_AUTHENTIC_101_TO_103_ORIGINAL_SOURCE_SIGNATURE_REQUIRED")
    return before


def _source(*,private:Path,ready:dict,historical:bool)->tuple:
    folder,v36,part,access,feedback,audit=_access_source(
        private=private,ready=ready,historical=historical)
    _,_,_,pdf,candidate=_bound_inputs(
        private,ready,allow_historical=historical)
    new=independently_prove_prompt_and_hints_science(
        source_pdf=pdf,candidate_path=candidate)
    if (new.get("status")!=
            "BSA410_ORIGINAL_SERWAY_THREE_FULL_SCIENCE_PROOFS_NOT_ADMITTED"
            or new.get("taskCount")!=3
            or new.get("newAcademicAdmissions")!=0
            or new.get("academicAcceptanceAdvanced") is not False
            or new.get("newProviderCalls")!=0
            or new.get("publicationAuthorized") is not False
            or new.get("sourceSha256")!=_SOURCE_SHA
            or new.get("candidateSha256")!=_CANDIDATE_SHA
            or access.get("blockedUnrelatedPrerequisite",{}).get(
                "academicAcceptanceAuthorized") is not False
            or audit.get("status")!=_REGISTRY_STATUS
            or audit.get("sourceBoundRegistryAudit",{}).get("signedV36Sha256")
               !=v36["integritySha256"]):
        raise ValueError("BSA410_SELECTED_SERWAY_SIGNED_SOURCE_CHAIN_UNVERIFIED")
    rows=part.get("activity",{}).get("evidenceRows")
    if not isinstance(rows,list):
        raise ValueError("BSA410_SIGNED_V36_SOURCE_ROWS_REQUIRED")
    for i,task in enumerate(new["tasks"]):
        matching=[r for r in rows if r.get("taskId")==task["taskId"]]
        if (len(matching)!=1
                or matching[0].get("kind")!=_KIND
                or matching[0].get("evidenceClass")!=
                   "SOURCE_DERIVED_FORMAL_ANSWER_MODEL_NOT_FULL_CLAUSE_TRUTH"
                or matching[0].get("status")!=
                   "BOUNDED_SUPPORT_ONLY_REVIEW_REQUIRED"
                or matching[0].get("surfaceSha256")!=task["surfaceSha256"]
                or task.get("activityId")!=_ACTIVITY
                or task.get("kind")!=_KIND
                or task.get("surfacePath")!=_PATHS[i]
                or task.get("academicTaskAccepted") is not False
                or task.get("publicationAuthorized") is not False
                or not SHA.fullmatch(task["taskId"])):
            raise ValueError("BSA410_SIGNED_V36_FULL_SCIENCE_ROW_CHANGED")
    return folder,v36,part,new,access,feedback,audit


def _body(*,index:int,ready:dict,previous:dict,source:tuple)->dict:
    cfg=_CONFIG[index]
    _,v36,part,science,access,feedback,audit=source
    ids=previous["acceptedAcademicTaskIds"]
    task=science["tasks"][index]
    if (len(ids)!=cfg["count"]-1 or len(set(ids))!=len(ids)
            or ids[89:92]!=access["priorTargetTaskIds"]
            or ids[92:95]!=access["priorItemTaskIds"]
            or ids[95:99]!=[t["taskId"] for t in feedback["tasks"]]
            or ids[99:101]!=[t["taskId"] for t in access["tasks"]]
            or ids[101:101+index]!=[
                t["taskId"] for t in science["tasks"][:index]]
            or task["taskId"] in ids
            or task.get("activityId")!=_ACTIVITY
            or task.get("kind")!=_KIND
            or task.get("surfacePath")!=_PATHS[index]
            or task.get("academicTaskAccepted") is not False
            or task.get("publicationAuthorized") is not False):
        raise ValueError("BSA410_GENUINE_101_TO_104_PREDECESSOR_OR_SCIENCE_REQUIRED")
    return {
        **ready,
        "status":f"BSA410_ORIGINAL_SERWAY_FULL_SCIENCE_STEP{index}_ADMITTED",
        "sourceSha256":_SOURCE_SHA,
        "candidateSha256":_CANDIDATE_SHA,
        "signedV36Sha256":v36["integritySha256"],
        "eighteenthSourcePartitionSha256":part["integritySha256"],
        "sourceRegistryAuditSha256":audit["integritySha256"],
        "priorAcademicTaskIds":ids,
        "priorSignedReceiptSha256":previous[cfg["previousKey"]],
        "newOriginalFullScientificMeaning":json.loads(
            json.dumps(task,ensure_ascii=False)),
        "allThreeScienceTasksSha256":_digest(science["tasks"]),
        "sourcePhysicsWitnessSha256":_digest(science["independentPhysics"]),
        "unrelatedPrerequisiteQuarantined":True,
        "newIndependentlyAdmittedAcademicTasks":1,
        "totalAcademicTaskAcceptances":cfg["count"],
        "fullAcademicTasksStillOpen":TOTAL-cfg["count"],
        "completeAcademicProofGatesStillOpen":90,
        "fullAcademicActivityPASS":0,
        "newProviderCalls":0,
        "publicationAuthorized":False,
    }


def _frontier_body(index:int,ready:dict,receipt:dict)->dict:
    count=_CONFIG[index]["count"]
    return {
        **ready,
        "status":f"BSA410_ORIGINAL_FULL_SCIENCE_STEP{index}_ACCEPTED",
        "sourceSha256":_SOURCE_SHA,
        "candidateSha256":_CANDIDATE_SHA,
        "newSourceReceiptSha256":receipt["integritySha256"],
        "newAcceptedTaskId":receipt["newOriginalFullScientificMeaning"]["taskId"],
        "cumulativeAcademicTasksAccepted":count,
        "fullAcademicTasksStillOpen":TOTAL-count,
        "completeAcademicProofGatesStillOpen":90,
        "fullAcademicActivityPASS":0,
        "publicationAuthorized":False,
    }


def _verify_receipt(*,index:int,private:Path,ready:dict,
                    historical:bool,previous:dict)->tuple:
    source=_source(private=private,ready=ready,historical=historical)
    receipt=_signed(source[0],_CONFIG[index]["receipt"],ready)
    expected=_body(index=index,ready=ready,previous=previous,source=source)
    if (receipt.get("integritySha256")!=_hash(expected)
            or receipt.get("newOriginalFullScientificMeaning")!=
               expected["newOriginalFullScientificMeaning"]):
        raise ValueError("BSA410_TAMPERED_ORIGINAL_FULL_SCIENCE_RECEIPT")
    return receipt,source


def _admit(*,private:Path,index:int)->dict:
    cfg=_CONFIG[index]
    frontier=private/"long-horizon-development"/cfg["frontier"]
    if frontier.is_symlink() or frontier.parent.is_symlink():
        raise ValueError("BSA410_UNSAFE_PRIVATE_HMAC_RECEIPT")
    if frontier.exists():
        return _verify(private=private,index=index)
    cp=read_long_horizon_development(private)
    ready={k:cp[k] for k in ("gitHead","proposalSha256")}
    prev=_prior(private=private,head=ready["gitHead"],index=index)
    source=_source(private=private,ready=ready,historical=False)
    registry=verify_registry_audit(private=private)
    if (registry.get("gitHead")!=ready["gitHead"]
            or registry.get("signedV36Sha256")!=source[1]["integritySha256"]
            or registry.get("registryReceiptSha256")!=source[6]["integritySha256"]
            or cp.get("signedV36ReceiptSha256")!=source[1]["integritySha256"]
            or registry.get("independentlyAcceptedAcademicTasks")!=2):
        raise ValueError("BSA410_CURRENT_SERWAY_V36_SOURCE_REGISTRY_REQUIRED")
    receipt=_v6_checkpoint(
        source[0]/cfg["receipt"],
        _body(index=index,ready=ready,previous=prev,source=source))
    reopened,_=_verify_receipt(
        index=index,private=private,ready=ready,
        historical=False,previous=prev)
    if receipt!=reopened:
        raise ValueError("BSA410_NEW_HMAC_RECEIPT_READBACK_CHANGED")
    _v6_checkpoint(frontier,_frontier_body(index,ready,receipt))
    return _verify(private=private,index=index)


def _verify(*,private:Path,index:int)->dict:
    cfg=_CONFIG[index]
    frontier=_read_signed(private/"long-horizon-development"/cfg["frontier"])
    cp=read_long_horizon_development(private)
    origin={key:frontier.get(key) for key in ("gitHead","proposalSha256")}
    now={key:cp[key] for key in ("gitHead","proposalSha256")}
    if (frontier.get("status")!=
            f"BSA410_ORIGINAL_FULL_SCIENCE_STEP{index}_ACCEPTED"
            or cp.get("sourceSha256")!=_SOURCE_SHA
            or cp.get("candidateSha256")!=_CANDIDATE_SHA
            or not _SHA40.fullmatch(str(origin["gitHead"]))
            or not SHA.fullmatch(str(origin["proposalSha256"]))):
        raise ValueError("BSA410_ORIGINAL_FULL_SCIENCE_FRONTIER_INVALID")
    prev=_prior(private=private,head=now["gitHead"],index=index)
    receipt,older=_verify_receipt(
        index=index,private=private,ready=origin,
        historical=origin!=now,previous=prev)
    v36=receipt["signedV36Sha256"]
    if origin!=now:
        current=_source(private=private,ready=now,historical=False)
        if (current[3]["tasks"]!=older[3]["tasks"]
                or current[3]["independentPhysics"]!=
                   older[3]["independentPhysics"]
                or current[4]["blockedUnrelatedPrerequisite"]!=
                   older[4]["blockedUnrelatedPrerequisite"]):
            raise ValueError("BSA410_CROSS_HEAD_SERWAY_FULL_SCIENCE_CHANGED")
        v36=current[1]["integritySha256"]
    if (v36!=cp.get("signedV36ReceiptSha256")
            or frontier.get("integritySha256")!=
               _digest(_frontier_body(index,origin,receipt))):
        raise ValueError("BSA410_CHANGED_OR_TAMPERED_SIGNED_FRONTIER")
    return {
        "status":f"BSA410_ORIGINAL_FULL_SCIENCE_STEP{index}_REVERIFIED",
        "currentGitHead":now["gitHead"],
        "batchProofOriginGitHead":origin["gitHead"],
        "carriedAcrossGitHead":origin!=now,
        "acceptedAcademicTaskIds":[
            *prev["acceptedAcademicTaskIds"],
            older[3]["tasks"][index]["taskId"]],
        cfg["key"]:receipt["integritySha256"],
        "independentlyAcceptedAcademicTasks":cfg["count"],
        "fullAcademicTasksStillOpen":TOTAL-cfg["count"],
        "completeAcademicProofGatesStillOpen":90,
        "fullAcademicActivityPASS":0,
        "newProviderCalls":0,
        "publicationAuthorized":False,
    }


def admit_step(*,private:Path,index:int)->dict:
    if index not in _CONFIG:
        raise ValueError("BSA410_UNREVIEWED_OR_QUARANTINED_TASK")
    return _admit(private=private,index=index)


def verify_step(*,private:Path,index:int)->dict:
    if index not in _CONFIG:
        raise ValueError("BSA410_UNREVIEWED_OR_QUARANTINED_TASK")
    return _verify(private=private,index=index)


def verify_full_hint0(*,private:Path)->dict:
    return _verify(private=private,index=0)


def verify_full_hint1(*,private:Path)->dict:
    return _verify(private=private,index=1)


def verify_full_hint2(*,private:Path)->dict:
    return _verify(private=private,index=2)
