"""Original Serway proof of the full Interactive 02 answer logic in EN/MS/ZH."""
from __future__ import annotations

from fractions import Fraction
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

_SURFACE = "answerLogic"
_DIMENSION = r"M?L/T²?"
_UNIT = r"N|(?:kg·)?m/s²?"
_GRAMMARS = {
    "en": (
        rf"Linear momentum equals mass (?P<product>times|plus) velocity, so its dimensions are "
        rf"(?P<mass_dimension>mass times )?length over time \((?P<momentum_dimension>{_DIMENSION})\) "
        rf"and unit (?P<momentum_unit>{_UNIT})[.] By Newton's second law, net force equals "
        rf"(?P<force_law>dp/dt|p/t), giving dimensions (?P<force_dimension>{_DIMENSION}) "
        rf"and unit (?P<force_unit>{_UNIT})[.] Velocity is (?P<velocity_law>dr/dt|r/t) "
        rf"with dimensions (?P<velocity_dimension>{_DIMENSION}) and unit (?P<velocity_unit>{_UNIT})[.]"
    ),
    "ms": (
        rf"Momentum linear bersamaan jisim (?P<product>darab|tambah) halaju, maka dimensinya ialah "
        rf"(?P<mass_dimension>jisim darab )?panjang per masa \((?P<momentum_dimension>{_DIMENSION})\) "
        rf"dan unit (?P<momentum_unit>{_UNIT})[.] Mengikut hukum Newton kedua, daya padu bersamaan "
        rf"(?P<force_law>dp/dt|p/t), memberikan dimensi (?P<force_dimension>{_DIMENSION}) "
        rf"dan unit (?P<force_unit>{_UNIT})[.] Halaju ialah (?P<velocity_law>dr/dt|r/t) "
        rf"dengan dimensi (?P<velocity_dimension>{_DIMENSION}) dan unit (?P<velocity_unit>{_UNIT})[.]"
    ),
    "zh": (
        rf"线动量等于质量(?P<product>乘以|加上)速度，因此其量纲为(?P<mass_dimension>质量乘以)?长度除以时间"
        rf"（(?P<momentum_dimension>{_DIMENSION})），单位为 (?P<momentum_unit>{_UNIT})。"
        rf"根据牛顿第二定律，合外力等于 (?P<force_law>dp/dt|p/t)，量纲为 "
        rf"(?P<force_dimension>{_DIMENSION})，单位为 (?P<force_unit>{_UNIT})。"
        rf"速度为 (?P<velocity_law>dr/dt|r/t)，量纲为 (?P<velocity_dimension>{_DIMENSION})，"
        rf"单位为 (?P<velocity_unit>{_UNIT})。"
    ),
}


def _interpret(surface: object) -> dict:
    if not isinstance(surface, dict) or surface.keys() != _GRAMMARS.keys():
        raise ValueError("BSA360_COMPLETE_DIMENSION_ANSWER_LOGIC_LOCALES_REQUIRED")
    meanings = {}
    for locale, grammar in _GRAMMARS.items():
        match = re.fullmatch(grammar, surface[locale]) if isinstance(surface[locale], str) else None
        if match is None:
            raise ValueError("BSA360_UNSUPPORTED_COMPLETE_DIMENSION_ANSWER_LOGIC")
        meaning = match.groupdict()
        meaning["product"] = match["product"] in {"times", "darab", "乘以"}
        meaning["mass_dimension"] = bool(match["mass_dimension"])
        meanings[locale] = meaning
    return meanings


def _symbolic_meaning(dimensions: dict) -> dict:
    meaning = {"product": True, "mass_dimension": True, "force_law": "dp/dt", "velocity_law": "dr/dt"}
    for quantity, item in (("momentum", "item-linear-momentum"), ("force", "item-net-force"),
                           ("velocity", "item-velocity")):
        mass, length, time = dimensions[item]
        if mass not in (0, 1) or length != 1 or time not in (-1, -2):
            raise ValueError("BSA360_UNSUPPORTED_BASE_DIMENSIONS")
        squared = "²" if time == -2 else ""
        meaning[f"{quantity}_dimension"] = ("M" if mass else "") + f"L/T{squared}"
        base_unit = ("kg·" if mass else "") + f"m/s{squared}"
        meaning[f"{quantity}_unit"] = "N" if base_unit == "kg·m/s²" else base_unit
    return meaning


def _derivative(coefficients: tuple[Fraction, ...]) -> tuple[Fraction, ...]:
    return tuple(power * coefficient for power, coefficient in enumerate(coefficients) if power)


def _evaluate(coefficients: tuple[Fraction, ...], time: Fraction) -> Fraction:
    result = Fraction(0)
    for coefficient in reversed(coefficients):
        result = result * time + coefficient
    return result


def _check_rates(models: list[dict]) -> list[dict]:
    rates = []
    for model in models:
        position = tuple(map(Fraction, model["positionCoefficients"]))
        mass, time = Fraction(model["mass"]), Fraction(model["time"])
        velocity = _derivative(position)
        momentum = tuple(mass * term for term in velocity)
        # Differentiate p(t) itself, separately from the matching model's m*a(t).
        net_force = _derivative(momentum)
        v, p, force = (_evaluate(coefficients, time) for coefficients in (velocity, momentum, net_force))
        if (mass <= 0 or time <= 0 or v == _evaluate(position, time) / time or force == p / time
                or {"item-velocity": str(v), "item-linear-momentum": str(p), "item-net-force": str(force)}
                != model["evaluated"]):
            raise ValueError("BSA360_DIFFERENTIAL_LAWS_NOT_REDERIVED")
        average = _evaluate(momentum, time + 1) - p  # Elapsed time is one second.
        rates.append({"positionRate": str(v), "momentum": str(p), "momentumRate": str(force),
                      "momentumPerTime": str(p / time), "oneSecondAverageMomentumRate": str(average),
                      "initialMomentum": str(momentum[0]), "initialMomentumRate": str(net_force[0])})
    if (len(rates) != 2
            or not any(row["initialMomentum"] != "0" and row["initialMomentumRate"] == "0" for row in rates)
            or not any(row["momentumRate"] != row["oneSecondAverageMomentumRate"] for row in rates)):
        raise ValueError("BSA360_DIFFERENTIAL_CONTROL_MODELS_MISSING")
    return rates


def independently_prove_dimension_match_answer_logic_meaning(*, source_pdf: Path, candidate_path: Path) -> dict:
    if candidate_path.is_symlink() or not candidate_path.is_file():
        raise ValueError("BSA360_SOURCE_BINDING_MISMATCH_EXACT_V20_REQUIRED")
    raw = candidate_path.read_bytes()
    if sha256(raw).hexdigest() != _CANDIDATE_SHA:
        raise ValueError("BSA360_SOURCE_BINDING_MISMATCH_EXACT_V20_REQUIRED")
    package = json.loads(raw)
    # Reuse the real source extraction, SI scaling and label/placement proof for this same activity.
    matching = independently_prove_dimension_match_prompt_meaning(source_pdf=source_pdf, candidate_path=candidate_path)
    surface = package["activities"][_POSITION - 1][_SURFACE]
    meanings = _interpret(surface)
    derived = _symbolic_meaning(matching["dimensionExponents"])
    rates = _check_rates(matching["exactModels"])
    if any(meaning != derived for meaning in meanings.values()):
        raise ValueError("BSA360_ANSWER_LOGIC_MEANING_DISAGREES_WITH_MOTION_LAWS")

    queue = plan_full_semantic_proofs(package=package, source_sha256=_SOURCE_SHA)
    hits = [task for task in queue["tasks"] if task["activityId"] == _ACTIVITY
            and task["kind"] == _KIND and task["surfacePath"] == _SURFACE]
    if (queue["taskCount"] != 429 or len(hits) != 1 or hits[0]["surfaceSha256"] != _digest(surface)
            or hits[0]["activitySha256"] != matching["activitySha256"]):
        raise ValueError("BSA360_CANONICAL_DIMENSION_ANSWER_LOGIC_TASK_NOT_REDERIVED")
    if (sha256(candidate_path.read_bytes()).hexdigest() != _CANDIDATE_SHA
            or sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA):
        raise ValueError("BSA360_SOURCE_BINDING_MISMATCH_SOURCE_OR_CANDIDATE_CHANGED_DURING_PROOF")
    return {
        **matching, **hits[0], "localeMeanings": meanings, "derivedMeaning": derived,
        "exactModels": {"dimensionalScaling": matching["exactModels"], "differentialControls": rates},
    }
