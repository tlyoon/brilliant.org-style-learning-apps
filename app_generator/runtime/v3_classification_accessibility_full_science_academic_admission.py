"""BSA412: genuine A105 original Serway classification accessibility science.

Source-pinned teacher PDF/frozen 18-activity V20, signed tenth V36 partition,
HMAC-signed source registry, prior 104 genuine academic receipts, and
independent exact-current-head source readback are mandatory. Candidate
science cannot admit itself; no external LLM, Codex or student publication.
"""
from __future__ import annotations

import json
from pathlib import Path

from app_generator.runtime.v3_academic_proof_registry_receipt import (
    verify_registry_audit,
)
from app_generator.runtime.v3_first_academic_proof_admission import _bound_inputs
from app_generator.runtime.v3_five_stage_completion import _hash
from app_generator.runtime.v3_incremental_signed_science_progress import (
    TOTAL,validate_independent_stage,
)
from app_generator.runtime.v3_long_horizon_development import (
    _SHA40,_read_signed,read_long_horizon_development,
)
from app_generator.runtime.v3_mechanics_models_prompt_hints_full_academic_admission import (
    _CONFIG as _PREVIOUS_CONFIG,verify_full_hint2,
)
from app_generator.runtime.v3_native_release_adapter import _v6_checkpoint
from app_generator.runtime.v3_post_v35_semantic_task_dispatch import _PREFIX
from app_generator.runtime.v3_revised_source_proof_rebinding import _signed
from app_generator.validation.full_semantic_proof_queue import SHA
from app_generator.validation.section91_classification_accessibility_full_science_proof import (
    _ACTIVITY,_POSITION,_SURFACE,_KIND,_TASK_ID,
    independently_prove_classification_accessibility_full_science,
)
from app_generator.validation.section91_formal_physics import (
    _SOURCE_SHA,_CANDIDATE_SHA,_digest,
)

_COUNT=105
_RECEIPT="BOSLA_ACADEMIC_CLASSIFICATION_ACCESSIBILITY_A105_V1.json"
_FRONTIER="BOSLA_ACADEMIC_CLASSIFICATION_ACCESSIBILITY_A105_FRONTIER_V1.json"
_KEY="classificationAccessibilityFullScienceA105ReceiptSha256"
_PREVIOUS_KEY=_PREVIOUS_CONFIG[2]["key"]
_STATUS="BSA412_ORIGINAL_CLASSIFICATION_A105_FULL_SCIENCE_ADMITTED"
_FRONTIER_STATUS="BSA412_ORIGINAL_CLASSIFICATION_A105_SIGNED_FRONTIER"


def _prior(*,private:Path,head:str)->dict:
    previous=verify_full_hint2(private=private)
    validate_independent_stage(result=previous,head=head,expected_count=104)
    if not SHA.fullmatch(str(previous.get(_PREVIOUS_KEY))):
        raise ValueError("BSA412_GENUINE_A104_PREDECESSOR_HMAC_REQUIRED")
    return previous


def _source(*,private:Path,ready:dict,historical:bool)->tuple:
    folder,v36,_,pdf,candidate=_bound_inputs(
        private,ready,allow_historical=historical)
    part=_signed(folder,f"{_PREFIX}{_POSITION:02}.json",ready)
    activity=part.get("activity")
    rows=activity.get("evidenceRows") if isinstance(activity,dict) else None
    index=v36.get("signedPartitionHashes")
    if (not isinstance(index,list) or len(index)!=18
            or not isinstance(rows,list)
            or index[_POSITION-1]!={
                "activityId":_ACTIVITY,
                "taskCount":len(rows),
                "signedEvidenceSha256":part.get("integritySha256"),
            }
            or part.get("status")!=
               "V36_PRIVATE_BOUNDED_ACTIVITY_TASK_EVIDENCE_NOT_ACADEMIC_PASS"
            or part.get("sourceV35ReceiptSha256")!=v36.get("sourceV35ReceiptSha256")
            or part.get("sourceSha256")!=_SOURCE_SHA
            or part.get("candidateSha256")!=_CANDIDATE_SHA
            or part.get("academicPASS")!=0
            or part.get("publicationAuthorized") is not False
            or activity.get("completeAcademicPASS") is not False
            or activity.get("activityId")!=_ACTIVITY
            or activity.get("taskCount")!=len(rows)):
        raise ValueError("BSA412_SIGNED_ORIGINAL_TENTH_V36_PARTITION_REQUIRED")
    science=independently_prove_classification_accessibility_full_science(
        source_pdf=pdf,candidate_path=candidate)
    found=[r for r in rows if r.get("taskId")==science["taskId"]]
    if (len(found)!=1 or found[0].get("kind")!=_KIND
            or found[0].get("status")!="BOUNDED_SUPPORT_ONLY_REVIEW_REQUIRED"
            or found[0].get("evidenceClass")!=
               "SOURCE_DERIVED_FORMAL_ANSWER_MODEL_NOT_FULL_CLAUSE_TRUTH"
            or found[0].get("surfaceSha256")!=science["surfaceSha256"]
            or activity.get("activitySha256")!=science["activitySha256"]
            or science["taskId"]!=_TASK_ID
            or science["academicTaskAccepted"] is not False
            or science["newAcademicAdmissions"]!=0
            or science["newProviderCalls"]!=0
            or science["publicationAuthorized"] is not False):
        raise ValueError("BSA412_ORIGINAL_V36_ACCESSIBILITY_TASK_CHANGED")
    audit=verify_registry_audit(private=private)
    if (audit.get("status")!="BSA274_REGISTRY_SIGNED_A1_A2_READBACK_PASS"
            or audit.get("signedV36Sha256")!=v36.get("integritySha256")
            or not SHA.fullmatch(str(audit.get("registryReceiptSha256")))
            or audit.get("independentlyAcceptedAcademicTasks")!=2
            or audit.get("publicationAuthorized") is not False):
        raise ValueError("BSA412_SOURCE_BOUND_REGISTRY_AUDIT_REQUIRED")
    return folder,v36,part,science,audit


def _body(*,ready:dict,previous:dict,source:tuple)->dict:
    _,v36,part,science,audit=source
    ids=previous["acceptedAcademicTaskIds"]
    if (len(ids)!=104 or len(set(ids))!=104 or _TASK_ID in ids
            or science.get("taskId")!=_TASK_ID
            or science.get("kind")!=_KIND
            or science.get("surfacePath")!=_SURFACE
            or science.get("activityId")!=_ACTIVITY
            or science.get("academicTaskAccepted") is not False
            or science.get("publicationAuthorized") is not False
            or not SHA.fullmatch(str(previous.get(_PREVIOUS_KEY)))
            or science.get("newAcademicAdmissions")!=0):
        raise ValueError("BSA412_REAL_UNSIGNED_A105_AND_SIGNED_104_REQUIRED")
    return {
        **ready,
        "status":_STATUS,
        "sourceSha256":_SOURCE_SHA,
        "candidateSha256":_CANDIDATE_SHA,
        "signedV36Sha256":v36["integritySha256"],
        "signedTenthSourcePartitionSha256":part["integritySha256"],
        "sourceRegistryAuditSha256":audit["registryReceiptSha256"],
        "priorAcademicTaskIds":ids,
        "priorSignedReceiptSha256":previous[_PREVIOUS_KEY],
        "newOriginalClassificationAccessibilityFullScience":
             json.loads(json.dumps(science,ensure_ascii=False)),
        "originalScientificModelSha256":_digest(science["independentPhysics"]),
        "newIndependentlyAdmittedAcademicTasks":1,
        "totalAcademicTaskAcceptances":_COUNT,
        "fullAcademicTasksStillOpen":TOTAL-_COUNT,
        "completeAcademicProofGatesStillOpen":90,
        "fullAcademicActivityPASS":0,
        "newProviderCalls":0,
        "publicationAuthorized":False,
    }


def _frontier_body(ready:dict,receipt:dict)->dict:
    return {
        **ready,
        "status":_FRONTIER_STATUS,
        "sourceSha256":_SOURCE_SHA,
        "candidateSha256":_CANDIDATE_SHA,
        "newSourceReceiptSha256":receipt["integritySha256"],
        "newAcceptedTaskId":_TASK_ID,
        "cumulativeAcademicTasksAccepted":_COUNT,
        "fullAcademicTasksStillOpen":TOTAL-_COUNT,
        "completeAcademicProofGatesStillOpen":90,
        "fullAcademicActivityPASS":0,
        "publicationAuthorized":False,
    }


def _verify_receipt(*,private:Path,ready:dict,historical:bool,
                    previous:dict)->tuple:
    source=_source(private=private,ready=ready,historical=historical)
    receipt=_signed(source[0],_RECEIPT,ready)
    expected=_body(ready=ready,previous=previous,source=source)
    if (receipt.get("integritySha256")!=_hash(expected)
            or receipt.get("newOriginalClassificationAccessibilityFullScience")
               !=expected["newOriginalClassificationAccessibilityFullScience"]):
        raise ValueError("BSA412_TAMPERED_SOURCE_SIGNED_A105_RECEIPT")
    return receipt,source


def admit_classification_accessibility(*,private:Path)->dict:
    frontier=private/"long-horizon-development"/_FRONTIER
    if frontier.is_symlink() or frontier.parent.is_symlink():
        raise ValueError("BSA412_UNSAFE_OWNER_SIGNED_RECEIPT_PATH")
    if frontier.exists():
        return verify_classification_accessibility(private=private)
    cp=read_long_horizon_development(private)
    ready={key:cp[key] for key in ("gitHead","proposalSha256")}
    before=_prior(private=private,head=ready["gitHead"])
    source=_source(private=private,ready=ready,historical=False)
    registry=verify_registry_audit(private=private)
    if (registry.get("gitHead")!=ready["gitHead"]
            or registry.get("signedV36Sha256")!=source[1]["integritySha256"]
            or registry.get("registryReceiptSha256")!=source[4]["registryReceiptSha256"]
            or cp.get("signedV36ReceiptSha256")!=source[1]["integritySha256"]
            or registry.get("independentlyAcceptedAcademicTasks")!=2):
        raise ValueError("BSA412_CURRENT_SIGNED_V36_REGISTRY_REQUIRED")
    receipt=_v6_checkpoint(source[0]/_RECEIPT,
        _body(ready=ready,previous=before,source=source))
    reopened,_=_verify_receipt(
        private=private,ready=ready,historical=False,previous=before)
    if receipt!=reopened:
        raise ValueError("BSA412_NEW_A105_RECEIPT_HMAC_READBACK_CHANGED")
    _v6_checkpoint(frontier,_frontier_body(ready,receipt))
    return verify_classification_accessibility(private=private)


def verify_classification_accessibility(*,private:Path)->dict:
    frontier=_read_signed(private/"long-horizon-development"/_FRONTIER)
    cp=read_long_horizon_development(private)
    origin={key:frontier.get(key) for key in ("gitHead","proposalSha256")}
    now={key:cp[key] for key in ("gitHead","proposalSha256")}
    if (frontier.get("status")!=_FRONTIER_STATUS
            or cp.get("sourceSha256")!=_SOURCE_SHA
            or cp.get("candidateSha256")!=_CANDIDATE_SHA
            or not _SHA40.fullmatch(str(origin["gitHead"]))
            or not SHA.fullmatch(str(origin["proposalSha256"]))):
        raise ValueError("BSA412_SIGNED_A105_FRONTIER_INVALID")
    before=_prior(private=private,head=now["gitHead"])
    receipt,old_source=_verify_receipt(
        private=private,ready=origin,historical=origin!=now,
        previous=before)
    v36=receipt["signedV36Sha256"]
    if origin!=now:
        current=_source(private=private,ready=now,historical=False)
        if (current[3]!=old_source[3]
                or current[2]["activity"]["activityId"]!=
                   old_source[2]["activity"]["activityId"]):
            raise ValueError("BSA412_CROSS_HEAD_ORIGINAL_A105_SCIENCE_CHANGED")
        v36=current[1]["integritySha256"]
    if (v36!=cp.get("signedV36ReceiptSha256")
            or frontier["integritySha256"]!=
               _digest(_frontier_body(origin,receipt))):
        raise ValueError("BSA412_SIGNED_A105_FRONTIER_TAMPERED")
    return {
        "status":"BSA412_ORIGINAL_CLASSIFICATION_A105_REVERIFIED",
        "currentGitHead":now["gitHead"],
        "batchProofOriginGitHead":origin["gitHead"],
        "carriedAcrossGitHead":origin!=now,
        "acceptedAcademicTaskIds":[*before["acceptedAcademicTaskIds"],_TASK_ID],
        _KEY:receipt["integritySha256"],
        "independentlyAcceptedAcademicTasks":_COUNT,
        "fullAcademicTasksStillOpen":TOTAL-_COUNT,
        "completeAcademicProofGatesStillOpen":90,
        "fullAcademicActivityPASS":0,
        "newProviderCalls":0,
        "publicationAuthorized":False,
    }
