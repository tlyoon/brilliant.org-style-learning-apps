"""Source-bound equivalence of the complete Interactive 06 explanation."""
from __future__ import annotations

from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import re

from app_generator.validation.full_semantic_proof_queue import plan_full_semantic_proofs
from app_generator.validation.section91_formal_physics import _CANDIDATE_SHA, _SOURCE_SHA, _digest
from app_generator.validation.section91_signed_momentum_ranking_explanation_proof import (
    _ACTIVITY,
    _POSITION,
    independently_prove_signed_momentum_ranking_explanation,
)

_KIND = "TRILINGUAL_MEANING_EQUIVALENCE"
_SURFACE = "explanation"
_FORMULA = r"p = (?P<radical>sqrt|square)\((?P<factor>2|1) m K\)"
_GRAMMARS = {
    "en": (
        r"Ranking linear momentum requires considering both mass dependence and (?P<axis_role>vector sign|vector magnitude)[.] "
        r"Because kinetic energy depends on (?P<energy_law>speed squared|speed) while momentum depends "
        r"(?P<momentum_law>linearly on velocity|linearly on speed), (?P<condition>equal kinetic energy|equal speed) "
        r"means the heavier body possesses (?P<magnitude>greater momentum magnitude|smaller momentum magnitude) "
        rf"\({_FORMULA}\)[.] Furthermore, linear momentum is a (?P<vector>signed vector|scalar) quantity along the coordinate axis[.] "
        r"A glider heading in the negative x-direction has a (?P<component>negative|positive) momentum component, "
        r"placing it (?P<order>below|above) any body with positive momentum (?P<scope>regardless of magnitude|only at equal magnitude)[.]"
    ),
    "ms": (
        r"Menyusun momentum linear memerlukan pertimbangan kedua-dua kebergantungan jisim dan "
        r"(?P<axis_role>tanda vektor|magnitud vektor)[.] Kerana tenaga kinetik bergantung pada "
        r"(?P<energy_law>laju kuasa dua|laju) manakala momentum bergantung secara "
        r"(?P<momentum_law>linear pada halaju|linear pada laju), (?P<condition>tenaga kinetik yang sama|laju yang sama) "
        r"bermakna jasad yang lebih berat memiliki (?P<magnitude>magnitud momentum yang lebih besar|magnitud momentum yang lebih kecil) "
        rf"\({_FORMULA}\)[.] Tambahan pula, momentum linear ialah kuantiti (?P<vector>vektor bertanda|skalar) sepanjang paksi koordinat[.] "
        r"Peluncur yang menuju ke arah paksi-x negatif mempunyai komponen momentum (?P<component>negatif|positif), "
        r"meletakkannya di (?P<order>bawah|atas) mana-mana jasad dengan momentum positif "
        r"(?P<scope>tanpa mengira magnitud|hanya apabila magnitud sama)[.]"
    ),
    "zh": (
        r"对线动量排序需要同时考虑质量关系与(?P<axis_role>矢量方向|矢量大小)。"
        r"由于动能与(?P<energy_law>速率的平方|速率)成正比，而动量与(?P<momentum_law>速度|速率)成线性关系，"
        r"在(?P<condition>动能相同|速率相同)时，质量较大的物体具有(?P<magnitude>更大的动量大小|更小的动量大小)"
        rf"（{_FORMULA}）。此外，线动量是沿坐标轴(?P<vector>带有正负号的矢量|标量)。"
        r"朝负 x 方向运动的滑块具有(?P<component>负|正)分量，因此"
        r"(?P<scope>无论其动量绝对大小如何|仅在动量绝对大小相同时)，排序都(?P<order>低于|高于)任何具有正动量的滑块。"
    ),
}


def _interpret(surface: object) -> dict:
    if not isinstance(surface, dict) or surface.keys() != _GRAMMARS.keys():
        raise ValueError("BSA369_COMPLETE_RANKING_EXPLANATION_LOCALES_REQUIRED")
    meanings = {}
    for locale, grammar in _GRAMMARS.items():
        text = surface[locale]
        match = re.fullmatch(grammar, text) if isinstance(text, str) else None
        if match is None:
            raise ValueError("BSA369_UNSUPPORTED_COMPLETE_RANKING_EXPLANATION")
        # The final clause in each language resolves direction to the sign of
        # the x-component. The square-root formula qualifies magnitude only.
        meanings[locale] = {
            "rankUsesMassAndDirection": match["axis_role"] in {"vector sign", "tanda vektor", "矢量方向"},
            "energyScalesWithSpeedSquared": match["energy_law"] in {"speed squared", "laju kuasa dua", "速率的平方"},
            "momentumLinearInVelocity": match["momentum_law"] in {"linearly on velocity", "linear pada halaju", "速度"},
            "comparisonAtEqualEnergy": match["condition"] in {"equal kinetic energy", "tenaga kinetik yang sama", "动能相同"},
            "heavierHasGreaterMagnitude": match["magnitude"] in {
                "greater momentum magnitude", "magnitud momentum yang lebih besar", "更大的动量大小",
            },
            "magnitudeFormula": [match["radical"], int(match["factor"]), "m", "K"],
            "vectorHasSignedAxisComponent": match["vector"] in {"signed vector", "vektor bertanda", "带有正负号的矢量"},
            "negativeDirectionYieldsNegativeComponent": match["component"] in {"negative", "negatif", "负"},
            "negativeComponentRanksBelowEveryPositive": match["order"] in {"below", "bawah", "低于"},
            "signedOrderIndependentOfOpposedMagnitudes": match["scope"] in {
                "regardless of magnitude", "tanpa mengira magnitud", "无论其动量绝对大小如何",
            },
        }
    return meanings


def _motion(mass: Fraction, velocity: Fraction) -> tuple[Fraction, Fraction]:
    return mass * velocity, mass * velocity**2 / 2


def _derive_meaning(physics: dict) -> tuple[dict, dict]:
    # Eliminating v from p_x = mv and K = mv²/2 gives p_x² = 2mK.
    # For common positive K, the nonnegative root grows with mass.
    # The sign of v supplies the sign of p_x because mass is positive.
    models = physics["models"]
    order = physics["signedOrder"]
    if len(models) != 2 or len(order) != 3 or len(set(order)) != 3:
        raise ValueError("BSA369_TWO_SIGNED_RANKING_MODELS_REQUIRED")
    reverse_above_forward_in_magnitude = set()
    for model in models:
        masses = tuple(Fraction(model["massByItem"][item]) for item in order)
        velocities = tuple(Fraction(model["xVelocityByItem"][item]) for item in order)
        motions = tuple(_motion(mass, speed) for mass, speed in zip(masses, velocities, strict=True))
        momenta, energies = zip(*motions, strict=True)
        energy = Fraction(model["commonKineticEnergy"])
        if (min(masses) <= 0 or masses[0] <= masses[1] or energy <= 0 or energies != (energy,) * 3
                or not momenta[0] > momenta[1] > 0 > momenta[2] or model["signedOrder"] != order
                or momenta != tuple(Fraction(model["xMomentumByItem"][item]) for item in order)
                or any(p**2 != 2 * mass * energy for p, mass in zip(momenta, masses, strict=True))):
            raise ValueError("BSA369_SIGNED_COMPONENT_OR_MAGNITUDE_NOT_DERIVED")
        reverse_above_forward_in_magnitude.add(sum(abs(momenta[2]) > p for p in momenta[:2]))
    if reverse_above_forward_in_magnitude != {1, 2}:
        raise ValueError("BSA369_MAGNITUDE_ORDER_COUNTERMODELS_REQUIRED")

    # At fixed mass, doubling speed multiplies K by four. Reversing direction
    # only negates momentum. Positive common K is implicit in moving gliders.
    base = _motion(Fraction(3), Fraction(2, 3))
    scaled = _motion(Fraction(3), Fraction(4, 3))
    reversed_motion = _motion(Fraction(3), Fraction(-2, 3))
    rest = _motion(Fraction(3), Fraction(0))
    heavy_slow = _motion(Fraction(4), Fraction(1, 4))
    light_fast = _motion(Fraction(1), Fraction(2))
    if (scaled != (2 * base[0], 4 * base[1]) or reversed_motion != (-base[0], base[1])
            or rest != (0, 0) or heavy_slow[0] >= light_fast[0] or heavy_slow[1] >= light_fast[1]):
        raise ValueError("BSA369_SPEED_SCALING_OR_EQUAL_ENERGY_SCOPE_NOT_DERIVED")
    return {
        "rankUsesMassAndDirection": True,
        "energyScalesWithSpeedSquared": True,
        "momentumLinearInVelocity": True,
        "comparisonAtEqualEnergy": True,
        "heavierHasGreaterMagnitude": True,
        "magnitudeFormula": ["sqrt", 2, "m", "K"],
        "vectorHasSignedAxisComponent": True,
        "negativeDirectionYieldsNegativeComponent": True,
        "negativeComponentRanksBelowEveryPositive": True,
        "signedOrderIndependentOfOpposedMagnitudes": True,
    }, {
        name: {"xMomentum": str(momentum), "kineticEnergy": str(energy)}
        for name, (momentum, energy) in (
            ("base", base), ("doubleSpeed", scaled), ("reverse", reversed_motion), ("rest", rest),
            ("heavySlow", heavy_slow), ("lightFast", light_fast),
        )
    }


def independently_prove_signed_momentum_ranking_explanation_meaning(
    *, source_pdf: Path, candidate_path: Path,
) -> dict:
    if candidate_path.is_symlink() or not candidate_path.is_file():
        raise ValueError("BSA369_SOURCE_BINDING_MISMATCH_EXACT_V20_REQUIRED")
    raw = candidate_path.read_bytes()
    if sha256(raw).hexdigest() != _CANDIDATE_SHA:
        raise ValueError("BSA369_SOURCE_BINDING_MISMATCH_EXACT_V20_REQUIRED")
    package = json.loads(raw)
    source = independently_prove_signed_momentum_ranking_explanation(source_pdf=source_pdf, candidate_path=candidate_path)
    activity = package["activities"][_POSITION - 1]
    surface = activity[_SURFACE]
    meanings = _interpret(surface)
    physics = source["physics"]
    derived, controls = _derive_meaning(physics)
    if any(meaning != derived for meaning in meanings.values()):
        raise ValueError("BSA369_EXPLANATION_MEANING_DISAGREES_WITH_SERWAY_PHYSICS")

    queue = plan_full_semantic_proofs(package=package, source_sha256=_SOURCE_SHA)
    hits = [row for row in queue["tasks"] if row["activityId"] == _ACTIVITY
            and row["kind"] == _KIND and row["surfacePath"] == _SURFACE]
    if (queue["taskCount"] != 429 or len(hits) != 1 or hits[0]["surfaceSha256"] != _digest(surface)
            or hits[0]["surfaceSha256"] != source["surfaceSha256"]
            or hits[0]["activitySha256"] != source["activitySha256"] or hits[0]["taskId"] == source["taskId"]):
        raise ValueError("BSA369_CANONICAL_RANKING_EXPLANATION_TASK_NOT_REDERIVED")
    if (sha256(candidate_path.read_bytes()).hexdigest() != _CANDIDATE_SHA
            or sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA):
        raise ValueError("BSA369_SOURCE_BINDING_MISMATCH_SOURCE_OR_CANDIDATE_CHANGED_DURING_PROOF")

    proof = {
        **hits[0], "sourceSha256": _SOURCE_SHA, "candidateSha256": _CANDIDATE_SHA,
        "sourcePageIndex": source["sourcePageIndex"], "sourcePassageSha256": source["sourcePassageSha256"],
        "sourcePhysicsPremisesSha256": source["sourcePhysicsPremisesSha256"],
        "localeMeanings": meanings, "derivedMeaning": derived,
        "exactModels": {"signedComponentRanking": physics, "controls": controls},
        "academicTaskAccepted": False, "completeAcademicProofGatesStillOpen": 90,
        "newProviderCalls": 0, "publicationAuthorized": False,
    }
    return {**proof, "witnessSha256": _digest(proof)}
