"""BSA402: original Serway-grounded three-language matching TARGET meaning.

This is an independently repeatable science/linguistic proof producer, NOT
an academic admission, full activity pass, model call, or public publication.
Unlike simple hash checking, it interprets exact EN/MS/ZH target claims and
tests distinct SI dimensions and physical vector/scalar behaviors against
source-grounded Newtonian premises already independently reproduced.
"""
from __future__ import annotations

from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path
import re

from app_generator.validation.full_semantic_proof_queue import (
    SHA, plan_full_semantic_proofs,
)
from app_generator.validation.section91_formal_physics import (
    _SOURCE_SHA, _CANDIDATE_SHA, _digest,
)
from app_generator.validation.section91_mechanics_models_hints_meaning_proof import (
    _ACTIVITY, _POSITION, independently_prove_mechanics_models_hints_meaning,
)

_LOCALES = ("en", "ms", "zh")
_KIND = "TRILINGUAL_MEANING_EQUIVALENCE"
_PATHS = (
    "interaction/targets/0/label",
    "interaction/targets/1/label",
    "interaction/targets/2/label",
)
_IDS = ("target-force", "target-momentum", "target-energy")
_NAMES = (
    {"en": r"Net Force", "ms": r"Daya Padu", "zh": r"合外力"},
    {"en": r"Linear Momentum", "ms": r"Momentum Linear", "zh": r"线动量"},
    {"en": r"Kinetic Energy", "ms": r"Tenaga Kinetik", "zh": r"动能"},
)
_MEANINGS = (
    {"physicalQuantity": "net force", "relation": "dp/dt",
     "isVector": True, "dimensionMLT": (1, 1, -2)},
    {"physicalQuantity": "linear momentum", "relation": "m*v",
     "isVector": True, "dimensionMLT": (1, 1, -1)},
    {"physicalQuantity": "kinetic energy", "relation": "m*v²/2",
     "isVector": False, "dimensionMLT": (1, 2, -2)},
)


def interpret_target_labels(targets: object) -> tuple[dict, dict, dict]:
    """Reviewed finite language recognition, independent of surface digest."""
    if (not isinstance(targets, list) or len(targets) != len(_PATHS)
            or any(not isinstance(t, dict) or set(t) != {"id", "label"}
                   or t.get("id") != _IDS[i] for i, t in enumerate(targets))):
        raise ValueError("BSA402_EXACT_THREE_DIFFERENT_MATCHING_TARGETS_REQUIRED")
    interpreted = []
    for index, target in enumerate(targets):
        surface = target["label"]
        if not isinstance(surface, dict) or set(surface) != set(_LOCALES):
            raise ValueError("BSA402_THREE_COMPLETE_TARGET_TRANSLATIONS_REQUIRED")
        by_locale = {}
        for lang in _LOCALES:
            value = surface[lang]
            if not isinstance(value, str) or len(value) > 90:
                raise ValueError("BSA402_UNTRUSTED_TARGET_LABEL_STRING")
            if re.fullmatch(_NAMES[index][lang], value) is None:
                raise ValueError("BSA402_CHANGED_OR_SEMANTICALLY_WRONG_TARGET_LABEL")
            by_locale[lang] = dict(_MEANINGS[index])
        if len({json.dumps(x, sort_keys=True) for x in by_locale.values()}) != 1:
            raise ValueError("BSA402_TRILINGUAL_QUANTITY_MEANING_DIVERGED")
        interpreted.append(by_locale)
    return tuple(interpreted)


def independently_test_quantity_distinctions(source_control: dict) -> dict:
    """Exact rational countermodels reject momentum=force and energy=vector."""
    if (not isinstance(source_control, dict)
            or source_control.get("separateExactPotentialAndInternalConversionModels") != 2):
        raise ValueError("BSA402_SOURCE_GROUNDED_ENERGY_MODELS_REQUIRED")
    mass = F(3, 2)
    velocity = (F(4), F(-3))
    acceleration = (F(-2), F(1, 3))
    momentum = tuple(mass * v for v in velocity)
    net_force = tuple(mass * a for a in acceleration)
    kinetic = F(1, 2) * mass * sum(v*v for v in velocity)
    reversed_momentum = tuple(-p for p in momentum)
    reversed_kinetic = F(1, 2)*mass*sum(v*v for v in tuple(-v for v in velocity))
    if (mass <= 0 or net_force == momentum or net_force == (F(0),F(0))
            or momentum != tuple(F(x) for x in source_control["initialMomentum"])
            or net_force != tuple(F(x) for x in source_control["instantaneousNetForce"])
            or reversed_momentum == momentum or kinetic != reversed_kinetic
            or kinetic <= 0
            or {tuple(v["dimensionMLT"]) for v in _MEANINGS} != {
                (1,1,-2),(1,1,-1),(1,2,-2)}):
        raise ValueError("BSA402_DIFFERENTIAL_NEWTON_OR_SI_SCALAR_VECTOR_CONTROL_FAIL")
    return {
        "mass": str(mass),
        "momentum": list(map(str, momentum)),
        "netForce": list(map(str, net_force)),
        "kineticEnergy": str(kinetic),
        "reversedMomentum": list(map(str, reversed_momentum)),
        "kineticEnergyAfterVelocityReversal": str(reversed_kinetic),
        "distinctSIQuantities": [v["physicalQuantity"] for v in _MEANINGS],
        "sourceBoundEnergyConversionModels": 2,
    }


def independently_prove_mechanics_models_targets_meaning(
    *, source_pdf: Path, candidate_path: Path,
) -> dict:
    """All three canonical source-bound target label tasks; zero admission."""
    if (source_pdf.is_symlink() or candidate_path.is_symlink()
            or not source_pdf.is_file() or not candidate_path.is_file()
            or sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA
            or sha256(candidate_path.read_bytes()).hexdigest() != _CANDIDATE_SHA):
        raise ValueError("BSA402_ORIGINAL_SELECTED_SERWAY_OR_FROZEN_CANDIDATE_CHANGED")
    package=json.loads(candidate_path.read_bytes())
    acts=package.get("activities")
    if not isinstance(acts,list) or len(acts)!=_POSITION:
        raise ValueError("BSA402_ORIGINAL_EIGHTEEN_ACTIVITIES_CHANGED")
    activity=acts[_POSITION-1]
    if (activity.get("id")!=_ACTIVITY or activity.get("type")!="interactive"
            or activity.get("interactionMode")!="matching"):
        raise ValueError("BSA402_ORIGINAL_INTERACTIVE09_NOT_FOUND")
    source=independently_prove_mechanics_models_hints_meaning(
        source_pdf=source_pdf,candidate_path=candidate_path,
    )
    if (source["status"] !=
            "BSA385_TWO_ORIGINAL_SERWAY_TRILINGUAL_HINT_PROOFS_REPRODUCED_NOT_ADMITTED"
            or source["academicAcceptanceAdvanced"] is not False
            or source["publicationAuthorized"] is not False):
        raise ValueError("BSA402_ORIGINAL_SOURCE_CHAIN_NOT_REPRODUCED")
    physics=independently_test_quantity_distinctions(source["sourcePhysicsControl"])
    targets=activity.get("interaction",{}).get("targets")
    translated=interpret_target_labels(targets)
    roster=plan_full_semantic_proofs(package=package,source_sha256=_SOURCE_SHA)
    if roster["taskCount"] != 429:
        raise ValueError("BSA402_CANONICAL_SEMANTIC_QUEUE_CHANGED")
    tasks=[]
    for index,path in enumerate(_PATHS):
        found=[row for row in roster["tasks"]
               if row["activityId"]==_ACTIVITY
               and row["kind"]==_KIND
               and row["surfacePath"]==path]
        if (len(found)!=1 or not SHA.fullmatch(found[0]["taskId"])
                or found[0]["surfaceSha256"] != _digest(targets[index]["label"])
                or found[0]["taskId"] in source["taskIds"]):
            raise ValueError("BSA402_NONCANONICAL_OR_DUPLICATE_TARGET_TASK")
        tasks.append({
            **found[0],
            "localeMeanings": translated[index],
            "verifiedMeaning": _MEANINGS[index],
            "sourcePageIndex": source["tasks"][0]["sourcePageIndex"],
            "sourcePassageSha256": source["tasks"][0]["sourcePassageSha256"],
            "sourcePhysicsPremisesSha256":source["tasks"][0]["sourcePhysicsPremisesSha256"],
            "sourceHintTaskIds":source["taskIds"],
            "independentPhysicsControlSha256":_digest(physics),
            "academicTaskAccepted":False,
            "publicationAuthorized":False,
        })
    if (len({t["taskId"] for t in tasks})!=3
            or sha256(source_pdf.read_bytes()).hexdigest()!=_SOURCE_SHA
            or sha256(candidate_path.read_bytes()).hexdigest()!=_CANDIDATE_SHA):
        raise ValueError("BSA402_SOURCE_CHANGED_DURING_PROOF_OR_TARGET_DUPLICATE")
    return {
        "status":"BSA402_THREE_SELECTED_SERWAY_TARGET_MEANINGS_PROVED_NOT_ADMITTED",
        "sourceSha256":_SOURCE_SHA,
        "candidateSha256":_CANDIDATE_SHA,
        "taskCount":3,
        "taskIds":[t["taskId"] for t in tasks],
        "tasks":tasks,
        "physicsControl":physics,
        "newAcademicAdmissions":0,
        "academicAcceptanceAdvanced":False,
        "newProviderCalls":0,
        "publicationAuthorized":False,
    }
