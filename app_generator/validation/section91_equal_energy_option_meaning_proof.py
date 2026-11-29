"""Reprove the complete MCQ07 correct option in English, Malay and Chinese."""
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
from app_generator.validation.section91_equal_energy_false_options_proof import _OPTIONS_ORDER
from app_generator.validation.section91_formal_physics import _CANDIDATE_SHA, _SOURCE_SHA, _digest

_POSITION = 7
_OPTION = "opt-transport-greater"
_KIND = "TRILINGUAL_MEANING_EQUIVALENCE"
_SURFACE = "answerKey/options/0/label"
_GRAMMARS = {
    "en": (
        r"The (?:(?P<transport>heavy cargo transport)|lightweight scout rover) has a "
        r"(?:(?P<greater>greater)|smaller) (?:(?P<magnitude>momentum magnitude)|kinetic energy) "
        r"than the (?:(?P<scout>lightweight scout rover)|heavy cargo transport)\."
    ),
    "ms": (
        r"(?:(?P<transport>Pengangkut kargo yang berat)|Perayau peninjau yang ringan) mempunyai "
        r"(?:(?P<magnitude>magnitud momentum)|tenaga kinetik) yang (?:(?P<greater>lebih besar)|lebih kecil) "
        r"daripada (?:(?P<scout>perayau peninjau yang ringan)|pengangkut kargo yang berat)\."
    ),
    "zh": (
        r"(?:(?P<transport>重型货物运输车)|轻型侦察巡逻车)的(?:(?P<magnitude>动量大小)|动能)"
        r"(?:(?P<greater>大于)|小于)(?:(?P<scout>轻型侦察巡逻车)|重型货物运输车)。"
    ),
}


def _parse_meanings(labels: object) -> dict:
    if not isinstance(labels, dict) or set(labels) != set(LANGS):
        raise ValueError("BSA347_COMPLETE_EQUAL_ENERGY_OPTION_LOCALES_REQUIRED")
    meanings = {}
    for locale, grammar in _GRAMMARS.items():
        label = labels[locale]
        match = re.fullmatch(grammar, label) if isinstance(label, str) else None
        if match is None:
            raise ValueError("BSA347_UNSUPPORTED_COMPLETE_EQUAL_ENERGY_OPTION")
        meanings[locale] = {claim: value is not None for claim, value in match.groupdict().items()}
    return meanings


def _kinematics(mass: F, velocity: F) -> tuple[F, F]:
    """Signed momentum and scalar kinetic energy along the track axis."""
    return mass * velocity, mass * velocity**2 / 2


def _comparison(transport_mass: F, transport_velocity: F, scout_mass: F, scout_velocity: F) -> dict:
    masses = (transport_mass, scout_mass)
    velocities = (transport_velocity, scout_velocity)
    transport_p, transport_k = _kinematics(transport_mass, transport_velocity)
    scout_p, scout_k = _kinematics(scout_mass, scout_velocity)
    momenta = (transport_p, scout_p)
    energies = (transport_k, scout_k)
    squared_magnitudes = tuple(p**2 for p in momenta)
    for mass, velocity, momentum, energy, squared in zip(
        masses, velocities, momenta, energies, squared_magnitudes, strict=True,
    ):
        if momentum != mass * velocity or 2 * energy != mass * velocity**2 or squared != 2 * mass * energy:
            raise ValueError("BSA347_SIGNED_MOMENTUM_AND_SCALAR_ENERGY_NOT_DERIVED")
    return {
        "masses": list(map(str, masses)), "velocitiesAlongTracks": list(map(str, velocities)),
        "signedMomenta": list(map(str, momenta)), "kineticEnergies": list(map(str, energies)),
        "squaredMomentumMagnitudes": list(map(str, squared_magnitudes)),
    }


def _derive_meaning() -> tuple[dict, dict]:
    # Since K=m|v|²/2, |p|²=m²|v|²=2mK. For the same K>0 the
    # difference is 2K times the mass gap, irrespective of travel direction.
    cases = [
        _comparison(F(18), F(-1), F(2), F(3)),
        _comparison(F(25, 3), F(2, 5), F(4, 3), F(1)),
    ]
    for case in cases:
        heavy, light = map(F, case["masses"])
        transport_k, scout_k = map(F, case["kineticEnergies"])
        transport_p2, scout_p2 = map(F, case["squaredMomentumMagnitudes"])
        if (transport_k != scout_k or not _equal_energy_order_theorem(heavy, light, transport_k)
                or transport_p2 - scout_p2 != 2 * transport_k * (heavy - light)
                or not transport_p2 > scout_p2 > 0):
            raise ValueError("BSA347_EQUAL_POSITIVE_ENERGY_MAGNITUDE_ORDER_NOT_DERIVED")

    equal_mass = _comparison(F(2), F(-3), F(2), F(3))
    stationary = _comparison(F(18), F(0), F(2), F(0))
    unequal_energy = _comparison(F(18), F(1, 5), F(2), F(3))
    equal_mass_p2 = equal_mass["squaredMomentumMagnitudes"]
    transport_k, scout_k = map(F, unequal_energy["kineticEnergies"])
    transport_p2, scout_p2 = map(F, unequal_energy["squaredMomentumMagnitudes"])
    direction_case = cases[0]
    signed_transport, signed_scout = map(F, direction_case["signedMomenta"])
    magnitude_order = abs(signed_transport) > abs(signed_scout)
    if (not signed_transport < 0 < signed_scout or not magnitude_order
            or equal_mass_p2[0] != equal_mass_p2[1] or equal_mass["signedMomenta"][0] == equal_mass["signedMomenta"][1]
            or stationary["squaredMomentumMagnitudes"] != ["0", "0"]
            or not (0 < transport_k < scout_k and 0 < transport_p2 < scout_p2)):
        raise ValueError("BSA347_EQUAL_ENERGY_SCOPE_AND_DIRECTION_NOT_DERIVED")
    heavy, light = map(F, direction_case["masses"])
    return {
        "transport": heavy > light, "greater": magnitude_order, "magnitude": signed_transport < signed_scout,
        "scout": light < heavy,
    }, {
        "equalPositiveEnergy": cases, "equalMass": equal_mass, "stationary": stationary,
        "unequalEnergy": unequal_energy,
    }


def independently_prove_equal_energy_option_meaning(*, source_pdf: Path, candidate_path: Path) -> dict:
    if any(path.is_symlink() or not path.is_file() for path in (source_pdf, candidate_path)):
        raise ValueError("BSA347_SOURCE_BINDING_MISMATCH_EXACT_SERWAY_AND_V20_REQUIRED")
    raw = candidate_path.read_bytes()
    if sha256(raw).hexdigest() != _CANDIDATE_SHA or sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA:
        raise ValueError("BSA347_SOURCE_BINDING_MISMATCH_EXACT_SERWAY_AND_V20_REQUIRED")
    package = json.loads(raw)
    activities = package["activities"]
    if len(activities) != 18 or activities[_POSITION - 1]["id"] != _ACTIVITY:
        raise ValueError("BSA347_FROZEN_SEVENTH_ACTIVITY_REQUIRED")
    activity = activities[_POSITION - 1]
    key = activity["answerKey"]
    options = key["options"]
    if (activity["type"] != "mcq" or key["correct"] != _OPTION
            or [option["id"] for option in options] != [_OPTION, *_OPTIONS_ORDER]):
        raise ValueError("BSA347_FROZEN_CORRECT_EQUAL_ENERGY_OPTION_REQUIRED")
    labels = options[0]["label"]
    meanings = _parse_meanings(labels)
    derived, models = _derive_meaning()
    if any(meaning != derived for meaning in meanings.values()):
        raise ValueError("BSA347_OPTION_MEANING_DISAGREES_WITH_EQUAL_ENERGY_PHYSICS")

    # Rerun the established source/prompt proof against the PDF. The A34
    # witness supplies context and provenance for this distinct option claim.
    science = independently_prove_equal_energy_explanation(source_pdf=source_pdf, candidate_path=candidate_path)
    queue = plan_full_semantic_proofs(package=package, source_sha256=_SOURCE_SHA)
    hits = [task for task in queue["tasks"] if task["activityId"] == _ACTIVITY
            and task["kind"] == _KIND and task["surfacePath"] == _SURFACE]
    if (queue["taskCount"] != 429 or len(hits) != 1 or hits[0]["surfaceSha256"] != _digest(labels)
            or not SHA.fullmatch(science["sourcePassageSha256"])):
        raise ValueError("BSA347_CANONICAL_EQUAL_ENERGY_OPTION_MEANING_TASK_NOT_REDERIVED")
    if (sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA
            or sha256(candidate_path.read_bytes()).hexdigest() != _CANDIDATE_SHA):
        raise ValueError("BSA347_SOURCE_BINDING_MISMATCH_SOURCE_OR_CANDIDATE_CHANGED_DURING_PROOF")
    return {
        **hits[0], "optionId": _OPTION, "sourceSha256": _SOURCE_SHA, "candidateSha256": _CANDIDATE_SHA,
        "sourcePageIndex": science["sourcePageIndex"], "sourcePassageSha256": science["sourcePassageSha256"],
        "independentScienceWitnessSha256": science["witnessSha256"],
        "localeMeanings": meanings, "derivedMeaning": derived, "exactTrackModels": models,
        "academicTaskAccepted": False, "completeAcademicProofGatesStillOpen": 90,
        "newProviderCalls": 0, "publicationAuthorized": False,
    }
