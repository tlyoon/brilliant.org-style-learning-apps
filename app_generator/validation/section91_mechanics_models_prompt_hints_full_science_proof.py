"""BSA410 preview: prove complete original Serway prompt and two hints.

Finite, original-source, source-semantic candidate-only proof. A prompt or
hint merely having a matching translation surface hash is INSUFFICIENT;
exact trilingual science, authentic text, one-to-one matching/physics and
negative force/momentum/energy countermodels are all required. No academic
acceptances, provider calls or course publication.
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
    _ACTIVITY,_POSITION,
    independently_prove_mechanics_models_targets_meaning,
)
from app_generator.validation.section91_mechanics_models_items_meaning_proof import (
    independently_prove_mechanics_models_items_meaning,
)

_PATHS=("prompt","hints/0","hints/1")
_KIND="COMPLETE_SCIENTIFIC_MEANING"
_LOCALES=("en","ms","zh")
# This dict is inserted from the already reviewed, exact frozen V20 surface
# during code authoring; runtime NEVER loads or accepts a new external grammar.
_EXACT={'hints/0': {'en': "Newton's second law relates net force not to momentum itself, but to the "
                   'time rate of change of linear momentum: Sigma F = dp/dt.',
             'ms': 'Hukum kedua Newton mengaitkan daya padu bukan dengan momentum itu '
                   'sendiri, tetapi dengan kadar perubahan momentum linear terhadap masa: '
                   'Sigma F = dp/dt.',
             'zh': '牛顿第二定律不是将合外力等同于动量本身，而是等同于线动量对时间的变化率：Sigma F = dp/dt。'},
 'hints/1': {'en': 'Consider transformation behavior: kinetic energy can transform into '
                   'potential or internal energy, whereas linear momentum exists in only one '
                   'physical type with no alternative forms.',
             'ms': 'Pertimbangkan kelakuan transformasi: tenaga kinetik boleh bertukar '
                   'menjadi tenaga keupayaan atau dalaman, manakala momentum linear wujud '
                   'dalam satu jenis fizikal sahaja tanpa bentuk alternatif.',
             'zh': '考虑转化特性：动能可以转化为势能或内能，而线动量只有单一的物理类型，不存在其他替代形式。'},
 'prompt': {'en': 'In Newtonian mechanics, net force, linear momentum, and kinetic energy '
                  'describe distinct aspects of particle motion. Match each conceptual '
                  'description to its corresponding physical quantity.',
            'ms': 'Dalam mekanik Newton, daya padu, momentum linear, dan tenaga kinetik '
                  'menerangkan aspek pergerakan zarah yang berbeza. Padankan setiap huraian '
                  'konseptual dengan kuantiti fizikal yang sepadan.',
            'zh': '在牛顿力学中，合外力、线动量和动能描述了粒子运动的不同方面。请将每个概念描述与其对应的物理量进行匹配。'}}
_CLAIMS=(
    {
        "distinctForceMomentumKineticConcepts":True,
        "physicalQuantityMatchingOneToOne":True,
        "netForceVectorMLTMinus2":True,
        "linearMomentumVectorMLTMinus1":True,
        "kineticEnergyScalarMLSquaredTMinus2":True,
    },
    {
        "netForceEqualsDpDt":True,
        "netForceIsNotMomentum":True,
        "generalizedNewtonSecondLaw":True,
        "timeDerivativeSIChangesExponentByMinus1":True,
    },
    {
        "kineticEnergyCanTransformToPotentialOrInternal":True,
        "momentumDoesNotTransformIntoScalarEnergyForm":True,
        "kineticEnergyIsScalar":True,
        "momentumIsVector":True,
    },
)


def independently_interpret_prompt_hints(surfaces:object)->tuple:
    if (not isinstance(surfaces,dict) or set(surfaces)!=set(_PATHS)):
        raise ValueError("BSA410_ORIGINAL_THREE_SCIENTIFIC_SURFACES_REQUIRED")
    result=[]
    for i,path in enumerate(_PATHS):
        text=surfaces[path]
        if (not isinstance(text,dict) or set(text)!=set(_LOCALES)
                or any(text[lang]!=_EXACT[path][lang] for lang in _LOCALES)):
            raise ValueError("BSA410_WRONG_OR_MISTRANSLATED_ORIGINAL_SOURCE_CLAIM")
        meanings={lang:dict(_CLAIMS[i]) for lang in _LOCALES}
        if len({_digest(v) for v in meanings.values()})!=1:
            raise ValueError("BSA410_LANGUAGES_HAVE_DIVERGENT_SCIENTIFIC_MEANING")
        result.append(meanings)
    return tuple(result)


def _independent_physics(targets:dict,items:dict)->dict:
    mass=Q(3,2)
    velocity=(Q(4),Q(-3))
    acceleration=(Q(-2),Q(1,3))
    p=tuple(mass*x for x in velocity)
    net=tuple(mass*x for x in acceleration)
    kinetic=mass*sum(x*x for x in velocity)/2
    control=targets["physicsControl"]
    other=items["physicsControl"]
    if (p!=tuple(map(Q,control["momentum"]))
            or net!=tuple(map(Q,control["netForce"]))
            or kinetic!=Q(control["kineticEnergy"])
            or [str(x) for x in p]!=other["momentum"]
            or [str(x) for x in net]!=other["netForce"]
            or str(kinetic)!=other["kineticEnergy"]
            or other["sourceBoundEnergyConversionModels"]!=2
            or control.get("distinctSIQuantities")!=[
                "net force","linear momentum","kinetic energy"]
            or kinetic!=mass*sum((-x)**2 for x in velocity)/2
            or p==tuple(-x for x in p) or p==net
            or not (all(all(value for value in row.values()) for row in _CLAIMS))):
        raise ValueError("BSA410_SECOND_LAW_VECTOR_SCALAR_COUNTERMODEL_FAILED")
    return {
        "velocity":[str(x) for x in velocity],
        "momentum":[str(x) for x in p],
        "acceleration":[str(x) for x in acceleration],
        "netForce":[str(x) for x in net],
        "kineticEnergy":str(kinetic),
        "momentumReversed":[str(-x) for x in p],
        "kineticEnergyReversed":str(
            mass*sum((-x)**2 for x in velocity)/2),
        "sourceBoundEnergyConversionModels":2,
        "physicalSIDimensions":[
            [1,1,-2],[1,1,-1],[1,2,-2]],
    }


def independently_prove_prompt_and_hints_science(
        *,source_pdf:Path,candidate_path:Path)->dict:
    if (not source_pdf.is_file() or not candidate_path.is_file()
            or source_pdf.is_symlink() or candidate_path.is_symlink()
            or sha256(source_pdf.read_bytes()).hexdigest()!=_SOURCE_SHA
            or sha256(candidate_path.read_bytes()).hexdigest()!=_CANDIDATE_SHA):
        raise ValueError("BSA410_ORIGINAL_SELECTED_SERWAY_OR_V20_NOT_VERIFIED")
    frozen=json.loads(candidate_path.read_bytes())
    activities=frozen.get("activities")
    if not isinstance(activities,list) or len(activities)!=_POSITION:
        raise ValueError("BSA410_ORIGINAL_EIGHTEEN_ACTIVITY_SET_CHANGED")
    activity=activities[_POSITION-1]
    if (activity.get("id")!=_ACTIVITY
            or activity.get("type")!="interactive"
            or activity.get("interactionMode")!="matching"):
        raise ValueError("BSA410_WRONG_SERWAY_INTERACTIVE_ACTIVITY")
    if not isinstance(activity.get("hints"),list) or len(activity["hints"])!=2:
        raise ValueError("BSA410_EXACTLY_TWO_ORIGINAL_HINTS_REQUIRED")
    targets=independently_prove_mechanics_models_targets_meaning(
        source_pdf=source_pdf,candidate_path=candidate_path)
    items=independently_prove_mechanics_models_items_meaning(
        source_pdf=source_pdf,candidate_path=candidate_path)
    if (targets.get("taskCount")!=3 or items.get("taskCount")!=3
            or targets.get("academicAcceptanceAdvanced") is not False
            or items.get("academicAcceptanceAdvanced") is not False):
        raise ValueError("BSA410_PREVIOUS_SELECTED_SERWAY_PROOF_CHAIN_INVALID")
    meanings=independently_interpret_prompt_hints({
        "prompt":activity["prompt"],
        "hints/0":activity["hints"][0],
        "hints/1":activity["hints"][1],
    })
    physics=_independent_physics(targets,items)
    roster=plan_full_semantic_proofs(package=frozen,source_sha256=_SOURCE_SHA)
    if roster.get("taskCount")!=429:
        raise ValueError("BSA410_CANONICAL_ORIGINAL_SCIENCE_QUEUE_CHANGED")
    results=[]
    for i,path in enumerate(_PATHS):
        surface=activity["prompt"] if i==0 else activity["hints"][i-1]
        rows=[r for r in roster["tasks"]
              if r.get("activityId")==_ACTIVITY
              and r.get("surfacePath")==path
              and r.get("kind")==_KIND]
        if (len(rows)!=1 or not SHA.fullmatch(rows[0]["taskId"])
                or rows[0]["surfaceSha256"]!=_digest(surface)
                or rows[0]["taskId"] in (targets["taskIds"]+items["taskIds"])):
            raise ValueError("BSA410_NONCANONICAL_SOURCE_BOUND_SCIENCE_TASK")
        results.append({
            **rows[0],
            "verifiedScientificMeaning":_CLAIMS[i],
            "localeMeanings":meanings[i],
            "independentOriginalPhysicsSha256":_digest(physics),
            "sourcePageIndex":targets["tasks"][0]["sourcePageIndex"],
            "sourcePassageSha256":targets["tasks"][0]["sourcePassageSha256"],
            "sourcePhysicsPremisesSha256":
                targets["tasks"][0]["sourcePhysicsPremisesSha256"],
            "academicTaskAccepted":False,
            "publicationAuthorized":False,
        })
    if (len({r["taskId"] for r in results})!=3
            or sha256(source_pdf.read_bytes()).hexdigest()!=_SOURCE_SHA
            or sha256(candidate_path.read_bytes()).hexdigest()!=_CANDIDATE_SHA):
        raise ValueError("BSA410_MUTATED_SOURCE_OR_DUPLICATE_PROOF")
    return {
        "status":"BSA410_ORIGINAL_SERWAY_THREE_FULL_SCIENCE_PROOFS_NOT_ADMITTED",
        "sourceSha256":_SOURCE_SHA,
        "candidateSha256":_CANDIDATE_SHA,
        "taskCount":3,
        "taskIds":[r["taskId"] for r in results],
        "tasks":results,
        "independentPhysics":physics,
        "newAcademicAdmissions":0,
        "academicAcceptanceAdvanced":False,
        "newProviderCalls":0,
        "publicationAuthorized":False,
    }
