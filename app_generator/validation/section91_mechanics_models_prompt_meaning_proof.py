"""BSA380: independent source-bound EN/MS/ZH meaning for Interactive 09 prompt.

This module derives Newtonian force/momentum/energy from exact rational
particle states; it does not accept a language-surface hash as semantic proof.
It reopens the pinned original source via the independent A44 physics verifier.
"""
from __future__ import annotations

import json
import re
from fractions import Fraction as F
from hashlib import sha256
from pathlib import Path

from app_generator.validation.full_semantic_proof_queue import plan_full_semantic_proofs
from app_generator.validation.section91_formal_physics import _SOURCE_SHA, _CANDIDATE_SHA, _digest
from app_generator.validation.section91_mechanics_models_explanation_proof import (
    _POSITION, _ACTIVITY, independently_prove_mechanics_models_explanation,
)

_KIND = "TRILINGUAL_MEANING_EQUIVALENCE"
_SURFACE = "prompt"
_GRAMMARS = {
    "en": (
        r"In (?P<context>Newtonian|Aristotelian) mechanics, "
        r"(?P<force>net force|balanced force), "
        r"(?P<momentum>linear momentum|angular momentum), and "
        r"(?P<energy>kinetic energy|potential energy) describe "
        r"(?P<distinct>distinct|identical) aspects of "
        r"(?P<motion>particle motion|particle position)[.] "
        r"(?P<instruction>Match|Swap) (?P<each>each|some) conceptual description "
        r"to its (?P<correspondence>corresponding|arbitrary) physical quantity[.]"
    ),
    "ms": (
        r"Dalam mekanik (?P<context>Newton|Aristotle), "
        r"(?P<force>daya padu|daya seimbang), "
        r"(?P<momentum>momentum linear|momentum sudut), dan "
        r"(?P<energy>tenaga kinetik|tenaga keupayaan) menerangkan aspek "
        r"pergerakan zarah (?P<distinct>yang berbeza|yang sama)[.] "
        r"(?P<instruction>Padankan|Tukarkan) (?P<each>setiap|beberapa) "
        r"huraian konseptual dengan kuantiti fizikal yang "
        r"(?P<correspondence>sepadan|rawak)[.]"
    ),
    "zh": (
        r"在(?P<context>牛顿|亚里士多德)力学中，"
        r"(?P<force>合外力|平衡力)、(?P<momentum>线动量|角动量)和"
        r"(?P<energy>动能|势能)描述了粒子(?P<motion>运动|位置)的"
        r"(?P<distinct>不同|相同)方面。"
        r"(?P<instruction>请将|请交换)(?P<each>每个|某些)概念描述与其"
        r"(?P<correspondence>对应|任意)的物理量进行(?P<matching>匹配|替换)。"
    ),
}

_CANONICAL = {
    "newtonianMechanics": True,
    "netForce": True,
    "linearMomentum": True,
    "kineticEnergy": True,
    "distinctAspects": True,
    "particleMotion": True,
    "matchEachDescription": True,
    "correctQuantityMapping": True,
}


def interpret_full_prompt(value: object) -> dict[str, dict[str, bool]]:
    if not isinstance(value, dict) or set(value) != set(_GRAMMARS):
        raise ValueError("BSA380_ALL_THREE_COMPLETE_PROMPT_LOCALES_REQUIRED")
    meanings: dict[str, dict[str, bool]] = {}
    for locale, grammar in _GRAMMARS.items():
        text = value[locale]
        match = re.fullmatch(grammar, text) if isinstance(text, str) else None
        if match is None:
            raise ValueError("BSA380_UNSUPPORTED_OR_INCOMPLETE_INTERACTIVE09_PROMPT")
        capture = match.groupdict()
        words = {
            "en": ("Newtonian", "net force", "linear momentum", "kinetic energy", "distinct",
                   "particle motion", "Match", "each", "corresponding"),
            "ms": ("Newton", "daya padu", "momentum linear", "tenaga kinetik", "yang berbeza",
                   None, "Padankan", "setiap", "sepadan"),
            "zh": ("牛顿", "合外力", "线动量", "动能", "不同",
                   "运动", "请将", "每个", "对应"),
        }[locale]
        keys = ("context", "force", "momentum", "energy", "distinct",
                "motion", "instruction", "each", "correspondence")
        expected = dict(zip(keys, words, strict=True))
        meanings[locale] = {
            "newtonianMechanics": capture["context"] == expected["context"],
            "netForce": capture["force"] == expected["force"],
            "linearMomentum": capture["momentum"] == expected["momentum"],
            "kineticEnergy": capture["energy"] == expected["energy"],
            "distinctAspects": capture["distinct"] == expected["distinct"],
            "particleMotion": (
                locale == "ms" or capture["motion"] == expected["motion"]
            ),
            "matchEachDescription": (capture["instruction"] == expected["instruction"]
                                     and capture["each"] == expected["each"]
                                     and (locale != "zh" or capture["matching"] == "匹配")),
            "correctQuantityMapping": capture["correspondence"] == expected["correspondence"],
        }
    return meanings


def _exact_newtonian_controls() -> dict:
    """Derive the target concepts without reading the matching labels."""
    cases = (
        (F(3, 2), (F(2), F(-1)), (F(5), F(3)), F(3, 4)),
        (F(7, 3), (F(-4), F(2)), (F(-4), F(2)), F(5, 6)),
    )
    states = []
    for mass, before, after, duration in cases:
        p0 = tuple(mass * x for x in before)
        p1 = tuple(mass * x for x in after)
        force = tuple((b - a) / duration for a, b in zip(p0, p1, strict=True))
        energy0 = mass * sum(x*x for x in before) / 2
        energy1 = mass * sum(x*x for x in after) / 2
        if (mass <= 0 or duration <= 0 or
            p0 != tuple(mass * x for x in before) or
            p1 != tuple(mass * x for x in after) or
            force != tuple(mass * (b-a)/duration for a, b in zip(before, after, strict=True)) or
            energy0 < 0 or energy1 < 0):
            raise ValueError("BSA380_NEWTONIAN_EXACT_CONTROL_NOT_DERIVED")
        states.append({
            "mass": str(mass), "duration": str(duration),
            "momentumBefore": list(map(str, p0)),
            "momentumAfter": list(map(str, p1)),
            "netForce": list(map(str, force)),
            "kineticEnergyBefore": str(energy0),
            "kineticEnergyAfter": str(energy1),
        })
    if (states[0]["netForce"] == ["0", "0"] or
        states[1]["netForce"] != ["0", "0"] or
        states[1]["momentumBefore"] == ["0", "0"]):
        raise ValueError("BSA380_NONZERO_MOMENTUM_WITH_ZERO_NET_FORCE_CONTROL_REQUIRED")
    return {
        "states": states,
        "dimensionsMLT": {"netForce": [1, 1, -2],
                          "linearMomentum": [1, 1, -1],
                          "kineticEnergy": [1, 2, -2]},
        "derivedPlacements": {
            "item-rate-of-change": "target-force",
            "item-vector-no-transform": "target-momentum",
            "item-scalar-transforms": "target-energy",
        },
    }


def independently_prove_mechanics_models_prompt_meaning(*, source_pdf: Path, candidate_path: Path) -> dict:
    if (source_pdf.is_symlink() or candidate_path.is_symlink()
            or not source_pdf.is_file() or not candidate_path.is_file()
            or sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA
            or sha256(candidate_path.read_bytes()).hexdigest() != _CANDIDATE_SHA):
        raise ValueError("BSA380_PINNED_ORIGINAL_SERWAY_AND_CANDIDATE_REQUIRED")
    package = json.loads(candidate_path.read_bytes())
    if len(package["activities"]) != _POSITION:
        raise ValueError("BSA380_FROZEN_EIGHTEENTH_ACTIVITY_REQUIRED")
    activity = package["activities"][_POSITION-1]
    if (activity.get("id") != _ACTIVITY or activity.get("type") != "interactive"
            or activity.get("interactionMode") != "matching"):
        raise ValueError("BSA380_FROZEN_INTERACTIVE09_MATCHING_ACTIVITY_REQUIRED")
    prompt = activity[_SURFACE]
    meanings = interpret_full_prompt(prompt)

    # A44 already re-derives the original Serway premises, exact rational
    # momentum/energy examples, original passage and frozen matching roster.
    # This does NOT accept A44's explanation hash as translation equivalence.
    scientific = independently_prove_mechanics_models_explanation(
        source_pdf=source_pdf, candidate_path=candidate_path)
    controls = _exact_newtonian_controls()
    physics = scientific["physics"]
    if (physics["dimensionsMLT"] != {
            "force": controls["dimensionsMLT"]["netForce"],
            "momentum": controls["dimensionsMLT"]["linearMomentum"],
            "energy": controls["dimensionsMLT"]["kineticEnergy"]}
            or physics["derivedPlacements"] != controls["derivedPlacements"]
            or len(physics["exactPairModels"]) != 2):
        raise ValueError("BSA380_INDEPENDENT_FORCE_MOMENTUM_ENERGY_MODELS_DISAGREE")
    interaction = activity["interaction"]
    placements = interaction["placements"]
    if (len(placements) != len(controls["derivedPlacements"])
            or {p["itemId"]: p["targetId"] for p in placements} != controls["derivedPlacements"]
            or len({p["itemId"] for p in placements}) != len(placements)):
        raise ValueError("BSA380_MATCH_EACH_DESCRIPTION_TO_CORRECT_QUANTITY")
    if any(meaning != _CANONICAL for meaning in meanings.values()):
        raise ValueError("BSA380_PROMPT_MEANING_DISAGREES_WITH_ORIGINAL_NEWTONIAN_MODELS")
    queue = plan_full_semantic_proofs(package=package, source_sha256=_SOURCE_SHA)
    rows = [task for task in queue["tasks"] if task["activityId"] == _ACTIVITY
            and task["kind"] == _KIND]
    hits = [task for task in rows if task["surfacePath"] == _SURFACE]
    scientific_rows = [task for task in queue["tasks"]
                       if task["taskId"] == scientific["taskId"]]
    if (queue["taskCount"] != 429 or len(hits) != 1 or len(scientific_rows) != 1
            or hits[0]["surfaceSha256"] != _digest(prompt)
            or hits[0]["activitySha256"] != scientific["activitySha256"]
            or hits[0]["taskId"] == scientific["taskId"]):
        raise ValueError("BSA380_SIGNED_CANONICAL_INTERACTIVE09_PROMPT_TASK_NOT_DERIVED")
    if (sha256(candidate_path.read_bytes()).hexdigest() != _CANDIDATE_SHA
            or sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA):
        raise ValueError("BSA380_SOURCE_CHANGED_DURING_MEANING_PROOF")
    return {
        "taskId": hits[0]["taskId"],
        "kind": _KIND,
        "surfacePath": _SURFACE,
        "activitySha256": hits[0]["activitySha256"],
        "surfaceSha256": hits[0]["surfaceSha256"],
        "sourceSha256": _SOURCE_SHA,
        "candidateSha256": _CANDIDATE_SHA,
        "sourceScienceTaskId": scientific["taskId"],
        "sourcePassageSha256": scientific["sourcePassageSha256"],
        "sourcePhysicsPremisesSha256": scientific["sourcePhysicsPremisesSha256"],
        "sourcePageIndex": scientific["sourcePageIndex"],
        "localeMeanings": meanings,
        "derivedMeaning": _CANONICAL,
        "exactModels": controls,
        "academicTaskAccepted": False,
        "completeAcademicProofGatesStillOpen": 90,
        "newProviderCalls": 0,
        "publicationAuthorized": False,
    }
