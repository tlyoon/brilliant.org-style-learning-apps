"""Original Serway proof of the complete MCQ07 explanation in EN/MS/ZH."""
from __future__ import annotations

from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path
import re

from app_generator.validation.full_semantic_proof_queue import LANGS, SHA, plan_full_semantic_proofs
from app_generator.validation.section91_equal_energy_explanation_proof import (
    _ACTIVITY, _equal_energy_order_theorem, independently_prove_equal_energy_explanation,
)
from app_generator.validation.section91_formal_physics import _CANDIDATE_SHA, _SOURCE_SHA, _digest

_POSITION = 7
_KIND = "TRILINGUAL_MEANING_EQUIVALENCE"
_SURFACE = "explanation"
# Match the complete candidate explanations. Captures mark the physical
# assertions in context, including the subjects and comparison direction.
_GRAMMARS = {
    "en": (
        r"Although both linear momentum and kinetic energy involve mass and speed, they scale differently\. "
        r"Kinetic energy is a (?:(?P<energy_scalar>scalar)|vector) proportional to the "
        r"(?:(?P<energy_quadratic>square of speed)|speed), whereas linear momentum is a "
        r"(?:(?P<momentum_vector>vector)|scalar) (?:(?P<momentum_linear>directly proportional to speed)|"
        r"proportional to the square of speed)\. For a heavy object and a light object to possess the same kinetic "
        r"energy, the (?:(?P<lighter_faster>lighter)|heavier) object must move faster, but its speed advantage is "
        r"(?:(?P<mass_advantage>not large enough)|large enough) to overcome the heavy object's mass advantage "
        r"in the product mv\. Consequently, at equal kinetic energies, the (?:(?P<heavier_greater>more)|less) "
        r"massive body always carries greater linear momentum\."
    ),
    "ms": (
        r"Walaupun kedua-dua momentum linear dan tenaga kinetik melibatkan jisim dan laju, kedua-duanya "
        r"berskala secara berbeza\. Tenaga kinetik ialah (?:(?P<energy_scalar>skalar)|vektor) yang berkadar "
        r"terus dengan (?:(?P<energy_quadratic>kuasa dua laju)|laju), manakala momentum linear ialah "
        r"(?:(?P<momentum_vector>vektor)|skalar) yang berkadar terus dengan "
        r"(?:(?P<momentum_linear>laju)|kuasa dua laju)\. Supaya objek berat dan objek ringan mempunyai tenaga "
        r"kinetik yang sama, objek yang lebih (?:(?P<lighter_faster>ringan)|berat) mesti bergerak lebih pantas, "
        r"tetapi kelebihan lajunya (?:(?P<mass_advantage>tidak cukup)|cukup) besar untuk mengatasi kelebihan "
        r"jisim objek berat dalam hasil darab mv\. Akibatnya, pada tenaga kinetik yang sama, jasad yang "
        r"(?:(?P<heavier_greater>lebih berjisim)|kurang berjisim) sentiasa membawa momentum linear yang lebih besar\."
    ),
    "zh": (
        r"虽然线动量和动能都涉及质量和速率，但它们的标度关系不同。动能是与"
        r"(?:(?P<energy_quadratic>速率平方)|速率)成正比的(?:(?P<energy_scalar>标量)|矢量)，而线动量是与"
        r"(?:(?P<momentum_linear>速率直接)|速率平方)成正比的(?:(?P<momentum_vector>矢量)|标量)。为了使重物体和"
        r"轻物体具有相同的动能，(?:(?P<lighter_faster>轻)|重)物体必须以更高的速率运动，但在乘积 mv 中，"
        r"其速率优势(?:(?P<mass_advantage>不足以)|足以)抵消重物体的质量优势。因此，在动能相等时，质量"
        r"(?:(?P<heavier_greater>更大)|更小)的物体总是具有更大的线动量。"
    ),
}


def _parse_meanings(explanation: object) -> dict:
    if not isinstance(explanation, dict) or set(explanation) != set(LANGS):
        raise ValueError("BSA346_COMPLETE_EQUAL_ENERGY_EXPLANATION_LOCALES_REQUIRED")
    meanings = {}
    for locale, grammar in _GRAMMARS.items():
        value = explanation[locale]
        match = re.fullmatch(grammar, value) if isinstance(value, str) else None
        if match is None:
            raise ValueError("BSA346_UNSUPPORTED_COMPLETE_EQUAL_ENERGY_EXPLANATION")
        meanings[locale] = {claim: text is not None for claim, text in match.groupdict().items()}
    return meanings


def _motion(mass: F, velocity: tuple[F, F]) -> tuple[tuple[F, F], F]:
    return (mass * velocity[0], mass * velocity[1]), mass * sum(v * v for v in velocity) / 2


def _derive_meaning() -> tuple[dict, dict]:
    # For arbitrary m>0, eliminating speed from |p|=m|v| and K=m|v|²/2
    # gives |v|²=2K/m and |p|²=2mK. For equal K>0 the squared speed
    # decreases with mass while squared momentum magnitude increases.
    models = []
    for heavy, light, energy in ((F(8), F(2), F(4)), (F(7, 3), F(2, 5), F(11, 13))):
        heavy_v2, light_v2 = 2 * energy / heavy, 2 * energy / light
        heavy_p2, light_p2 = heavy**2 * heavy_v2, light**2 * light_v2
        if (not light_v2 > heavy_v2 > 0
                or not _equal_energy_order_theorem(heavy, light, energy)
                or heavy_p2 - light_p2 != 2 * energy * (heavy - light)
                or not heavy_p2 > light_p2 > 0):
            raise ValueError("BSA346_EQUAL_ENERGY_MASS_AND_SPEED_ORDERS_NOT_DERIVED")
        models.append({
            "masses": [str(heavy), str(light)], "commonKineticEnergy": str(energy),
            "squaredSpeeds": [str(heavy_v2), str(light_v2)],
            "squaredMomentumMagnitudes": [str(heavy_p2), str(light_p2)],
        })

    mass = F(3, 2)
    velocity = (F(3, 5), F(4, 5))
    momentum, energy = _motion(mass, velocity)
    reversed_p, reversed_energy = _motion(mass, tuple(-v for v in velocity))
    doubled_p, doubled_energy = _motion(mass, tuple(2 * v for v in velocity))
    if (momentum != tuple(mass * v for v in velocity) or energy != mass / 2
            or reversed_p != tuple(-p for p in momentum) or reversed_p == momentum
            or reversed_energy != energy or doubled_p != tuple(2 * p for p in momentum)
            or doubled_energy != 4 * energy):
        raise ValueError("BSA346_VECTOR_AND_ENERGY_SPEED_SCALING_NOT_DERIVED")

    # The question compares moving vehicles. At zero energy both magnitudes
    # vanish, and unequal energies can reverse the equal-energy ordering.
    heavy_rest = _motion(F(8), (F(0), F(0)))
    light_rest = _motion(F(2), (F(0), F(0)))
    slow_p, slow_k = _motion(F(8), (F(1, 2), F(0)))
    fast_p, fast_k = _motion(F(2), (F(3), F(0)))
    if not (heavy_rest == light_rest == ((0, 0), 0) and 0 < slow_k < fast_k and 0 < slow_p[0] < fast_p[0]):
        raise ValueError("BSA346_POSITIVE_EQUAL_ENERGY_SCOPE_NOT_DERIVED")
    return {
        "energy_scalar": reversed_energy == energy,
        "energy_quadratic": doubled_energy == 4 * energy,
        "momentum_vector": reversed_p == tuple(-p for p in momentum) and reversed_p != momentum,
        "momentum_linear": doubled_p == tuple(2 * p for p in momentum),
        "lighter_faster": all(F(case["squaredSpeeds"][1]) > F(case["squaredSpeeds"][0]) for case in models),
        "mass_advantage": all(F(case["squaredMomentumMagnitudes"][0]) > F(case["squaredMomentumMagnitudes"][1])
                              for case in models),
        "heavier_greater": all(_equal_energy_order_theorem(*map(F, case["masses"]), F(case["commonKineticEnergy"]))
                              for case in models),
    }, {
        "equalPositiveEnergy": models,
        "fixedMassScaling": {"mass": str(mass), "velocity": list(map(str, velocity)),
                             "momenta": [list(map(str, p)) for p in (momentum, reversed_p, doubled_p)],
                             "energies": list(map(str, (energy, reversed_energy, doubled_energy)))},
        "stationaryMomentumMagnitudes": [str(abs(heavy_rest[0][0])), str(abs(light_rest[0][0]))],
        "unequalEnergy": {"energies": [str(slow_k), str(fast_k)],
                          "momentumMagnitudes": [str(abs(slow_p[0])), str(abs(fast_p[0]))]},
    }


def independently_prove_equal_energy_explanation_meaning(*, source_pdf: Path, candidate_path: Path) -> dict:
    if any(path.is_symlink() or not path.is_file() for path in (source_pdf, candidate_path)):
        raise ValueError("BSA346_SOURCE_BINDING_MISMATCH_EXACT_SERWAY_AND_V20_REQUIRED")
    raw = candidate_path.read_bytes()
    if sha256(raw).hexdigest() != _CANDIDATE_SHA or sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA:
        raise ValueError("BSA346_SOURCE_BINDING_MISMATCH_EXACT_SERWAY_AND_V20_REQUIRED")
    package = json.loads(raw)
    activity = package["activities"][_POSITION - 1]
    explanation = activity[_SURFACE]
    meanings = _parse_meanings(explanation)
    derived, models = _derive_meaning()
    if not all(derived.values()) or any(meaning != derived for meaning in meanings.values()):
        raise ValueError("BSA346_EXPLANATION_MEANING_DISAGREES_WITH_EQUAL_ENERGY_PHYSICS")

    # Rerun the existing A34 proof on the original PDF. The source location,
    # positive-energy premise and magnitude comparison come from that proof.
    science = independently_prove_equal_energy_explanation(source_pdf=source_pdf, candidate_path=candidate_path)
    if (sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA
            or sha256(candidate_path.read_bytes()).hexdigest() != _CANDIDATE_SHA):
        raise ValueError("BSA346_SOURCE_BINDING_MISMATCH_SOURCE_OR_CANDIDATE_CHANGED_DURING_PROOF")
    queue = plan_full_semantic_proofs(package=package, source_sha256=_SOURCE_SHA)
    hits = [task for task in queue["tasks"] if task["activityId"] == _ACTIVITY
            and task["kind"] == _KIND and task["surfacePath"] == _SURFACE]
    if (queue["taskCount"] != 429 or len(hits) != 1 or hits[0]["surfaceSha256"] != _digest(explanation)
            or hits[0]["surfaceSha256"] != science["surfaceSha256"] or hits[0]["taskId"] == science["taskId"]
            or not SHA.fullmatch(science["sourcePassageSha256"])):
        raise ValueError("BSA346_CANONICAL_EQUAL_ENERGY_EXPLANATION_MEANING_TASK_NOT_REDERIVED")
    return {
        **hits[0], "sourceSha256": _SOURCE_SHA, "candidateSha256": _CANDIDATE_SHA,
        "sourcePageIndex": science["sourcePageIndex"], "sourcePassageSha256": science["sourcePassageSha256"],
        "independentScienceWitnessSha256": science["witnessSha256"],
        "localeMeanings": meanings, "derivedMeaning": derived, "exactVectorModels": models,
        "academicTaskAccepted": False, "completeAcademicProofGatesStillOpen": 90,
        "newProviderCalls": 0, "publicationAuthorized": False,
    }
