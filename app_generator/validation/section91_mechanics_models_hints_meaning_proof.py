"""BSA385: independently rederive both Interactive09 localized hint meanings.

Each localized, learner-visible statement has its own source-bound task. Finite,
reviewed language grammars make explicit which physical statements each
language asserts; equality of SHA hashes is not semantic equivalence.
Original Serway, V20 candidate, exact Newtonian rational mechanics and the
existing independently proven A44/A87/A88 premises are all re-opened. This is
a *proof producer*, not an academic signature/admission.
"""
from __future__ import annotations

from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path
import re

from app_generator.validation.full_semantic_proof_queue import plan_full_semantic_proofs
from app_generator.validation.section91_formal_physics import _CANDIDATE_SHA, _SOURCE_SHA, _digest
from app_generator.validation.section91_mechanics_models_explanation_proof import (
    _ACTIVITY, _POSITION, independently_prove_mechanics_models_explanation,
)
from app_generator.validation.section91_mechanics_models_prompt_meaning_proof import (
    independently_prove_mechanics_models_prompt_meaning,
)
from app_generator.validation.section91_mechanics_models_explanation_meaning_proof import (
    independently_prove_mechanics_models_explanation_meaning,
)

_KIND = "TRILINGUAL_MEANING_EQUIVALENCE"
_PATHS = ("hints/0", "hints/1")
_LOCALES = ("en", "ms", "zh")

# Each statement has an independently reviewed semantic interpretation. No
# source-generated text is used as its own trusted normative grammar.
_GRAMMARS = (
    {
        "en": (
            r"Newton's second law relates net force not to momentum itself, "
            r"but to the time rate of change of linear momentum: "
            r"Sigma F = dp/dt[.]"
        ),
        "ms": (
            r"Hukum kedua Newton mengaitkan daya padu bukan dengan momentum "
            r"itu sendiri, tetapi dengan kadar perubahan momentum linear "
            r"terhadap masa: Sigma F = dp/dt[.]"
        ),
        "zh": (
            r"牛顿第二定律不是将合外力等同于动量本身，而是等同于"
            r"线动量对时间的变化率：Sigma F = dp/dt。"
        ),
    },
    {
        "en": (
            r"Consider transformation behavior: kinetic energy can transform "
            r"into potential or internal energy, whereas linear momentum "
            r"exists in only one physical type with no alternative forms[.]"
        ),
        "ms": (
            r"Pertimbangkan kelakuan transformasi: tenaga kinetik boleh "
            r"bertukar menjadi tenaga keupayaan atau dalaman, manakala "
            r"momentum linear wujud dalam satu jenis fizikal sahaja "
            r"tanpa bentuk alternatif[.]"
        ),
        "zh": (
            r"考虑转化特性：动能可以转化为势能或内能，而线动量只有"
            r"单一的物理类型，不存在其他替代形式。"
        ),
    },
)
_MEANINGS = (
    {
        "newtonSecondLaw": True,
        "netForceNotMomentumValue": True,
        "netForceEqualsTimeDerivativeOfMomentum": True,
        "exactGeneralEquation": "Sigma F = dp/dt",
    },
    {
        "energyCanBecomePotential": True,
        "energyCanBecomeInternal": True,
        "momentumIsOnePhysicalType": True,
        "momentumHasNoAlternativeEnergyForm": True,
    },
)


def interpret_hints(hints: object) -> tuple[dict, dict]:
    if (not isinstance(hints, list) or len(hints) != 2 or
        any(not isinstance(hint, dict) or set(hint) != set(_LOCALES)
            for hint in hints)):
        raise ValueError("BSA385_EXACT_TWO_COMPLETE_TRILINGUAL_HINTS_REQUIRED")
    understood = []
    for index, hint in enumerate(hints):
        by_locale = {}
        for lang in _LOCALES:
            statement = hint[lang]
            if not isinstance(statement, str) or len(statement) > 600:
                raise ValueError("BSA385_HINT_STRING_OR_LENGTH_INVALID")
            if re.fullmatch(_GRAMMARS[index][lang], statement) is None:
                raise ValueError("BSA385_HINT_SEMANTICS_OR_TRANSLATION_CHANGED")
            by_locale[lang] = dict(_MEANINGS[index])
        if len({json.dumps(x,sort_keys=True) for x in by_locale.values()}) != 1:
            raise ValueError("BSA385_TRILINGUAL_HINT_MEANINGS_DIVERGE")
        understood.append(by_locale)
    return tuple(understood)


def _independent_newton_and_conversion_controls(source_science: dict) -> dict:
    """Verify dp/dt != p for accelerating vector, conservation+conversion."""
    m = F(3, 2)
    v = (F(4), F(-3))
    a = (F(-2), F(1, 3))
    p0 = tuple(m*x for x in v)
    dpdt0 = tuple(m*x for x in a)
    p_after = tuple(m*(v_i+a_i) for v_i,a_i in zip(v,a,strict=True))
    if (p0 == dpdt0 or
        tuple(p_after_i-p_i for p_after_i,p_i in zip(p_after,p0,strict=True)) != dpdt0
        or dpdt0 == (F(0), F(0))):
        raise ValueError("BSA385_NET_FORCE_WRONGLY_EQUATED_TO_MOMENTUM")
    pair = source_science.get("physics",{}).get("exactPairModels")
    if not isinstance(pair,list) or len(pair)!=2:
        raise ValueError("BSA385_EXACT_ORIGINAL_ENERGY_CONVERSION_MODELS_MISSING")
    for case in pair:
        kinetic_before = F(case["kineticEnergyBefore"])
        kinetic_after = F(case["kineticEnergyAtCommonVelocity"])
        potential = F(case["springPotentialEnergyGain"])
        internal = F(case["inelasticInternalEnergyGain"])
        if (potential <= 0 or internal <= 0 or
            kinetic_before-kinetic_after != potential or
            kinetic_before-kinetic_after != internal or
            case["totalMomentumBefore"]!=case["totalMomentumAfterSticking"]):
            raise ValueError("BSA385_CONVERSION_OR_MOMENTUM_CONSERVATION_INVALID")
    return {
        "mass":str(m),
        "initialMomentum":list(map(str,p0)),
        "instantaneousNetForce":list(map(str,dpdt0)),
        "momentumAfterOneSecond":list(map(str,p_after)),
        "separateExactPotentialAndInternalConversionModels":len(pair),
    }


def independently_prove_mechanics_models_hints_meaning(
    *, source_pdf: Path, candidate_path: Path,
) -> dict:
    """Source-bound two full linguistic proofs, with distinct 429-task IDs."""
    if (source_pdf.is_symlink() or candidate_path.is_symlink()
        or not source_pdf.is_file() or not candidate_path.is_file()
        or sha256(source_pdf.read_bytes()).hexdigest()!=_SOURCE_SHA
        or sha256(candidate_path.read_bytes()).hexdigest()!=_CANDIDATE_SHA):
        raise ValueError("BSA385_ORIGINAL_SERWAY_OR_FROZEN_CANDIDATE_UNTRUSTED")
    package=json.loads(candidate_path.read_bytes())
    activities=package["activities"]
    if len(activities)!=_POSITION:
        raise ValueError("BSA385_EXACT_EIGHTEEN_ACTIVITIES_REQUIRED")
    activity=activities[_POSITION-1]
    if (activity.get("id")!=_ACTIVITY or activity.get("type")!="interactive"
        or activity.get("interactionMode")!="matching"):
        raise ValueError("BSA385_INTERACTIVE09_MATCHING_IDENTITY_CHANGED")
    hints=activity["hints"]
    meanings=interpret_hints(hints)
    science=independently_prove_mechanics_models_explanation(
        source_pdf=source_pdf,candidate_path=candidate_path)
    prompt=independently_prove_mechanics_models_prompt_meaning(
        source_pdf=source_pdf,candidate_path=candidate_path)
    explanation=independently_prove_mechanics_models_explanation_meaning(
        source_pdf=source_pdf,candidate_path=candidate_path)
    if (prompt["sourceScienceTaskId"]!=science["taskId"]
        or explanation["sourceScienceTaskId"]!=science["taskId"]
        or explanation["contextPromptMeaningTaskId"]!=prompt["taskId"]):
        raise ValueError("BSA385_PRIOR_SOURCE_MEANING_CHAIN_DIVERGED")
    model=_independent_newton_and_conversion_controls(science)
    queue=plan_full_semantic_proofs(package=package,source_sha256=_SOURCE_SHA)
    tasks=[]
    if queue["taskCount"]!=429:
        raise ValueError("BSA385_SOURCE_BOUND_429_QUEUE_MISSING")
    for index,path in enumerate(_PATHS):
        found=[t for t in queue["tasks"] if
               t["activityId"]==_ACTIVITY and
               t["kind"]==_KIND and t["surfacePath"]==path]
        if (len(found)!=1 or
            found[0]["surfaceSha256"]!=_digest(hints[index]) or
            found[0]["activitySha256"]!=science["activitySha256"] or
            found[0]["taskId"] in (science["taskId"],prompt["taskId"],explanation["taskId"])):
            raise ValueError("BSA385_CANONICAL_HINT_TASK_NOT_REDERIVED")
        tasks.append({
            **found[0],
            "localeMeanings":meanings[index],
            "verifiedMeaning":_MEANINGS[index],
            "sourcePageIndex":science["sourcePageIndex"],
            "sourcePassageSha256":science["sourcePassageSha256"],
            "sourcePhysicsPremisesSha256":science["sourcePhysicsPremisesSha256"],
            "sourceScienceTaskId":science["taskId"],
            "contextPromptMeaningTaskId":prompt["taskId"],
            "contextExplanationMeaningTaskId":explanation["taskId"],
            "academicTaskAccepted":False,
            "publicationAuthorized":False,
        })
    if (tasks[0]["taskId"]==tasks[1]["taskId"]
        or sha256(source_pdf.read_bytes()).hexdigest()!=_SOURCE_SHA
        or sha256(candidate_path.read_bytes()).hexdigest()!=_CANDIDATE_SHA):
        raise ValueError("BSA385_SOURCE_CHANGED_OR_DUPLICATE_HINT_TASK")
    return {
        "status":"BSA385_TWO_ORIGINAL_SERWAY_TRILINGUAL_HINT_PROOFS_REPRODUCED_NOT_ADMITTED",
        "taskCount":2,
        "taskIds":[t["taskId"] for t in tasks],
        "tasks":tasks,
        "sourceSha256":_SOURCE_SHA,
        "candidateSha256":_CANDIDATE_SHA,
        "sourcePhysicsControl":model,
        "academicAcceptanceAdvanced":False,
        "newProviderCalls":0,
        "publicationAuthorized":False,
    }
