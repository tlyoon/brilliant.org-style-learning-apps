"""Reprove the complete Interactive 04 answer logic from the original Serway source."""
from __future__ import annotations

from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path
import re

from app_generator.validation.full_semantic_proof_queue import plan_full_semantic_proofs
from app_generator.validation.section91_contrast_prompt_meaning_proof import (
    _ACTIVITY,
    _KIND,
    _POSITION,
    independently_prove_contrast_prompt_meaning,
)
from app_generator.validation.section91_formal_physics import _CANDIDATE_SHA, _SOURCE_SHA, _digest
from app_generator.validation.section91_mechanics_models_explanation_proof import _particle

_SURFACE = "answerLogic"
_MOMENTUM = r"p = m(?P<operation> | \+ )v"
_ENERGY = r"K = \((?P<factor>[12]/[12])\) m v\^(?P<power>[12])"
_GRAMMARS = {
    "en": (
        rf"Linear momentum {_MOMENTUM} is a (?P<momentum_kind>vector|scalar) (?P<direction>sharing|opposing) "
        r"the velocity vector's direction, (?P<cancellation>allowing|requiring) opposite momenta to cancel to zero, "
        rf"and it (?P<momentum_conversion>cannot|can) transform into other forms[.] Kinetic energy {_ENERGY} "
        r"is a (?P<energy_kind>scalar|vector) that is strictly (?P<sign>non-negative|negative) for moving bodies "
        r"and (?P<energy_conversion>can|cannot) transform into potential (?P<destinations>or|and) thermal energy[.]"
    ),
    "ms": (
        rf"Momentum linear {_MOMENTUM} ialah (?P<momentum_kind>vektor|skalar) yang "
        r"(?P<direction>berkongsi|menentang) arah vektor halaju, (?P<cancellation>membolehkan|mewajibkan) "
        r"momentum bertentangan saling membatal kepada sifar, dan ia (?P<momentum_conversion>tidak boleh|boleh) "
        rf"berubah ke bentuk lain[.] Tenaga kinetik {_ENERGY} ialah (?P<energy_kind>skalar|vektor) yang sentiasa "
        r"(?P<sign>bukan negatif|negatif) untuk jasad yang bergerak dan (?P<energy_conversion>boleh|tidak boleh) "
        r"berubah menjadi tenaga keupayaan (?P<destinations>atau|dan) haba[.]"
    ),
    "zh": (
        rf"线动量 {_MOMENTUM} 是与速度矢量(?P<direction>同向|反向)的(?P<momentum_kind>矢量|标量)，"
        r"因此相反方向的动量(?P<cancellation>可以|必然)相互抵消为零，且动量(?P<momentum_conversion>不会|会)转化为其他形式。"
        rf"动能 {_ENERGY} 是(?P<energy_kind>标量|矢量)，对于运动物体恒为(?P<sign>非负|负)，"
        r"且(?P<energy_conversion>可以|不可以)在相互作用中转化为势能(?P<destinations>或|和)热能。"
    ),
}


def _interpret(surface: object) -> dict:
    if not isinstance(surface, dict) or surface.keys() != _GRAMMARS.keys():
        raise ValueError("BSA365_COMPLETE_CONTRAST_ANSWER_LOGIC_LOCALES_REQUIRED")
    meanings = {}
    for locale, grammar in _GRAMMARS.items():
        sentence = surface[locale]
        match = re.fullmatch(grammar, sentence) if isinstance(sentence, str) else None
        if match is None:
            raise ValueError("BSA365_UNSUPPORTED_COMPLETE_CONTRAST_ANSWER_LOGIC")
        meanings[locale] = {
            "momentumOperation": "product" if match["operation"] == " " else "sum",
            "momentumIsVector": match["momentum_kind"] in {"vector", "vektor", "矢量"},
            "alignedWithVelocity": match["direction"] in {"sharing", "berkongsi", "同向"},
            "oppositeCancellationIsPossible": match["cancellation"] in {"allowing", "membolehkan", "可以"},
            "momentumCanConvert": match["momentum_conversion"] in {"can", "boleh", "会"},
            "kineticEnergyFactor": str(F(match["factor"])),
            "kineticEnergySpeedPower": int(match["power"]),
            "kineticEnergyIsScalar": match["energy_kind"] in {"scalar", "skalar", "标量"},
            "kineticEnergyNonnegativeInMotion": match["sign"] in {"non-negative", "bukan negatif", "非负"},
            "kineticEnergyCanConvert": match["energy_conversion"] in {"can", "boleh", "可以"},
            "alternativeEnergyDestinations": match["destinations"] in {"or", "atau", "或"},
        }
    return meanings


def _exact_kinematics() -> dict:
    mass = F(2)
    velocity = (F(3, 5), F(4, 5))
    x, y = velocity
    momentum, energy = _particle(mass, velocity)
    turned, turned_energy = _particle(mass, (-y, x))
    faster, faster_energy = _particle(mass, (2 * x, 2 * y))
    if (momentum != (mass * x, mass * y) or turned != (-momentum[1], momentum[0])
            or turned == momentum or faster != tuple(2 * p for p in momentum)
            or energy != mass * (x**2 + y**2) / 2 or energy <= 0
            or turned_energy != energy or faster_energy != 4 * energy):
        raise ValueError("BSA365_VECTOR_AND_QUADRATIC_SCALAR_MODELS_NOT_DERIVED")

    # Same opposite speed gives a residual with unequal masses. Halving the
    # heavier body's speed cancels momentum while both bodies retain energy.
    partner_mass = 2 * mass
    pairs = {}
    for label, speed_ratio in (("sameSpeed", F(1)), ("matchedMomentum", F(1, 2)), ("atRest", F(0))):
        partner, partner_energy = _particle(partner_mass, (-speed_ratio * x, -speed_ratio * y))
        total = tuple(a + b for a, b in zip(momentum, partner))
        if (partner != tuple(-2 * speed_ratio * p for p in momentum)
                or partner_energy != 2 * speed_ratio**2 * energy):
            raise ValueError("BSA365_OPPOSITE_CANCELLATION_OR_SCALAR_ADDITION_NOT_DERIVED")
        pairs[label] = {"partnerSpeedRatio": str(speed_ratio), "partnerMomentum": list(map(str, partner)),
                        "totalMomentum": list(map(str, total)), "totalKineticEnergy": str(energy + partner_energy)}
    return {"mass": str(mass), "partnerMass": str(partner_mass), "velocity": list(map(str, velocity)),
            "momentum": list(map(str, momentum)), "turnedMomentum": list(map(str, turned)),
            "kineticEnergy": str(energy), "turnedKineticEnergy": str(turned_energy),
            "doubledSpeedKineticEnergy": str(faster_energy), "pairs": pairs}


def _check_energy_conversion(model: dict) -> None:
    before = model["totalMomentumBefore"]
    kinetic_after = F(model["kineticEnergyAtCommonVelocity"])
    loss = F(model["kineticEnergyBefore"]) - kinetic_after
    # The spring and a dissipative contact are separate realizations. In the
    # latter, thermal internal energy can account for the loss of bulk motion.
    if (before == ["0", "0"] or kinetic_after <= 0 or loss <= 0
            or F(model["springPotentialEnergyGain"]) != loss or F(model["inelasticInternalEnergyGain"]) != loss
            or before != model["totalMomentumAtMaximumCompression"] or before != model["totalMomentumAfterSticking"]
            or model["particleMomentumAtZeroSpringForce"] == model["particleMomentumAtMaximumCompression"]):
        raise ValueError("BSA365_ENERGY_CONVERSION_AND_MOMENTUM_TRANSFER_NOT_DERIVED")


def independently_prove_contrast_answer_logic_meaning(*, source_pdf: Path, candidate_path: Path) -> dict:
    if candidate_path.is_symlink() or not candidate_path.is_file():
        raise ValueError("BSA365_SOURCE_BINDING_MISMATCH_EXACT_V20_REQUIRED")
    raw = candidate_path.read_bytes()
    if sha256(raw).hexdigest() != _CANDIDATE_SHA:
        raise ValueError("BSA365_SOURCE_BINDING_MISMATCH_EXACT_V20_REQUIRED")
    package = json.loads(raw)
    activities = package["activities"]
    if len(activities) != 18 or activities[_POSITION - 1]["id"] != _ACTIVITY:
        raise ValueError("BSA365_FROZEN_THIRTEENTH_ACTIVITY_REQUIRED")
    surface = activities[_POSITION - 1][_SURFACE]
    meanings = _interpret(surface)
    # This reruns the original-PDF checks and the activity's classification.
    # It supplies the source premise that linear momentum has only one form.
    prompt = independently_prove_contrast_prompt_meaning(source_pdf=source_pdf, candidate_path=candidate_path)
    kinematics = _exact_kinematics()
    conversion = prompt["exactModels"]["conversion"]
    _check_energy_conversion(conversion)
    derived = {
        "momentumOperation": "product", "momentumIsVector": True, "alignedWithVelocity": True,
        "oppositeCancellationIsPossible": True, "momentumCanConvert": False,
        "kineticEnergyFactor": "1/2", "kineticEnergySpeedPower": 2, "kineticEnergyIsScalar": True,
        "kineticEnergyNonnegativeInMotion": True, "kineticEnergyCanConvert": True,
        "alternativeEnergyDestinations": True,
    }
    if any(meaning != derived for meaning in meanings.values()):
        raise ValueError("BSA365_ANSWER_LOGIC_MEANING_DISAGREES_WITH_SERWAY_PHYSICS")
    queue = plan_full_semantic_proofs(package=package, source_sha256=_SOURCE_SHA)
    hits = [task for task in queue["tasks"] if task["activityId"] == _ACTIVITY
            and task["kind"] == _KIND and task["surfacePath"] == _SURFACE]
    if (queue["taskCount"] != 429 or len(hits) != 1 or hits[0]["surfaceSha256"] != _digest(surface)
            or hits[0]["activitySha256"] != prompt["activitySha256"]):
        raise ValueError("BSA365_CANONICAL_CONTRAST_ANSWER_LOGIC_TASK_NOT_REDERIVED")
    if (sha256(candidate_path.read_bytes()).hexdigest() != _CANDIDATE_SHA
            or sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA):
        raise ValueError("BSA365_SOURCE_BINDING_MISMATCH_SOURCE_OR_CANDIDATE_CHANGED_DURING_PROOF")
    return {
        **hits[0], "sourceSha256": _SOURCE_SHA, "candidateSha256": _CANDIDATE_SHA,
        "sourcePageIndex": prompt["sourcePageIndex"], "sourcePassageSha256": prompt["sourcePassageSha256"],
        "sourcePhysicsPremisesSha256": prompt["sourcePhysicsPremisesSha256"],
        "localeMeanings": meanings, "derivedMeaning": derived,
        "exactModels": {"kinematics": kinematics, "conversion": conversion},
        "academicTaskAccepted": False, "completeAcademicProofGatesStillOpen": 90,
        "newProviderCalls": 0, "publicationAuthorized": False,
    }
