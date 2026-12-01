"""Original Serway proof of the complete Interactive 02 explanation in EN/MS/ZH."""
from __future__ import annotations

from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path
import re

from app_generator.validation.full_semantic_proof_queue import plan_full_semantic_proofs
from app_generator.validation.section91_dimension_match_prompt_meaning_proof import (
    _ACTIVITY,
    _KIND,
    _POSITION,
    independently_prove_dimension_match_prompt_meaning,
)
from app_generator.validation.section91_formal_physics import _CANDIDATE_SHA, _SOURCE_SHA, _digest

_SURFACE = "explanation"
_UNIT = r"kg·m/s²?"
_GRAMMARS = {
    "en": (
        r"Newton's second law states that the (?P<force>net force|force) acting on a particle equals "
        r"the (?P<rate>time rate of change|time quotient) of its linear momentum "
        r"\(net force = (?P<law>dp/dt|p/t)\)[.] Confusing force with momentum overlooks this critical "
        r"time derivative[.] Force causes momentum to change over time, and dividing momentum by time "
        rf"(?P<change>alters|preserves) both the physical meaning and the dimensional units from "
        rf"(?P<before>{_UNIT}) to (?P<after>{_UNIT}) \((?P<named>newtons|joules)\)[.]"
    ),
    "ms": (
        r"Hukum Newton kedua menyatakan bahawa (?P<force>daya padu|daya) yang bertindak ke atas zarah "
        r"bersamaan dengan (?P<rate>kadar perubahan momentum linearnya terhadap masa|momentum linearnya dibahagi masa) "
        r"\(daya padu = (?P<law>dp/dt|p/t)\)[.] Mengelirukan daya dengan momentum mengabaikan terbitan masa yang "
        r"penting ini[.] Daya menyebabkan momentum berubah mengikut masa, dan membahagikan momentum dengan masa "
        rf"(?P<change>mengubah|mengekalkan) makna fizikal serta unit dimensi daripada (?P<before>{_UNIT}) "
        rf"kepada (?P<after>{_UNIT}) \((?P<named>newton|joule)\)[.]"
    ),
    "zh": (
        r"牛顿第二定律指出，作用在质点上的(?P<force>合外力|力)等于其线动量(?P<rate>对时间的变化率|除以时间)"
        r"（合外力 = (?P<law>dp/dt|p/t)）。把力与动量混淆忽略了这一关键的时间导数关系。"
        r"力引起动量随时间改变，动量除以时间在物理意义以及量纲单位上都(?P<change>发生了改变|保持不变)，"
        rf"从 (?P<before>{_UNIT}) 变为 (?P<after>{_UNIT})（(?P<named>牛顿|焦耳)）。"
    ),
}


def _interpret(surface: object) -> dict:
    if not isinstance(surface, dict) or surface.keys() != _GRAMMARS.keys():
        raise ValueError("BSA361_COMPLETE_DIMENSION_EXPLANATION_LOCALES_REQUIRED")
    meanings = {}
    for locale, grammar in _GRAMMARS.items():
        text = surface[locale]
        match = re.fullmatch(grammar, text) if isinstance(text, str) else None
        if match is None:
            raise ValueError("BSA361_UNSUPPORTED_COMPLETE_DIMENSION_EXPLANATION")
        meanings[locale] = {
            "netForceOnParticle": match["force"] in {"net force", "daya padu", "合外力"},
            "instantaneousMomentumRate": match["rate"] in {
                "time rate of change", "kadar perubahan momentum linearnya terhadap masa", "对时间的变化率",
            },
            "forceLaw": match["law"],
            "forceChangesMomentum": True,
            "timeQuotientChangesMeaningAndUnits": match["change"] in {"alters", "mengubah", "发生了改变"},
            "momentumUnit": match["before"],
            "timeQuotientUnit": match["after"],
            "namedUnit": "N" if match["named"] in {"newtons", "newton", "牛顿"} else "J",
        }
    return meanings


def _force(mass: F, acceleration: tuple[F, F], jerk: tuple[F, F], time: F) -> tuple[F, ...]:
    return tuple(mass * (a + j * time) for a, j in zip(acceleration, jerk, strict=True))


def _motion_model(*, mass: F, velocity: tuple[F, F], acceleration: tuple[F, F],
                  jerk: tuple[F, F], time: F, step: F) -> dict:
    def momentum(t: F) -> tuple[F, ...]:
        return tuple(mass * (v + a * t + j * t**2 / 2)
                     for v, a, j in zip(velocity, acceleration, jerk, strict=True))

    p = momentum(time)
    p_before, p_after = momentum(time - step), momentum(time + step)
    # The symmetric difference of this quadratic is its exact instantaneous
    # derivative. The forward difference is an interval average.
    rate = tuple((after - before) / (2 * step) for before, after in zip(p_before, p_after, strict=True))
    average = tuple((after - current) / step for after, current in zip(p_after, p, strict=True))
    net_force = _force(mass, acceleration, jerk, time)
    end_force = _force(mass, acceleration, jerk, time + step)
    # A linear force integrates to the exact trapezoid area over the interval.
    if net_force != rate or average != tuple((a + b) / 2 for a, b in zip(net_force, end_force, strict=True)):
        raise ValueError("BSA361_VECTOR_MOMENTUM_RATE_OR_IMPULSE_NOT_REDERIVED")
    return {
        "mass": str(mass), "initialVelocity": list(map(str, velocity)),
        "initialAcceleration": list(map(str, acceleration)), "jerk": list(map(str, jerk)),
        "time": str(time), "interval": str(step),
        "momentum": list(map(str, p)), "netForce": list(map(str, net_force)),
        "intervalAverageForce": list(map(str, average)),
        "momentumPerTime": [str(component / time) for component in p],
        "momentumPerShiftedTime": [str(component / (time + step)) for component in p],
    }


def _exact_models() -> dict:
    accelerating = _motion_model(mass=F(2), velocity=(F(3), F(-1)), acceleration=(F(-1), F(2)),
                                 jerk=(F(1, 2), F(-3, 2)), time=F(2), step=F(1, 2))
    coasting = _motion_model(mass=F(3, 2), velocity=(F(-2), F(1)), acceleration=(F(0), F(0)),
                            jerk=(F(0), F(0)), time=F(1), step=F(2, 3))
    if (not any(map(F, accelerating["netForce"]))
            or accelerating["netForce"] in (accelerating["intervalAverageForce"], accelerating["momentumPerTime"])
            or any(map(F, coasting["netForce"])) or not any(map(F, coasting["momentumPerTime"]))
            or coasting["momentumPerTime"] == coasting["momentumPerShiftedTime"]):
        raise ValueError("BSA361_RATE_AND_TIME_QUOTIENT_CONTROLS_NOT_DISTINGUISHED")
    return {"acceleratingParticle": accelerating, "coastingParticle": coasting}


def _derived_meaning(dimensions: dict) -> dict:
    momentum = dimensions["item-linear-momentum"]
    force = dimensions["item-net-force"]
    quotient = [momentum[0], momentum[1], momentum[2] - 1]
    if momentum != [1, 1, -1] or quotient != force or force != [1, 1, -2]:
        raise ValueError("BSA361_MOMENTUM_RATE_AND_QUOTIENT_SI_DIMENSIONS_NOT_DERIVED")
    return {
        "netForceOnParticle": True, "instantaneousMomentumRate": True, "forceLaw": "dp/dt",
        "forceChangesMomentum": True, "timeQuotientChangesMeaningAndUnits": True,
        "momentumUnit": "kg·m/s", "timeQuotientUnit": "kg·m/s²", "namedUnit": "N",
    }


def independently_prove_dimension_match_explanation_meaning(*, source_pdf: Path, candidate_path: Path) -> dict:
    if candidate_path.is_symlink() or not candidate_path.is_file():
        raise ValueError("BSA361_SOURCE_BINDING_MISMATCH_EXACT_V20_REQUIRED")
    raw = candidate_path.read_bytes()
    if sha256(raw).hexdigest() != _CANDIDATE_SHA:
        raise ValueError("BSA361_SOURCE_BINDING_MISMATCH_EXACT_V20_REQUIRED")
    package = json.loads(raw)
    # Reuse the source premises, page location and dimensional derivation for
    # this activity. Derive the explanation's claims and task ID separately.
    matching = independently_prove_dimension_match_prompt_meaning(source_pdf=source_pdf, candidate_path=candidate_path)
    surface = package["activities"][_POSITION - 1][_SURFACE]
    meanings = _interpret(surface)
    derived = _derived_meaning(matching["dimensionExponents"])
    models = _exact_models()
    if any(meaning != derived for meaning in meanings.values()):
        raise ValueError("BSA361_EXPLANATION_MEANING_DISAGREES_WITH_MOMENTUM_LAW")
    queue = plan_full_semantic_proofs(package=package, source_sha256=_SOURCE_SHA)
    hits = [task for task in queue["tasks"] if task["activityId"] == _ACTIVITY
            and task["kind"] == _KIND and task["surfacePath"] == _SURFACE]
    if (queue["taskCount"] != 429 or len(hits) != 1 or hits[0]["surfaceSha256"] != _digest(surface)
            or hits[0]["activitySha256"] != matching["activitySha256"]):
        raise ValueError("BSA361_CANONICAL_DIMENSION_EXPLANATION_MEANING_TASK_NOT_REDERIVED")
    if (sha256(candidate_path.read_bytes()).hexdigest() != _CANDIDATE_SHA
            or sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA):
        raise ValueError("BSA361_SOURCE_BINDING_MISMATCH_SOURCE_OR_CANDIDATE_CHANGED_DURING_PROOF")
    return {
        **hits[0], "sourceSha256": _SOURCE_SHA, "candidateSha256": _CANDIDATE_SHA,
        "sourcePageIndex": matching["sourcePageIndex"], "sourcePassageSha256": matching["sourcePassageSha256"],
        "sourcePhysicsPremisesSha256": matching["sourcePhysicsPremisesSha256"],
        "localeMeanings": meanings, "derivedMeaning": derived, "exactModels": models,
        "academicTaskAccepted": False, "completeAcademicProofGatesStillOpen": 90,
        "newProviderCalls": 0, "publicationAuthorized": False,
    }
