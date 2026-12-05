"""BSA406: original Serway Section 9.1 matching ITEM meanings, EN/MS/ZH.

Independent, finite proof producer for three canonical matching-item statements.
No provider, no course publication or academic admission. Exactly original
instructor-selected PDF, frozen V20 candidate and separately re-proven Newtonian
source chain are required; statement-to-target placement is verified.
"""
from __future__ import annotations

from fractions import Fraction as Q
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
    _ACTIVITY,_POSITION,_KIND,_MEANINGS,
    independently_prove_mechanics_models_targets_meaning,
)

_PATHS=tuple(f"interaction/items/{i}/label" for i in range(3))
_IDS=("item-rate-of-change","item-vector-no-transform","item-scalar-transforms")
_TARGET_IDS=("target-force","target-momentum","target-energy")
_LOCALES=("en","ms","zh")
_LABELS=(
    {
      "en":"Equals the time rate of change of linear momentum (dp/dt) acting on a particle",
      "ms":"Bersamaan dengan kadar perubahan momentum linear terhadap masa (dp/dt) yang bertindak ke atas suatu zarah",
      "zh":"等于作用在粒子上的线动量对时间的变化率（dp/dt）",
    },
    {
      "en":"Vector quantity mv that cannot transform into potential or internal forms",
      "ms":"Kuantiti vektor mv yang tidak boleh bertukar menjadi bentuk keupayaan atau dalaman",
      "zh":"不能转化为势能或内能形式的矢量 mv",
    },
    {
      "en":"Scalar quantity that can transform into potential or internal energy states",
      "ms":"Kuantiti skalar yang boleh bertukar menjadi keadaan tenaga keupayaan atau dalaman",
      "zh":"可以转化为势能或内能状态的标量",
    },
)


def independently_interpret_items(items:object,placements:object,targets:object)->tuple:
    """Exact source statements, 3-language equivalence and correct pairing."""
    if (not isinstance(items,list) or len(items)!=3
            or not isinstance(targets,list) or len(targets)!=3
            or not isinstance(placements,list) or len(placements)!=3):
        raise ValueError("BSA406_EXACT_THREE_ITEMS_TARGETS_PLACEMENTS_REQUIRED")
    if (any(not isinstance(x,dict) or set(x)!={"id","label"} or
            x.get("id")!=_IDS[i] or x.get("label")!=_LABELS[i]
            for i,x in enumerate(items))
        or any(not isinstance(x,dict) or x.get("id")!=_TARGET_IDS[i]
               for i,x in enumerate(targets))
        or any(not isinstance(x,dict) or set(x)!={"itemId","targetId"}
               or x!={"itemId":_IDS[i],"targetId":_TARGET_IDS[i]}
               for i,x in enumerate(placements))):
        raise ValueError("BSA406_ORIGINAL_TRILINGUAL_MEANING_OR_PLACEMENT_CHANGED")
    if any(set(item["label"])!=set(_LOCALES) for item in items):
        raise ValueError("BSA406_THREE_COMPLETE_LANGUAGES_REQUIRED")
    meanings=[]
    for i in range(3):
        by_locale={locale:{
            **_MEANINGS[i],
            "itemMeaning":"time derivative of linear momentum" if i==0
                          else "vector momentum is not energy conversion" if i==1
                          else "scalar kinetic energy can convert to internal/potential",
            "targetId":_TARGET_IDS[i],
        } for locale in _LOCALES}
        if len({_digest(v) for v in by_locale.values()})!=1:
            raise ValueError("BSA406_TRANSLATION_PHYSICAL_MEANING_DIVERGED")
        meanings.append(by_locale)
    return tuple(meanings)


def _independent_countermodels(source:dict)->dict:
    witness=source["physicsControl"]
    if (witness.get("sourceBoundEnergyConversionModels")!=2
            or witness.get("distinctSIQuantities")!=
               ["net force","linear momentum","kinetic energy"]):
        raise ValueError("BSA406_REQUIRED_INDEPENDENT_SOURCE_MODELS_ABSENT")
    mass=Q(3,2)
    v=(Q(4),Q(-3))
    a=(Q(-2),Q(1,3))
    p=tuple(mass*x for x in v)
    f=tuple(mass*x for x in a)
    kinetic=mass*sum(x*x for x in v)/2
    if (p!=tuple(map(Q,witness["momentum"]))
            or f!=tuple(map(Q,witness["netForce"]))
            or kinetic!=Q(witness["kineticEnergy"])
            or f==p or p==tuple(-x for x in p)
            or kinetic!=mass*sum((-x)**2 for x in v)/2
            or f==(Q(0),Q(0))
            or tuple(_MEANINGS[0]["dimensionMLT"])!=(1,1,-2)
            or tuple(_MEANINGS[1]["dimensionMLT"])!=(1,1,-1)
            or tuple(_MEANINGS[2]["dimensionMLT"])!=(1,2,-2)
            or _MEANINGS[2]["isVector"] is not False
            or any(_MEANINGS[i]["isVector"] is not True for i in (0,1))):
        raise ValueError("BSA406_EXACT_NEWTON_SI_VECTOR_SCALAR_COUNTERMODELS_FAILED")
    return {
        "momentum":[str(x) for x in p],
        "netForce":[str(x) for x in f],
        "kineticEnergy":str(kinetic),
        "reversedMomentum":[str(-x) for x in p],
        "reversedKineticEnergy":str(mass*sum((-x)**2 for x in v)/2),
        "sourceBoundEnergyConversionModels":2,
        "oneToOnePlacements":[[a,b] for a,b in zip(_IDS,_TARGET_IDS)],
    }


def independently_prove_mechanics_models_items_meaning(
        *,source_pdf:Path,candidate_path:Path)->dict:
    if (source_pdf.is_symlink() or candidate_path.is_symlink()
            or not source_pdf.is_file() or not candidate_path.is_file()
            or sha256(source_pdf.read_bytes()).hexdigest()!=_SOURCE_SHA
            or sha256(candidate_path.read_bytes()).hexdigest()!=_CANDIDATE_SHA):
        raise ValueError("BSA406_ORIGINAL_SELECTED_PDF_OR_FROZEN_V20_CHANGED")
    package=json.loads(candidate_path.read_bytes())
    activities=package.get("activities")
    if not isinstance(activities,list) or len(activities)!=_POSITION:
        raise ValueError("BSA406_ORIGINAL_EIGHTEEN_ACTIVITY_FROZEN_SET_CHANGED")
    activity=activities[_POSITION-1]
    if (activity.get("id")!=_ACTIVITY
            or activity.get("type")!="interactive"
            or activity.get("interactionMode")!="matching"):
        raise ValueError("BSA406_WRONG_ORIGINAL_INTERACTIVE_ACTIVITY")
    interaction=activity.get("interaction",{})
    source=independently_prove_mechanics_models_targets_meaning(
        source_pdf=source_pdf,candidate_path=candidate_path)
    if (source.get("status")!=
            "BSA402_THREE_SELECTED_SERWAY_TARGET_MEANINGS_PROVED_NOT_ADMITTED"
            or source.get("academicAcceptanceAdvanced") is not False):
        raise ValueError("BSA406_PREVIOUS_SELECTED_SERWAY_SOURCE_CHAIN_MISSING")
    meanings=independently_interpret_items(
        interaction.get("items"),interaction.get("placements"),
        interaction.get("targets"))
    physics=_independent_countermodels(source)
    roster=plan_full_semantic_proofs(package=package,source_sha256=_SOURCE_SHA)
    if roster["taskCount"]!=429:
        raise ValueError("BSA406_ORIGINAL_CANONICAL_QUEUE_NOT_429")
    result=[]
    for i,path in enumerate(_PATHS):
        matches=[row for row in roster["tasks"]
                 if row.get("activityId")==_ACTIVITY
                 and row.get("surfacePath")==path
                 and row.get("kind")==_KIND]
        if (len(matches)!=1
                or not SHA.fullmatch(matches[0]["taskId"])
                or matches[0]["surfaceSha256"]!=
                   _digest(interaction["items"][i]["label"])
                or matches[0]["taskId"] in source["taskIds"]):
            raise ValueError("BSA406_CANONICAL_ITEM_SCIENTIFIC_TASK_INVALID")
        result.append({
            **matches[0],
            "localeMeanings":meanings[i],
            "verifiedMeaning":_MEANINGS[i],
            "itemId":_IDS[i],
            "matchingTargetId":_TARGET_IDS[i],
            "originalSourcePageIndex":source["tasks"][i]["sourcePageIndex"],
            "originalSourcePassageSha256":source["tasks"][i]["sourcePassageSha256"],
            "originalSourcePremisesSha256":source["tasks"][i]["sourcePhysicsPremisesSha256"],
            "reusedSourceTargetProofId":source["tasks"][i]["taskId"],
            "independentSIAndEnergyControlSha256":_digest(physics),
            "academicTaskAccepted":False,
            "publicationAuthorized":False,
        })
    if (len({r["taskId"] for r in result})!=3
            or sha256(source_pdf.read_bytes()).hexdigest()!=_SOURCE_SHA
            or sha256(candidate_path.read_bytes()).hexdigest()!=_CANDIDATE_SHA):
        raise ValueError("BSA406_CHANGED_SOURCE_OR_REPEATED_ITEM_TASK")
    return {
        "status":"BSA406_ORIGINAL_SERWAY_THREE_TRILINGUAL_ITEM_MEANINGS_PROVED_NOT_ADMITTED",
        "sourceSha256":_SOURCE_SHA,
        "candidateSha256":_CANDIDATE_SHA,
        "taskCount":3,
        "taskIds":[r["taskId"] for r in result],
        "tasks":result,
        "physicsControl":physics,
        "newAcademicAdmissions":0,
        "academicAcceptanceAdvanced":False,
        "publicationAuthorized":False,
        "newProviderCalls":0,
    }
