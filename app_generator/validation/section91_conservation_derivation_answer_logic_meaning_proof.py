"""Original Serway proof of the Interactive 05 trilingual answer logic."""
from __future__ import annotations

from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path
import re

from app_generator.validation.full_semantic_proof_queue import plan_full_semantic_proofs
from app_generator.validation.section91_conservation_derivation_explanation_proof import (
    _ACTIVITY,
    _POSITION,
    independently_prove_conservation_derivation_explanation,
)
from app_generator.validation.section91_formal_physics import _CANDIDATE_SHA, _SOURCE_SHA, _digest

_KIND = "TRILINGUAL_MEANING_EQUIVALENCE"
_SURFACE = "answerLogic"
_CONTRAST_EXPLANATION_ISOLATION = "MALAY_SERUPA_DOES_NOT_ESTABLISH_EQUAL_BODY_MASS"

_FORCES = r"F_21 (?P<forces>[+-]) F_12 = (?P<force_rhs>[01])"
_INERTIA = r"m_1 a_1 (?P<inertia>[+-]) m_2 a_2 = (?P<inertia_rhs>[01])"
_DERIVATIVE = r"(?P<derivative>d\(m_1 v_1 [+-] m_2 v_2\)/d[tx]) = (?P<rate_rhs>[01])"
_TOTAL = r"p_tot = (?P<total>p_1 [+-] p_2)"
_GRAMMARS = {
    "en": (
        r"First, the sum of (?P<internal>internal|external) forces in an (?P<scope>isolated|open) "
        rf"two-particle system is zero by Newton's (?P<force_law>third|second) law: {_FORCES}[.] "
        rf"Second, using Newton's (?P<rate_law>second|third) law gives {_INERTIA}[.] "
        rf"Third, substituting a = (?P<acceleration>dv/dt|v/t) gives {_DERIVATIVE}[.] "
        rf"Finally, because this time derivative is zero, the total system momentum {_TOTAL} must "
        r"(?P<constancy>remain constant|be zero)[.]"
    ),
    "ms": (
        r"Pertama, jumlah daya (?P<internal>dalaman|luaran) dalam sistem dua zarah "
        rf"(?P<scope>terpencil|terbuka) adalah sifar mengikut hukum (?P<force_law>ketiga|kedua) Newton: {_FORCES}[.] "
        rf"Kedua, menggunakan hukum (?P<rate_law>kedua|ketiga) Newton menghasilkan {_INERTIA}[.] "
        rf"Ketiga, menggantikan a = (?P<acceleration>dv/dt|v/t) menghasilkan {_DERIVATIVE}[.] "
        rf"Akhir sekali, oleh kerana pembezaan masa ini ialah sifar, jumlah momentum sistem {_TOTAL} mestilah "
        r"(?P<constancy>kekal malar|sifar)[.]"
    ),
    "zh": (
        r"第一步，根据牛顿第(?P<force_law>三|二)定律，(?P<scope>孤立|开放)双粒子系统的"
        rf"(?P<internal>内力|外力)之和为零：{_FORCES}。第二步，应用牛顿第(?P<rate_law>二|三)定律得到 {_INERTIA}。"
        rf"第三步，代入 a = (?P<acceleration>dv/dt|v/t) 得到 {_DERIVATIVE}。"
        rf"最后，因为该时间导数为零，系统总动量 {_TOTAL} 必然(?P<constancy>保持恒定|为零)。"
    ),
}


def _interpret(surface: object) -> dict:
    if not isinstance(surface, dict) or surface.keys() != _GRAMMARS.keys():
        raise ValueError("BSA366_COMPLETE_CONSERVATION_ANSWER_LOGIC_LOCALES_REQUIRED")
    meanings = {}
    for locale, grammar in _GRAMMARS.items():
        sentence = surface[locale]
        match = re.fullmatch(grammar, sentence) if isinstance(sentence, str) else None
        if match is None:
            raise ValueError("BSA366_UNSUPPORTED_COMPLETE_CONSERVATION_ANSWER_LOGIC")
        meanings[locale] = {
            "isolatedTwoParticleSystem": match["scope"] in {"isolated", "terpencil", "孤立"},
            "mutualForces": {
                "internal": match["internal"] in {"internal", "dalaman", "内力"},
                "law": 3 if match["force_law"] in {"third", "ketiga", "三"} else 2,
                "operator": match["forces"], "rhs": int(match["force_rhs"]),
            },
            "massTimesAcceleration": {
                "law": 2 if match["rate_law"] in {"second", "kedua", "二"} else 3,
                "operator": match["inertia"], "rhs": int(match["inertia_rhs"]),
            },
            "accelerationDefinition": match["acceleration"],
            "derivative": {"expression": match["derivative"], "rhs": int(match["rate_rhs"])},
            "systemMomentum": match["total"],
            "constantRatherThanZero": match["constancy"] in {"remain constant", "kekal malar", "保持恒定"},
        }
    return meanings


def _exact_trajectory(force1: tuple[F, F], external2: tuple[F, F]) -> dict:
    """Evaluate p(t), dp/dt and forces for a smooth interaction with constant masses."""
    masses = (F(3, 2), F(5, 3))
    initial_velocities = ((F(1, 2), F(4, 3)), (F(-2), F(1, 4)))
    force2 = tuple(-value + external for value, external in zip(force1, external2))
    coefficients = (force1, force2)  # Net forces are vector coefficients times t.
    samples = []
    for t in (F(0), F(1, 2), F(3, 2)):
        velocities = [tuple(v + c * t**2 / (2 * mass) for v, c in zip(initial, coefficient))
                      for mass, initial, coefficient in zip(masses, initial_velocities, coefficients)]
        momenta = [tuple(mass * v for v in velocity) for mass, velocity in zip(masses, velocities)]
        velocity_rates = [tuple(c * t / mass for c in coefficient) for mass, coefficient in zip(masses, coefficients)]
        rates = [tuple(mass * a for a in acceleration) for mass, acceleration in zip(masses, velocity_rates)]
        net_forces = [tuple(c * t for c in coefficient) for coefficient in coefficients]
        total_rate = tuple(map(sum, zip(*rates)))
        if rates != net_forces or total_rate != tuple(c * t for c in external2):
            raise ValueError("BSA366_NEWTON_MOMENTUM_RATE_NOT_DERIVED")
        samples.append({
            "time": str(t),
            "particleMomenta": [list(map(str, momentum)) for momentum in momenta],
            "particleMomentumRates": [list(map(str, rate)) for rate in rates],
            "totalMomentum": list(map(str, map(sum, zip(*momenta)))),
            "totalMomentumRate": list(map(str, total_rate)),
        })
    return {"masses": list(map(str, masses)), "mutualForceOnParticle1Coefficient": list(map(str, force1)),
            "externalForceOnParticle2Coefficient": list(map(str, external2)), "samples": samples}


def _derive_meaning(symbolic: dict) -> tuple[dict, dict]:
    # A40 derives coefficients for mutual force and each of the two external forces.
    if symbolic != {"particle1Rate": [1, 1, 0], "particle2Rate": [-1, 0, 1], "systemRate": [0, 1, 1]}:
        raise ValueError("BSA366_MUTUAL_FORCE_DOES_NOT_CANCEL_SYMBOLICALLY")
    zero, mutual = (F(0), F(0)), (F(7, 3), F(-2))
    models = {
        "isolatedInteraction": _exact_trajectory(mutual, zero),
        "isolatedWithoutInteraction": _exact_trajectory(zero, zero),
        "externalForceControl": _exact_trajectory(mutual, (F(2), F(1, 2))),
    }
    isolated = models["isolatedInteraction"]["samples"]
    coasting = models["isolatedWithoutInteraction"]["samples"]
    external = models["externalForceControl"]["samples"]
    initial, ending = isolated[0], isolated[-1]
    total = initial["totalMomentum"]
    if (total == ["0", "0"] or any(row["totalMomentum"] != total or row["totalMomentumRate"] != ["0", "0"]
                                    for row in [*isolated, *coasting])
            or any(a == b for a, b in zip(initial["particleMomenta"], ending["particleMomenta"]))
            or any(row["particleMomenta"] != initial["particleMomenta"] for row in coasting)
            or external[0]["totalMomentum"] != total or external[-1]["totalMomentum"] == total
            or external[-1]["totalMomentumRate"] != ["3", "3/4"]):
        raise ValueError("BSA366_CONSTANCY_AND_ISOLATION_CONTROLS_NOT_DERIVED")
    meaning = {
        "isolatedTwoParticleSystem": True,
        "mutualForces": {"internal": True, "law": 3, "operator": "+", "rhs": 0},
        "massTimesAcceleration": {"law": 2, "operator": "+", "rhs": 0},
        "accelerationDefinition": "dv/dt",
        "derivative": {"expression": "d(m_1 v_1 + m_2 v_2)/dt", "rhs": 0},
        "systemMomentum": "p_1 + p_2",
        "constantRatherThanZero": True,
    }
    return meaning, {"generalVectorRate": symbolic, **models}


def independently_prove_conservation_derivation_answer_logic_meaning(
    *, source_pdf: Path, candidate_path: Path,
) -> dict:
    if candidate_path.is_symlink() or not candidate_path.is_file():
        raise ValueError("BSA366_SOURCE_BINDING_MISMATCH_EXACT_V20_REQUIRED")
    raw = candidate_path.read_bytes()
    if sha256(raw).hexdigest() != _CANDIDATE_SHA:
        raise ValueError("BSA366_SOURCE_BINDING_MISMATCH_EXACT_V20_REQUIRED")
    package = json.loads(raw)
    activities = package["activities"]
    if len(activities) != 18:
        raise ValueError("BSA366_FROZEN_FOURTEENTH_ACTIVITY_REQUIRED")
    activity = activities[_POSITION - 1]
    if (activity["id"], activity["type"], activity.get("interactionMode")) != (_ACTIVITY, "interactive", "ordering"):
        raise ValueError("BSA366_FROZEN_FOURTEENTH_ACTIVITY_REQUIRED")
    surface = activity[_SURFACE]
    meanings = _interpret(surface)
    # Reopen the original PDF and derive its scientific premises independently
    # of the localized answer logic. A40's canonical explanation has a separate ID.
    source = independently_prove_conservation_derivation_explanation(source_pdf=source_pdf, candidate_path=candidate_path)
    derived, models = _derive_meaning(source["physics"]["generalVectorRate"])
    if any(meaning != derived for meaning in meanings.values()):
        raise ValueError("BSA366_ANSWER_LOGIC_MEANING_DISAGREES_WITH_SERWAY_PHYSICS")
    queue = plan_full_semantic_proofs(package=package, source_sha256=_SOURCE_SHA)
    hits = [row for row in queue["tasks"] if row["activityId"] == _ACTIVITY
            and row["kind"] == _KIND and row["surfacePath"] == _SURFACE]
    if (queue["taskCount"] != 429 or len(hits) != 1 or hits[0]["surfaceSha256"] != _digest(surface)
            or hits[0]["activitySha256"] != source["activitySha256"] or hits[0]["taskId"] == source["taskId"]):
        raise ValueError("BSA366_CANONICAL_CONSERVATION_ANSWER_LOGIC_TASK_NOT_REDERIVED")
    if (sha256(candidate_path.read_bytes()).hexdigest() != _CANDIDATE_SHA
            or sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA):
        raise ValueError("BSA366_SOURCE_BINDING_MISMATCH_SOURCE_OR_CANDIDATE_CHANGED_DURING_PROOF")
    return {
        **hits[0], "sourceSha256": _SOURCE_SHA, "candidateSha256": _CANDIDATE_SHA,
        "sourcePageIndex": source["sourcePageIndex"], "sourcePassageSha256": source["sourcePassageSha256"],
        "sourcePhysicsPremisesSha256": source["sourcePhysicsPremisesSha256"],
        "localeMeanings": meanings, "derivedMeaning": derived, "exactModels": models,
        "academicTaskAccepted": False, "completeAcademicProofGatesStillOpen": 90,
        "newProviderCalls": 0, "publicationAuthorized": False,
    }
