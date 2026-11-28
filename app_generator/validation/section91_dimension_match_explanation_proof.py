"""Exact force/momentum/velocity explanation for interactive activity two.

The witness is unadmitted until the owner checks the original Serway PDF and
the signed eleventh V36 partition. No textbook passage is stored here.
"""
from __future__ import annotations

from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path

from app_generator.validation.section91_formal_physics import _SOURCE_SHA, _CANDIDATE_SHA, _source_axioms, _digest
from app_generator.validation.full_semantic_proof_queue import plan_full_semantic_proofs
from app_generator.validation.source_passages import extract_pages
from app_generator.runtime.v3_selected_textbook_scientific_provenance import _source_activity_anchors

_ACTIVITY = "act-int-02-quantity-dimension-match"
_PROMPT = {"en":"e9e81cc777635f42cf7005941d577ea0c35d8630125cd601527977aac190bc50", "ms":"be3806b78a0ed089fc277bb5f33bbe774c391e139af94f8699c513604968ed98", "zh":"98c50b289dbfa4074eb51016d35c80b8d3a060bb1e578def53fbe8476b2e009f"}
_EXPLANATION = {"en":"b27acb6534f49f1bedd9365d6700da08e31cec6698f531dcce2f69717aa60190", "ms":"7487bfa97bf99060147fc6318c9ef6dfa3b08232a29d6eefeff6e8039f057c39", "zh":"1b0e22e4e38990aa71855917992a7b56c326a26dc597a95bf39b91f3ea7f2710"}
_PLACEMENTS = {"item-linear-momentum":"target-desc-momentum", "item-net-force":"target-desc-force", "item-velocity":"target-desc-velocity"}
_DIMENSIONS = {"velocity":[0,1,-1], "momentum":[1,1,-1], "force":[1,1,-2]}


def _locales(surface: dict, expected: dict) -> dict:
    if not isinstance(surface, dict) or set(surface) != {"en","ms","zh"} or any(
        not isinstance(v,str) or not v.strip() for v in surface.values()
    ):
        raise ValueError("BSA321_COMPLETE_TRILINGUAL_DIMENSION_EXPLANATION_REQUIRED")
    got = {lang:sha256(surface[lang].encode("utf8")).hexdigest() for lang in expected}
    if got != expected:
        raise ValueError("BSA321_FROZEN_DIMENSION_EXPLANATION_CHANGED")
    return got


def _model(mass:F, velocity0:F, force:F, interval:F) -> dict:
    if any(type(x) is not F for x in (mass,velocity0,force,interval)) or mass <= 0 or interval <= 0 or force == 0:
        raise ValueError("BSA321_EXACT_NONDEGENERATE_MODEL_REQUIRED")
    momentum0 = mass*velocity0
    momentum1 = momentum0+force*interval
    velocity1 = momentum1/mass
    if not (momentum1-momentum0 == force*interval and mass*(velocity1-velocity0) == force*interval
            and _DIMENSIONS["momentum"] != _DIMENSIONS["force"]
            and _DIMENSIONS["velocity"] != _DIMENSIONS["momentum"]):
        raise ValueError("BSA321_FORCE_MOMENTUM_LAW_FAILED")
    return {"mass":str(mass),"velocity0":str(velocity0),"force":str(force),"interval":str(interval),
            "momentum0":str(momentum0),"momentum1":str(momentum1),"velocity1":str(velocity1),
            "dimensions":{k:list(v) for k,v in _DIMENSIONS.items()},"placements":dict(_PLACEMENTS)}


def _models() -> list[dict]:
    return [_model(F(2),F(3),F(5),F(1,2)), _model(F(5,2),F(-4,3),F(-7,2),F(2,3))]


def independently_check_dimension_explanation_witness(proof:dict) -> None:
    if (not isinstance(proof,dict) or not isinstance(proof.get("taskId"),str)
            or len(proof["taskId"]) != 64 or any(c not in "0123456789abcdef" for c in proof["taskId"])
            or proof.get("sourceSha256") != _SOURCE_SHA or proof.get("candidateSha256") != _CANDIDATE_SHA
            or proof.get("promptLocaleSha256") != _PROMPT or proof.get("explanationLocaleSha256") != _EXPLANATION
            or proof.get("models") != _models() or proof.get("placements") != _PLACEMENTS
            or type(proof.get("sourcePageIndex")) is not int or proof["sourcePageIndex"] < 1
            or any(not isinstance(proof.get(k),str) or len(proof[k]) != 64 for k in
                   ("surfaceSha256","sourcePassageSha256","sourcePhysicsPremisesSha256"))
            or proof.get("academicTaskAccepted") is not False
            or proof.get("completeAcademicProofGatesStillOpen") != 90
            or proof.get("newProviderCalls") != 0 or proof.get("publicationAuthorized") is not False
            or proof.get("witnessSha256") != _digest({k:v for k,v in proof.items() if k != "witnessSha256"})):
        raise ValueError("BSA321_UNTRUSTED_DIMENSION_EXPLANATION_WITNESS")
    for row in proof["models"]:
        try:
            fresh = _model(*(F(row[k]) for k in ("mass","velocity0","force","interval")))
        except (KeyError,ValueError,TypeError,ZeroDivisionError) as exc:
            raise ValueError("BSA321_INVALID_EXACT_MODEL") from exc
        if row != fresh:
            raise ValueError("BSA321_MODEL_TAMPERED")


def independently_prove_dimension_explanation(*,source_pdf:Path,candidate_path:Path) -> dict:
    candidate = candidate_path.read_bytes() if candidate_path.is_file() and not candidate_path.is_symlink() else b""
    if (source_pdf.is_symlink() or not source_pdf.is_file() or not candidate
            or sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA
            or sha256(candidate).hexdigest() != _CANDIDATE_SHA):
        raise ValueError("BSA321_AUTHENTIC_ONE_SERWAY_SOURCE_AND_CANDIDATE_REQUIRED")
    axioms = _source_axioms(source_pdf,_SOURCE_SHA)
    if (axioms.get("time rate of change of the linear momentum",0) < 1
            or axioms.get("defined to be the product of the mass and velocity",0) < 1
            or axioms.get("dimensions ml/t",0) < 1):
        raise ValueError("BSA321_ORIGINAL_DIMENSION_PREMISES_MISSING")
    package = json.loads(candidate.decode("utf8"))
    activities = package.get("activities")
    if not isinstance(activities,list) or len(activities) != 18 or activities[10].get("id") != _ACTIVITY:
        raise ValueError("BSA321_FROZEN_ELEVENTH_ACTIVITY_CHANGED")
    activity = activities[10]
    prompt = _locales(activity.get("prompt"),_PROMPT)
    explanation = _locales(activity.get("explanation"),_EXPLANATION)
    interaction = activity.get("interaction",{})
    if ({p.get("itemId"):p.get("targetId") for p in interaction.get("placements",[])} != _PLACEMENTS
            or len(interaction.get("placements",[])) != 3):
        raise ValueError("BSA321_FROZEN_DIMENSION_PLACEMENTS_CHANGED")
    pages = extract_pages(source_pdf)
    if sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA:
        raise ValueError("BSA321_SOURCE_CHANGED_DURING_EXTRACTION")
    if sha256(candidate_path.read_bytes()).hexdigest() != _CANDIDATE_SHA:
        raise ValueError("BSA321_CANDIDATE_CHANGED_DURING_PROOF")
    anchor = _source_activity_anchors(pages=pages,activities=activities)[10]
    if anchor.get("activityId") != _ACTIVITY or anchor.get("uniquePagePassageLocated") is not True:
        raise ValueError("BSA321_ORIGINAL_SOURCE_ANCHOR_MISSING")
    queue = plan_full_semantic_proofs(package=package,source_sha256=_SOURCE_SHA)
    hits = [t for t in queue["tasks"] if t["activityId"] == _ACTIVITY
            and t["kind"] == "COMPLETE_SCIENTIFIC_MEANING" and t["surfacePath"] == "explanation"]
    if queue["taskCount"] != 429 or len(hits) != 1 or hits[0]["surfaceSha256"] != _digest(activity["explanation"]):
        raise ValueError("BSA321_CANONICAL_EXPLANATION_TASK_NOT_REDERIVED")
    body = {"taskId":hits[0]["taskId"],"sourceSha256":_SOURCE_SHA,"candidateSha256":_CANDIDATE_SHA,
            "surfaceSha256":hits[0]["surfaceSha256"],"sourcePageIndex":anchor["physicalPage"],
            "sourcePassageSha256":anchor["passageSha256"],"sourcePhysicsPremisesSha256":_digest(sorted(axioms.items())),
            "promptLocaleSha256":prompt,"explanationLocaleSha256":explanation,"placements":dict(_PLACEMENTS),
            "models":_models(),"academicTaskAccepted":False,"completeAcademicProofGatesStillOpen":90,
            "newProviderCalls":0,"publicationAuthorized":False}
    proof = {**body,"witnessSha256":_digest(body)}
    independently_check_dimension_explanation_witness(proof)
    return proof
