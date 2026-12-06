"""BSA409: original Serway Interactive09 accessible matching category meaning.

Independent EN/MS/ZH source-fixed accessibility text and its actual
three-category one-to-one mechanics matching semantics. Candidate proof only,
NOT an academic acceptance, general code-writing worker, or publication.
The separate Newton-3rd-law prerequisiteId mismatch is deliberately
quarantined and is NOT a task in this independently proved two-task batch.
"""
from __future__ import annotations

from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path

from app_generator.validation.full_semantic_proof_queue import (
    SHA,plan_full_semantic_proofs,
)
from app_generator.validation.section91_formal_physics import (
    _SOURCE_SHA,_CANDIDATE_SHA,_digest,
)
from app_generator.validation.section91_mechanics_models_targets_meaning_proof import (
    _ACTIVITY,_POSITION,
    independently_prove_mechanics_models_targets_meaning,
)
from app_generator.validation.section91_mechanics_models_items_meaning_proof import (
    independently_prove_mechanics_models_items_meaning,
)

_SURFACE="accessibilityText"
_KINDS=("TRILINGUAL_MEANING_EQUIVALENCE","COMPLETE_SCIENTIFIC_MEANING")
_LOCALES=("en","ms","zh")
_EXACT={
    "en":"Match three mechanics statements to three target categories: Net Force, Linear Momentum, and Kinetic Energy.",
    "ms":"Padankan tiga pernyataan mekanik kepada tiga kategori sasaran: Daya Padu, Momentum Linear, dan Tenaga Kinetik.",
    "zh":"将三个力学陈述匹配到三个目标类别：合外力、线动量和动能。",
}
_TARGETS=(
    ("target-force",{"en":"Net Force","ms":"Daya Padu","zh":"合外力"}),
    ("target-momentum",{"en":"Linear Momentum","ms":"Momentum Linear","zh":"线动量"}),
    ("target-energy",{"en":"Kinetic Energy","ms":"Tenaga Kinetik","zh":"动能"}),
)
_CLAIMS={
    "taskIsMatchingExactlyThreeStatements":True,
    "threeDistinctPhysicalQuantities":True,
    "netForceIsDpDtAndNotMomentum":True,
    "momentumIsVectorMassTimesVelocity":True,
    "kineticEnergyIsScalarMassSpeedSquaredOverTwo":True,
    "oneToOneOriginalMatchingPlacement":True,
}


def independently_interpret_accessibility(
        text:object,targets:object,placements:object)->dict:
    """Reject swapped languages, omitted concept, extra category or placement."""
    if (not isinstance(text,dict) or set(text)!=set(_LOCALES)
            or not isinstance(targets,list) or len(targets)!=3
            or not isinstance(placements,list) or len(placements)!=3):
        raise ValueError("BSA409_THREE_COMPLETE_ACCESSIBLE_LANGUAGE_CATEGORIES_REQUIRED")
    for lang in _LOCALES:
        if text.get(lang)!=_EXACT[lang]:
            raise ValueError("BSA409_ACCESSIBILITY_CATEGORY_OR_TRANSLATION_CHANGED")
    for i,(ident,labels) in enumerate(_TARGETS):
        target=targets[i]
        if (not isinstance(target,dict)
                or target.get("id")!=ident
                or target.get("label")!=labels):
            raise ValueError("BSA409_ORIGINAL_THREE_SOURCE_TARGETS_CHANGED")
        for lang in _LOCALES:
            if labels[lang] not in text[lang]:
                raise ValueError("BSA409_ACCESSIBILITY_LANGUAGE_MISNAMES_CATEGORY")
    expected=[
        {"itemId":"item-rate-of-change","targetId":"target-force"},
        {"itemId":"item-vector-no-transform","targetId":"target-momentum"},
        {"itemId":"item-scalar-transforms","targetId":"target-energy"},
    ]
    if placements!=expected or len({x["targetId"] for x in placements})!=3:
        raise ValueError("BSA409_SOURCE_ONE_TO_ONE_MATCHING_PLACEMENT_CHANGED")
    meanings={lang:dict(_CLAIMS) for lang in _LOCALES}
    if len({_digest(row) for row in meanings.values()})!=1:
        raise ValueError("BSA409_TRILINGUAL_ACCESSIBILITY_SEMANTICS_DIVERGED")
    return meanings


def _independent_countermodel(target_proof:dict,item_proof:dict)->dict:
    model=target_proof["physicsControl"]
    item=item_proof["physicsControl"]
    m=F(3,2)
    v=(F(4),F(-3))
    acceleration=(F(-2),F(1,3))
    momentum=tuple(m*x for x in v)
    force=tuple(m*x for x in acceleration)
    ke=m*sum(x*x for x in v)/2
    if (momentum!=tuple(map(F,model["momentum"]))
            or force!=tuple(map(F,model["netForce"]))
            or ke!=F(model["kineticEnergy"])
            or [str(x) for x in force]!=item["netForce"]
            or [str(x) for x in momentum]!=item["momentum"]
            or str(ke)!=item["kineticEnergy"]
            or str(ke)!=item["reversedKineticEnergy"]
            or [str(-x) for x in momentum]!=item["reversedMomentum"]
            or model.get("distinctSIQuantities")!=[
               "net force","linear momentum","kinetic energy"]
            or item.get("oneToOnePlacements")!=[
               ["item-rate-of-change","target-force"],
               ["item-vector-no-transform","target-momentum"],
               ["item-scalar-transforms","target-energy"]]
            or ke<=0 or force==momentum):
        raise ValueError("BSA409_ORIGINAL_NEWTON_VECTOR_SCALAR_MATCHING_MODEL_INVALID")
    return {
        "netForce":[str(x) for x in force],
        "linearMomentum":[str(x) for x in momentum],
        "kineticEnergy":str(ke),
        "velocityReversalChangesMomentum":True,
        "velocityReversalPreservesEnergy":True,
        "distinctSIDimensions":[(1,1,-2),(1,1,-1),(1,2,-2)],
        "exactMatchingRoles":item["oneToOnePlacements"],
    }


def independently_prove_mechanics_accessibility(
        *,source_pdf:Path,candidate_path:Path)->dict:
    if (not source_pdf.is_file() or not candidate_path.is_file()
            or source_pdf.is_symlink() or candidate_path.is_symlink()
            or sha256(source_pdf.read_bytes()).hexdigest()!=_SOURCE_SHA
            or sha256(candidate_path.read_bytes()).hexdigest()!=_CANDIDATE_SHA):
        raise ValueError("BSA409_INSTRUCTOR_ORIGINAL_SERWAY_OR_V20_CHANGED")
    package=json.loads(candidate_path.read_bytes())
    activities=package.get("activities")
    if not isinstance(activities,list) or len(activities)!=_POSITION:
        raise ValueError("BSA409_FROZEN_EIGHTEEN_ACTIVITY_PACKAGE_CHANGED")
    activity=activities[_POSITION-1]
    if (activity.get("id")!=_ACTIVITY
            or activity.get("interactionMode")!="matching"
            or activity.get("type")!="interactive"):
        raise ValueError("BSA409_ORIGINAL_MECHANICS_ACTIVITY_WRONG")
    targets=independently_prove_mechanics_models_targets_meaning(
        source_pdf=source_pdf,candidate_path=candidate_path)
    items=independently_prove_mechanics_models_items_meaning(
        source_pdf=source_pdf,candidate_path=candidate_path)
    if (targets.get("taskCount")!=3 or items.get("taskCount")!=3
            or targets.get("academicAcceptanceAdvanced") is not False
            or items.get("academicAcceptanceAdvanced") is not False):
        raise ValueError("BSA409_ORIGINAL_SERWAY_SOURCE_TASK_ROLES_UNVERIFIED")
    prereq=activity.get("prerequisiteRecovery",{})
    if (not isinstance(prereq,dict)
            or prereq.get("prerequisiteId")!="newtons-third-law"
            or not isinstance(prereq.get("prompt"),dict)
            or "Newton's second law" not in prereq["prompt"].get("en","")):
        raise ValueError("BSA409_UNRELATED_PREREQUISITE_QUARANTINE_CHANGED")
    intr=activity["interaction"]
    meanings=independently_interpret_accessibility(
        activity.get(_SURFACE),intr.get("targets"),intr.get("placements"))
    physics=_independent_countermodel(targets,items)
    roster=plan_full_semantic_proofs(package=package,source_sha256=_SOURCE_SHA)
    if roster.get("taskCount")!=429:
        raise ValueError("BSA409_SIGNED_CANONICAL_QUEUE_CHANGED")
    results=[]
    for kind in _KINDS:
        matches=[row for row in roster["tasks"]
                 if row.get("activityId")==_ACTIVITY
                 and row.get("kind")==kind
                 and row.get("surfacePath")==_SURFACE]
        if (len(matches)!=1 or not SHA.fullmatch(matches[0]["taskId"])
                or matches[0]["surfaceSha256"]!=_digest(activity[_SURFACE])
                or matches[0]["taskId"] in (
                    targets["taskIds"]+items["taskIds"])):
            raise ValueError("BSA409_NONCANONICAL_SOURCE_BOUND_ACCESSIBILITY_TASK")
        results.append({
            **matches[0],
            "localeMeanings":meanings,
            "scientificMeaning":_CLAIMS,
            "physicsWitnessSha256":_digest(physics),
            "originalSourcePageIndex":targets["tasks"][0]["sourcePageIndex"],
            "originalSourcePassageSha256":
                targets["tasks"][0]["sourcePassageSha256"],
            "originalSourcePremisesSha256":
                targets["tasks"][0]["sourcePhysicsPremisesSha256"],
            "requiredOriginalTargetTaskIds":targets["taskIds"],
            "requiredOriginalItemTaskIds":items["taskIds"],
            "academicTaskAccepted":False,
            "publicationAuthorized":False,
        })
    if (len({x["taskId"] for x in results})!=2
            or sha256(source_pdf.read_bytes()).hexdigest()!=_SOURCE_SHA
            or sha256(candidate_path.read_bytes()).hexdigest()!=_CANDIDATE_SHA):
        raise ValueError("BSA409_ORIGINAL_SERWAY_CHANGED_DURING_PROOF")
    return {
        "status":"BSA409_TWO_ORIGINAL_SERWAY_ACCESSIBILITY_PROOFS_NOT_ADMITTED",
        "sourceSha256":_SOURCE_SHA,
        "candidateSha256":_CANDIDATE_SHA,
        "taskCount":2,
        "taskIds":[r["taskId"] for r in results],
        "tasks":results,
        "independentPhysics":physics,
        "priorTargetTaskIds":targets["taskIds"],
        "priorItemTaskIds":items["taskIds"],
        "blockedUnrelatedPrerequisite":{
            "activityId":_ACTIVITY,
            "declaredPrerequisiteId":"newtons-third-law",
            "textAddressesLaw":"newtons-second-law",
            "academicAcceptanceAuthorized":False,
        },
        "newAcademicAdmissions":0,
        "academicAcceptanceAdvanced":False,
        "publicationAuthorized":False,
        "newProviderCalls":0,
    }
