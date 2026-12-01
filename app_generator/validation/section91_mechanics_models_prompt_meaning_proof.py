"""Original Serway proof of the Interactive 09 matching instruction."""
from __future__ import annotations

import json
import re
from fractions import Fraction as F
from hashlib import sha256
from pathlib import Path

from app_generator.validation.full_semantic_proof_queue import plan_full_semantic_proofs
from app_generator.validation.section91_formal_physics import _CANDIDATE_SHA, _SOURCE_SHA, _digest
from app_generator.validation.section91_mechanics_models_explanation_proof import (
    _ACTIVITY,
    _POSITION,
    independently_prove_mechanics_models_explanation,
)

_KIND = "TRILINGUAL_MEANING_EQUIVALENCE"
_SURFACE = "prompt"
_ANSWER_LOGIC_ISOLATION = "SCALAR_MASS_TIMES_VELOCITY_DESCRIBED_AS_VECTOR_PRODUCT"
_QUANTITIES = {
    "en": {"net force": "netForce", "linear momentum": "linearMomentum", "kinetic energy": "kineticEnergy"},
    "ms": {"daya padu": "netForce", "momentum linear": "linearMomentum", "tenaga kinetik": "kineticEnergy"},
    "zh": {"合外力": "netForce", "线动量": "linearMomentum", "动能": "kineticEnergy"},
}
_GRAMMARS = {
    "en": (
        r"In Newtonian mechanics, ({q}), ({q}), and ({q}) describe distinct aspects of particle motion[.] "
        r"Match each conceptual description to its corresponding physical quantity[.]"
    ),
    "ms": (
        r"Dalam mekanik Newton, ({q}), ({q}), dan ({q}) menerangkan aspek pergerakan zarah yang berbeza[.] "
        r"Padankan setiap huraian konseptual dengan kuantiti fizikal yang sepadan[.]"
    ),
    "zh": r"在牛顿力学中，({q})、({q})和({q})描述了粒子运动的不同方面。请将每个概念描述与其对应的物理量进行匹配。",
}


def _interpret(prompt: object) -> dict:
    if not isinstance(prompt, dict) or prompt.keys() != _GRAMMARS.keys():
        raise ValueError("BSA379_COMPLETE_MECHANICS_PROMPT_LOCALES_REQUIRED")
    meanings = {}
    for locale, grammar in _GRAMMARS.items():
        quantities = _QUANTITIES[locale]
        alternatives = "|".join(map(re.escape, quantities))
        text = prompt[locale]
        matched = re.fullmatch(grammar.format(q=alternatives), text) if isinstance(text, str) else None
        if matched is None:
            raise ValueError("BSA379_UNSUPPORTED_COMPLETE_MECHANICS_PROMPT")
        meanings[locale] = {
            "framework": "NewtonianParticleMotion",
            "operation": "matchEveryDescriptionToCorrespondingQuantity",
            "distinctQuantities": sorted(quantities[quantity] for quantity in matched.groups()),
        }
    return meanings


def _particle_control(mass: F, velocity: tuple[F, F], acceleration: tuple[F, F], slope: tuple[F, F]) -> dict:
    """Evaluate p(t) at t=0 and over one second, with a(t)=a(0)+slope*t."""
    momentum = tuple(mass * component for component in velocity)
    force = tuple(mass * component for component in acceleration)
    # p(t)=m[v(0)+a(0)t+slope*t²/2]. The linear coefficient gives dp/dt at 0.
    at_one = tuple(mass * (v + a + j / 2) for v, a, j in zip(velocity, acceleration, slope, strict=True))
    mean_rate = tuple(after - before for before, after in zip(momentum, at_one, strict=True))
    return {
        "linearMomentum": list(map(str, momentum)), "netForce": list(map(str, force)),
        "meanMomentumRateOverOneSecond": list(map(str, mean_rate)),
        "kineticEnergy": str(mass * sum(component**2 for component in velocity) / 2),
    }


def _derive_meaning(source_physics: dict) -> tuple[dict, dict]:
    mass, velocity = F(3, 2), (F(3), F(-4))
    acceleration, slope = (F(-2), F(1, 3)), (F(4), F(2, 3))
    zero = (F(0), F(0))
    accelerating = _particle_control(mass, velocity, acceleration, slope)
    coasting = _particle_control(mass, velocity, zero, zero)
    reversed_velocity = _particle_control(mass, tuple(-component for component in velocity), zero, zero)
    heavier = _particle_control(2 * mass, tuple(component / 2 for component in velocity), zero, zero)
    if (accelerating["netForce"] == coasting["netForce"]
            or accelerating["netForce"] == accelerating["meanMomentumRateOverOneSecond"]
            or accelerating["linearMomentum"] != coasting["linearMomentum"]
            or accelerating["kineticEnergy"] != coasting["kineticEnergy"]
            or coasting["linearMomentum"] == reversed_velocity["linearMomentum"]
            or coasting["kineticEnergy"] != reversed_velocity["kineticEnergy"]
            or coasting["linearMomentum"] != heavier["linearMomentum"]
            or F(coasting["kineticEnergy"]) != 2 * F(heavier["kineticEnergy"])):
        raise ValueError("BSA379_DISTINCT_FORCE_MOMENTUM_AND_ENERGY_NOT_DERIVED")
    dimensions = {
        "netForce": source_physics["dimensionsMLT"]["force"],
        "linearMomentum": source_physics["dimensionsMLT"]["momentum"],
        "kineticEnergy": source_physics["dimensionsMLT"]["energy"],
    }
    if len({tuple(exponents) for exponents in dimensions.values()}) != len(dimensions):
        raise ValueError("BSA379_DISTINCT_QUANTITY_DIMENSIONS_REQUIRED")
    return {
        "framework": "NewtonianParticleMotion",
        "operation": "matchEveryDescriptionToCorrespondingQuantity",
        "distinctQuantities": sorted(dimensions),
    }, {
        "dimensionsMLT": dimensions, "accelerating": accelerating, "coasting": coasting,
        "reversedVelocity": reversed_velocity, "sameMomentumGreaterMass": heavier,
    }


def independently_prove_mechanics_models_prompt_meaning(*, source_pdf: Path, candidate_path: Path) -> dict:
    if candidate_path.is_symlink() or not candidate_path.is_file():
        raise ValueError("BSA379_SOURCE_BINDING_MISMATCH_EXACT_V20_REQUIRED")
    raw = candidate_path.read_bytes()
    if sha256(raw).hexdigest() != _CANDIDATE_SHA:
        raise ValueError("BSA379_SOURCE_BINDING_MISMATCH_EXACT_V20_REQUIRED")
    package = json.loads(raw)
    activities = package["activities"]
    if len(activities) != _POSITION:
        raise ValueError("BSA379_FROZEN_EIGHTEENTH_ACTIVITY_REQUIRED")
    activity = activities[_POSITION - 1]
    if (activity.get("id"), activity.get("type"), activity.get("interactionMode")) != (_ACTIVITY, "interactive", "matching"):
        raise ValueError("BSA379_FROZEN_EIGHTEENTH_ACTIVITY_REQUIRED")
    surface = activity[_SURFACE]
    meanings = _interpret(surface)

    # Re-open the pinned original source through the A44 science producer.
    science = independently_prove_mechanics_models_explanation(source_pdf=source_pdf, candidate_path=candidate_path)
    derived, models = _derive_meaning(science["physics"])
    if any(meaning != derived for meaning in meanings.values()):
        raise ValueError("BSA379_PROMPT_MEANING_DISAGREES_WITH_SERWAY_MECHANICS")

    queue = plan_full_semantic_proofs(package=package, source_sha256=_SOURCE_SHA)
    hits = [row for row in queue["tasks"] if (row["activityId"], row["kind"], row["surfacePath"])
            == (_ACTIVITY, _KIND, _SURFACE)]
    if (queue["taskCount"] != 429 or len(hits) != 1 or hits[0]["surfaceSha256"] != _digest(surface)
            or hits[0]["surfaceSha256"] != science["trilingualSurfaceSha256"][_SURFACE]
            or hits[0]["activitySha256"] != science["activitySha256"] or hits[0]["taskId"] == science["taskId"]):
        raise ValueError("BSA379_CANONICAL_MECHANICS_PROMPT_TASK_NOT_REDERIVED")
    if (sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA
            or sha256(candidate_path.read_bytes()).hexdigest() != _CANDIDATE_SHA):
        raise ValueError("BSA379_SOURCE_BINDING_MISMATCH_SOURCE_OR_CANDIDATE_CHANGED_DURING_PROOF")
    proof = {
        **hits[0], "sourceSha256": _SOURCE_SHA, "candidateSha256": _CANDIDATE_SHA,
        "sourcePageIndex": science["sourcePageIndex"], "sourcePassageSha256": science["sourcePassageSha256"],
        "sourcePhysicsPremisesSha256": science["sourcePhysicsPremisesSha256"],
        "sourceScienceTaskId": science["taskId"], "sourceScienceWitnessSha256": science["witnessSha256"],
        "localeMeanings": meanings, "derivedMeaning": derived, "exactModels": models,
        "academicTaskAccepted": False, "completeAcademicProofGatesStillOpen": 90,
        "newProviderCalls": 0, "publicationAuthorized": False,
    }
    return {**proof, "witnessSha256": _digest(proof)}
