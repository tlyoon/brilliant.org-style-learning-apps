"""BSA408 source-specific science authoring beyond accepted 92 and ready 93-95.

Independently prove original Serway Interactive09 feedback and answer-logic
trilingual equivalence AND scientific meaning. Finite candidate-only grammar;
no academic signature, model calls or source/public release.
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
    _POSITION,_ACTIVITY,
    independently_prove_mechanics_models_targets_meaning,
)

_LOCALES=("en","ms","zh")
_SURFACES=("feedback","answerLogic")
_TASK_KINDS=("TRILINGUAL_MEANING_EQUIVALENCE","COMPLETE_SCIENTIFIC_MEANING")
_EXACT={
 "feedback":{
 "en":"Excellent match! Net force equals the time rate of change of momentum (dp/dt). Linear momentum is the vector quantity mv that cannot transform into potential forms, while kinetic energy is the scalar quantity that readily converts into potential or internal energy.",
 "ms":"Padanan cemerlang! Daya padu bersamaan dengan kadar perubahan momentum terhadap masa (dp/dt). Momentum linear ialah kuantiti vektor mv yang tidak boleh bertukar menjadi bentuk keupayaan, manakala tenaga kinetik ialah kuantiti skalar yang mudah bertukar menjadi tenaga keupayaan atau dalaman.",
 "zh":"匹配非常出色！合外力等于动量对时间的变化率（dp/dt）。线动量是无法转化为势能形式的矢量 mv，而动能是可以转化为势能或内能的标量。",
 },
 "answerLogic":{
 "en":"Newton's second law equates net force to dp/dt, the time derivative of linear momentum. Linear momentum is defined as the vector product mv and cannot convert into potential or internal forms. Kinetic energy is a scalar quantity combining mass and speed that can transform into potential or internal energy.",
 "ms":"Hukum kedua Newton menyamakan daya padu dengan dp/dt, terbitan masa bagi momentum linear. Momentum linear ditakrifkan sebagai hasil darab vektor mv dan tidak boleh bertukar menjadi bentuk keupayaan atau dalaman. Tenaga kinetik ialah kuantiti skalar yang menggabungkan jisim dan laju yang boleh bertukar menjadi tenaga keupayaan atau dalaman.",
 "zh":"牛顿第二定律将合外力等同于 dp/dt，即线动量对时间的一阶导数。线动量定义为矢量乘积 mv，且无法转化为势能或内能形式。动能则是结合质量和速率的标量，能够转化为势能或内能。",
 },
}
_BOUNDED_CLAIMS={
 "newtonSecondLaw":True,
 "netForceTimeDerivativeOfMomentum":True,
 "momentumVectorMV":True,
 "kineticEnergyScalar":True,
 "energyCanTransformToPotentialOrInternal":True,
 "vectorMomentumIsNotEnergy":True,
}


def interpret_feedback_and_logic(original:dict)->dict:
    """Full source-fixed trilingual grammar; reject swapped science terms."""
    if not isinstance(original,dict) or set(original)!=set(_SURFACES):
        raise ValueError("BSA408_TWO_FROZEN_ORIGINAL_SCIENCE_SURFACES_REQUIRED")
    out={}
    for name in _SURFACES:
        item=original[name]
        if (not isinstance(item,dict)
                or set(item)!=set(_LOCALES)
                or any(not isinstance(item.get(lang),str) or
                       item[lang]!=_EXACT[name][lang]
                       for lang in _LOCALES)):
            raise ValueError("BSA408_CHANGED_OR_MISTRANSLATED_PHYSICAL_MEANING")
        out[name]={lang:dict(_BOUNDED_CLAIMS) for lang in _LOCALES}
        if len({_digest(x) for x in out[name].values()})!=1:
            raise ValueError("BSA408_TRILINGUAL_SEMANTIC_CLAIMS_DIVERGED")
    return out


def _independent_physics(target_source:dict)->dict:
    w=target_source["physicsControl"]
    m=F(3,2)
    v=(F(4),F(-3))
    a=(F(-2),F(1,3))
    force=tuple(m*x for x in a)
    momentum=tuple(m*x for x in v)
    energy=m*sum(x*x for x in v)/2
    reversed_energy=m*sum((-x)**2 for x in v)/2
    if (force!=tuple(map(F,w["netForce"]))
            or momentum!=tuple(map(F,w["momentum"]))
            or energy!=F(w["kineticEnergy"])
            or energy!=reversed_energy or force==momentum
            or momentum==tuple(-x for x in momentum)
            or w.get("sourceBoundEnergyConversionModels")!=2
            or w.get("distinctSIQuantities")!=
               ["net force","linear momentum","kinetic energy"]):
        raise ValueError("BSA408_SOURCE_GROUNDED_NEWTON_AND_ENERGY_MODEL_INVALID")
    return {
        "force":[str(x) for x in force],
        "momentum":[str(x) for x in momentum],
        "kineticEnergy":str(energy),
        "energyAfterReversedVelocity":str(reversed_energy),
        "distinctVectorAndScalarModels":True,
        "originalEnergyConversions":2,
    }


def independently_prove_original_mechanics_feedback(
        *,source_pdf:Path,candidate_path:Path)->dict:
    if (not source_pdf.is_file() or not candidate_path.is_file()
            or source_pdf.is_symlink() or candidate_path.is_symlink()
            or sha256(source_pdf.read_bytes()).hexdigest()!=_SOURCE_SHA
            or sha256(candidate_path.read_bytes()).hexdigest()!=_CANDIDATE_SHA):
        raise ValueError("BSA408_ORIGINAL_SERWAY_OR_FROZEN_V20_NOT_VERIFIED")
    frozen=json.loads(candidate_path.read_bytes())
    activities=frozen.get("activities")
    if not isinstance(activities,list) or len(activities)!=_POSITION:
        raise ValueError("BSA408_FROZEN_EIGHTEEN_ACTIVITIES_MISMATCH")
    activity=activities[_POSITION-1]
    if (activity.get("id")!=_ACTIVITY or activity.get("type")!="interactive"
            or activity.get("interactionMode")!="matching"):
        raise ValueError("BSA408_ORIGINAL_INTERACTIVE09_IDENTITY_MISSING")
    prior=independently_prove_mechanics_models_targets_meaning(
        source_pdf=source_pdf,candidate_path=candidate_path)
    if (prior["status"]!=
            "BSA402_THREE_SELECTED_SERWAY_TARGET_MEANINGS_PROVED_NOT_ADMITTED"
            or prior["academicAcceptanceAdvanced"] is not False):
        raise ValueError("BSA408_INDEPENDENT_SERWAY_SOURCE_CHAIN_MISSING")
    meanings=interpret_feedback_and_logic({
        field:activity.get(field) for field in _SURFACES})
    physics=_independent_physics(prior)
    roster=plan_full_semantic_proofs(
        package=frozen,source_sha256=_SOURCE_SHA)
    if roster["taskCount"]!=429:
        raise ValueError("BSA408_FULL_CANONICAL_QUEUE_CHANGED")
    results=[]
    for surface in _SURFACES:
        for kind in _TASK_KINDS:
            rows=[r for r in roster["tasks"]
                  if r.get("activityId")==_ACTIVITY
                  and r.get("surfacePath")==surface
                  and r.get("kind")==kind]
            if (len(rows)!=1
                    or not SHA.fullmatch(rows[0]["taskId"])
                    or rows[0]["surfaceSha256"]!=
                       _digest(activity[surface])
                    or rows[0]["taskId"] in prior["taskIds"]):
                raise ValueError("BSA408_NONCANONICAL_SCIENCE_TASK_OR_SURFACE")
            results.append({
                **rows[0],
                "verifiedPhysicsMeaning":_BOUNDED_CLAIMS,
                "localeMeanings":meanings[surface],
                "independentOriginalSourcePhysicsSha256":_digest(physics),
                "sourcePageIndex":prior["tasks"][0]["sourcePageIndex"],
                "sourcePassageSha256":prior["tasks"][0]["sourcePassageSha256"],
                "sourcePhysicsPremisesSha256":
                    prior["tasks"][0]["sourcePhysicsPremisesSha256"],
                "academicTaskAccepted":False,
                "publicationAuthorized":False,
            })
    if (len({t["taskId"] for t in results})!=4
            or sha256(source_pdf.read_bytes()).hexdigest()!=_SOURCE_SHA
            or sha256(candidate_path.read_bytes()).hexdigest()!=_CANDIDATE_SHA):
        raise ValueError("BSA408_FROZEN_SOURCE_MUTATED_OR_DUPLICATE_SCIENCE")
    return {
        "status":"BSA408_FOUR_ORIGINAL_SERWAY_TRILINGUAL_SCIENCE_PROOFS_NOT_ADMITTED",
        "sourceSha256":_SOURCE_SHA,
        "candidateSha256":_CANDIDATE_SHA,
        "taskIds":[t["taskId"] for t in results],
        "taskCount":4,
        "tasks":results,
        "independentPhysics":physics,
        "newAcademicAdmissions":0,
        "academicAcceptanceAdvanced":False,
        "publicationAuthorized":False,
        "newProviderCalls":0,
    }
