"""Source-bound equivalence of the complete Interactive 07 explanation."""
from __future__ import annotations

from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import re

from app_generator.validation.full_semantic_proof_queue import plan_full_semantic_proofs
from app_generator.validation.section91_formal_physics import _CANDIDATE_SHA, _SOURCE_SHA, _digest
from app_generator.validation.section91_momentum_magnitude_ranking_explanation_proof import (
    _ACTIVITY,
    _POSITION,
    independently_prove_momentum_magnitude_ranking_explanation,
)
from app_generator.validation.section91_momentum_magnitude_ranking_prompt_meaning_proof import (
    _derive_order,
    _interpret_items,
    _interpret_prompt,
)

_KIND = "TRILINGUAL_MEANING_EQUIVALENCE"
_SURFACE = "explanation"
_MAGNITUDE_RANKING_ANSWER_LOGIC_ISOLATION = "MALAY_SERUPA_DOES_NOT_ESTABLISH_EXACT_EQUAL_KINETIC_ENERGY"
_ENERGY = r"K = (?P<coefficient>0[.]5|1) m v\^(?P<power>1|2)"
_MOMENTUM = r"p = (?P<momentum>m v|v / m)"
_ROOT = r"p = (?P<radical>sqrt|square)\((?P<factor>1|2)m(?P<parameter>K|v)\)"
_GRAMMARS = {
    "en": (
        r"It is a common (?P<misconception>misconception|conclusion) that equal kinetic energy implies equal momentum[.] "
        rf"While kinetic energy scales with (?P<energy_law>speed squared|speed) \({_ENERGY}\), "
        rf"momentum scales (?P<momentum_law>linearly|quadratically) with speed \({_MOMENTUM}\)[.] "
        r"When (?P<condition>kinetic energy|speed) is held constant, the lighter object moves (?P<speed>faster|slower), "
        r"but this higher speed (?P<compensation>does not fully compensate|fully compensates) for the smaller mass "
        rf"in momentum: {_ROOT} demonstrates that the heavier object always has the (?P<rank>greater|smaller) momentum[.]"
    ),
    "ms": (
        r"Merupakan satu (?P<misconception>salah tanggapan lazim|kesimpulan lazim) bahawa tenaga kinetik yang sama "
        r"membayangkan momentum yang sama[.] Walaupun tenaga kinetik berskala dengan "
        rf"(?P<energy_law>kuasa dua laju|laju) \({_ENERGY}\), momentum berskala secara "
        rf"(?P<momentum_law>linear|kuadratik) dengan laju \({_MOMENTUM}\)[.] "
        r"Apabila (?P<condition>tenaga kinetik|laju) dimalarkan, objek yang lebih ringan bergerak "
        r"(?P<speed>lebih pantas|lebih perlahan), namun kelajuan yang lebih tinggi ini "
        r"(?P<compensation>tidak mengimbangi sepenuhnya|mengimbangi sepenuhnya) jisim yang lebih kecil dalam momentum: "
        rf"{_ROOT} menunjukkan bahawa objek yang lebih berat sentiasa mempunyai momentum yang (?P<rank>lebih besar|lebih kecil)[.]"
    ),
    "zh": (
        r"一个常见的(?P<misconception>误解|结论)是认为动能相等就意味着动量相等。虽然动能与"
        rf"(?P<energy_law>速率的平方|速率)成正比（{_ENERGY}），但动量仅与速率成"
        rf"(?P<momentum_law>线性|二次)正比（{_MOMENTUM}）。当(?P<condition>动能|速率)恒定时，"
        r"较轻的物体运动得(?P<speed>更快|更慢)，但这种更高的速率(?P<compensation>不足以|足以)在动量中完全"
        rf"补偿较小的质量：关系式 {_ROOT} 表明较重的物体始终具有(?P<rank>更大的|更小的)动量。"
    ),
}


def _interpret_explanation(surface: object) -> dict:
    if not isinstance(surface, dict) or surface.keys() != _GRAMMARS.keys():
        raise ValueError("BSA372_COMPLETE_MAGNITUDE_RANKING_EXPLANATION_LOCALES_REQUIRED")
    meanings = {}
    for locale, grammar in _GRAMMARS.items():
        sentence = surface[locale]
        match = re.fullmatch(grammar, sentence) if isinstance(sentence, str) else None
        if match is None:
            raise ValueError("BSA372_UNSUPPORTED_COMPLETE_MAGNITUDE_RANKING_EXPLANATION")
        # The prompt explicitly ranks magnitudes. Here v denotes speed, so the
        # linear law and the nonnegative root refer to |p| in every locale.
        meanings[locale] = {
            "equalEnergyImpliesEqualMagnitude": match["misconception"] in {"conclusion", "kesimpulan lazim", "结论"},
            "energyScalesWithSpeedSquared": match["energy_law"] in {"speed squared", "kuasa dua laju", "速率的平方"},
            "kineticEnergyCoefficient": str(Fraction(match["coefficient"])),
            "kineticEnergySpeedExponent": int(match["power"]),
            "momentumMagnitudeLinearInSpeed": match["momentum_law"] in {"linearly", "linear", "线性"},
            "momentumMagnitudeFormula": match["momentum"],
            "holdsKineticEnergyFixed": match["condition"] in {"kinetic energy", "tenaga kinetik", "动能"},
            "lighterMovesFaster": match["speed"] in {"faster", "lebih pantas", "更快"},
            "higherSpeedFullyCompensatesForLowerMass": match["compensation"] in {
                "fully compensates", "mengimbangi sepenuhnya", "足以",
            },
            "magnitudeRootFormula": [match["radical"], int(match["factor"]), "m", match["parameter"]],
            "heavierHasGreaterMagnitude": match["rank"] in {"greater", "lebih besar", "更大的"},
        }
    return meanings


def _derive_meaning(*, physics: dict, item_meanings: dict) -> tuple[dict, dict]:
    order, exact_models = _derive_order(item_meanings=item_meanings, physics=physics)
    ratios = []
    for model in physics["models"]:
        mass = model["massByItem"]
        speed_squared = model["speedSquaredByItem"]
        momentum_squared = model["momentumMagnitudeSquaredByItem"]
        comparisons = []
        for heavier, lighter in zip(order, order[1:]):
            lighter_mass_ratio = Fraction(mass[lighter]) / Fraction(mass[heavier])
            speed_ratio_squared = Fraction(speed_squared[lighter]) / Fraction(speed_squared[heavier])
            magnitude_ratio_squared = Fraction(momentum_squared[lighter]) / Fraction(momentum_squared[heavier])
            # The increase in speed only offsets one power of the mass ratio
            # in squared momentum. Strict comparisons use common K > 0.
            if not (speed_ratio_squared == 1 / lighter_mass_ratio > 1
                    and magnitude_ratio_squared == lighter_mass_ratio**2 * speed_ratio_squared == lighter_mass_ratio < 1):
                raise ValueError("BSA372_SPEED_GAIN_AND_MASS_LOSS_NOT_DERIVED")
            comparisons.append({
                "heavierItem": heavier, "lighterItem": lighter,
                "lighterToHeavierMassRatio": str(lighter_mass_ratio),
                "lighterToHeavierSpeedRatioSquared": str(speed_ratio_squared),
                "lighterToHeavierMagnitudeRatioSquared": str(magnitude_ratio_squared),
            })
        ratios.append(comparisons)

    mass, speed = Fraction(3), Fraction(2, 3)
    # A fixed-mass control distinguishes the two powers and the signed law.
    motions = {name: (mass * velocity, mass * velocity**2 / 2) for name, velocity in (
        ("base", speed), ("doubleSpeed", 2 * speed), ("reverse", -speed), ("rest", Fraction(0)),
    )}
    momentum, energy = motions["base"]
    if (motions["doubleSpeed"] != (2 * momentum, 4 * energy)
            or motions["reverse"] != (-momentum, energy) or motions["rest"] != (0, 0)):
        raise ValueError("BSA372_SPEED_SCALING_OR_MAGNITUDE_SCOPE_NOT_DERIVED")

    # From K = mv²/2 and |p| = mv, eliminating v gives |p|² = 2mK.
    return {
        "equalEnergyImpliesEqualMagnitude": False, "energyScalesWithSpeedSquared": True,
        "kineticEnergyCoefficient": "1/2", "kineticEnergySpeedExponent": 2,
        "momentumMagnitudeLinearInSpeed": True, "momentumMagnitudeFormula": "m v",
        "holdsKineticEnergyFixed": True, "lighterMovesFaster": True,
        "higherSpeedFullyCompensatesForLowerMass": False, "magnitudeRootFormula": ["sqrt", 2, "m", "K"],
        "heavierHasGreaterMagnitude": True,
    }, {
        **exact_models, "adjacentMassComparisons": ratios,
        "fixedMassMotions": {
            name: {"xMomentum": str(p_x), "kineticEnergy": str(k)} for name, (p_x, k) in motions.items()
        },
    }


def independently_prove_momentum_magnitude_ranking_explanation_meaning(
    *, source_pdf: Path, candidate_path: Path,
) -> dict:
    if candidate_path.is_symlink() or not candidate_path.is_file():
        raise ValueError("BSA372_SOURCE_BINDING_MISMATCH_EXACT_V20_REQUIRED")
    raw = candidate_path.read_bytes()
    if sha256(raw).hexdigest() != _CANDIDATE_SHA:
        raise ValueError("BSA372_SOURCE_BINDING_MISMATCH_EXACT_V20_REQUIRED")
    package = json.loads(raw)
    activity = package["activities"][_POSITION - 1]
    surface = activity[_SURFACE]
    meanings = _interpret_explanation(surface)
    for context in _interpret_prompt(activity["prompt"]).values():
        if (context["rankingQuantity"] != "momentumMagnitude" or not context["exactlyEqualKineticEnergy"]
                or not context["strictlyPositiveKineticEnergy"] or not context["distinctMasses"]):
            raise ValueError("BSA372_POSITIVE_COMMON_ENERGY_AND_MAGNITUDE_CONTEXT_REQUIRED")
    source = independently_prove_momentum_magnitude_ranking_explanation(source_pdf=source_pdf, candidate_path=candidate_path)
    derived, exact_models = _derive_meaning(
        physics=source["physics"], item_meanings=_interpret_items(activity["interaction"]["items"]),
    )
    if any(meaning != derived for meaning in meanings.values()):
        raise ValueError("BSA372_EXPLANATION_MEANING_DISAGREES_WITH_SERWAY_MAGNITUDE_RANKING")

    queue = plan_full_semantic_proofs(package=package, source_sha256=_SOURCE_SHA)
    hits = [row for row in queue["tasks"] if row["activityId"] == _ACTIVITY
            and row["kind"] == _KIND and row["surfacePath"] == _SURFACE]
    if (queue["taskCount"] != 429 or len(hits) != 1 or hits[0]["surfaceSha256"] != _digest(surface)
            or hits[0]["surfaceSha256"] != source["surfaceSha256"]
            or hits[0]["activitySha256"] != source["activitySha256"] or hits[0]["taskId"] == source["taskId"]):
        raise ValueError("BSA372_CANONICAL_MAGNITUDE_RANKING_EXPLANATION_TASK_NOT_REDERIVED")
    if (sha256(candidate_path.read_bytes()).hexdigest() != _CANDIDATE_SHA
            or sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA):
        raise ValueError("BSA372_SOURCE_BINDING_MISMATCH_SOURCE_OR_CANDIDATE_CHANGED_DURING_PROOF")

    proof = {
        **hits[0], "sourceSha256": _SOURCE_SHA, "candidateSha256": _CANDIDATE_SHA,
        "sourcePageIndex": source["sourcePageIndex"], "sourcePassageSha256": source["sourcePassageSha256"],
        "sourcePhysicsPremisesSha256": source["sourcePhysicsPremisesSha256"],
        "localeMeanings": meanings, "derivedMeaning": derived, "exactModels": exact_models,
        "academicTaskAccepted": False, "completeAcademicProofGatesStillOpen": 90,
        "newProviderCalls": 0, "publicationAuthorized": False,
    }
    return {**proof, "witnessSha256": _digest(proof)}
