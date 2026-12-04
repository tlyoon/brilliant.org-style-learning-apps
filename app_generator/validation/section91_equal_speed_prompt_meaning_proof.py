"""Original Serway proof of the complete MCQ06 question across three locales."""
from __future__ import annotations

from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path
import re

from app_generator.runtime.v3_selected_textbook_scientific_provenance import _source_activity_anchors
from app_generator.validation.full_semantic_proof_queue import LANGS, SHA, plan_full_semantic_proofs
from app_generator.validation.section91_equal_speed_false_options_proof import _ACTIVITY
from app_generator.validation.section91_equal_speed_option_meaning_proof import _PREMISES, _momentum
from app_generator.validation.section91_formal_physics import _CANDIDATE_SHA, _SOURCE_SHA, _digest, _source_axioms
from app_generator.validation.source_passages import extract_pages

_POSITION = 6
_KIND = "TRILINGUAL_MEANING_EQUIVALENCE"
_SURFACE = "prompt"
_GRAMMARS = {
    "en": (
        r"A loaded cargo truck with a (?P<truck_mass>large|small) mass and a compact passenger car "
        r"with a (?P<car_mass>small|large) mass travel on a test track at the "
        r"(?P<speed_relation>exact same|different) (?P<speed_behavior>constant|varying) speed\. "
        r"The truck travels due (?P<truck_heading>North|East), while the car travels due "
        r"(?P<car_heading>East|North)\. Which statement correctly compares their "
        r"(?P<quantity>linear momenta|linear momentum magnitudes|kinetic energies)\?"
    ),
    "ms": (
        r"Sebuah lori kargo muatan penuh dengan jisim (?P<truck_mass>besar|kecil) dan sebuah kereta "
        r"penumpang kompak dengan jisim (?P<car_mass>kecil|besar) bergerak di atas litar ujian pada "
        r"laju (?P<speed_behavior>malar|berubah) yang (?P<speed_relation>sama|berbeza)\. Lori tersebut "
        r"bergerak tepat ke (?P<truck_heading>Utara|Timur), manakala kereta tersebut bergerak tepat ke "
        r"(?P<car_heading>Timur|Utara)\. Pernyataan manakah yang membandingkan "
        r"(?P<quantity>momentum linear|magnitud momentum linear|tenaga kinetik) mereka dengan betul\?"
    ),
    "zh": (
        r"一辆具有(?P<truck_mass>大|小)质量的重载货车和一辆具有(?P<car_mass>小|大)质量的紧凑型轿车"
        r"在测试跑道上以(?P<speed_relation>完全相同|不同)的(?P<speed_behavior>恒定|变化)速率行驶。"
        r"货车正向(?P<truck_heading>北|东)行驶，而轿车正向(?P<car_heading>东|北)行驶。"
        r"关于它们的(?P<quantity>线动量|线动量大小|动能)，下列哪项比较是正确的？"
    ),
}
_MASS = {"large": "large", "small": "small", "besar": "large", "kecil": "small", "大": "large", "小": "small"}
_HEADING = {"North": "north", "East": "east", "Utara": "north", "Timur": "east", "北": "north", "东": "east"}
_EQUAL_SPEED = {"exact same", "sama", "完全相同"}
_CONSTANT_SPEED = {"constant", "malar", "恒定"}
_QUANTITY = {
    "linear momenta": "linearMomentumVectors", "momentum linear": "linearMomentumVectors", "线动量": "linearMomentumVectors",
    "linear momentum magnitudes": "momentumMagnitudes", "magnitud momentum linear": "momentumMagnitudes", "线动量大小": "momentumMagnitudes",
    "kinetic energies": "kineticEnergies", "tenaga kinetik": "kineticEnergies", "动能": "kineticEnergies",
}
_QUESTION = {
    "truckMass": "large", "carMass": "small", "equalSpeed": True, "constantSpeed": True,
    "truckHeading": "north", "carHeading": "east", "asksForComparisonOf": "linearMomentumVectors",
}
_NORTH, _EAST = (0, 1), (1, 0)


def _parse_questions(prompt: object) -> dict:
    if not isinstance(prompt, dict) or set(prompt) != set(LANGS):
        raise ValueError("BSA345_COMPLETE_EQUAL_SPEED_PROMPT_LOCALES_REQUIRED")
    questions = {}
    for locale, grammar in _GRAMMARS.items():
        sentence = prompt[locale]
        match = re.fullmatch(grammar, sentence) if isinstance(sentence, str) else None
        if match is None:
            raise ValueError("BSA345_UNSUPPORTED_COMPLETE_EQUAL_SPEED_PROMPT_MEANING")
        questions[locale] = {
            "truckMass": _MASS[match["truck_mass"]], "carMass": _MASS[match["car_mass"]],
            "equalSpeed": match["speed_relation"] in _EQUAL_SPEED,
            "constantSpeed": match["speed_behavior"] in _CONSTANT_SPEED,
            "truckHeading": _HEADING[match["truck_heading"]], "carHeading": _HEADING[match["car_heading"]],
            "asksForComparisonOf": _QUANTITY[match["quantity"]],
        }
    return questions


def _model(truck_mass: F, car_mass: F, truck_speed: F, car_speed: F, car_heading: tuple[int, int]) -> dict:
    if min(truck_mass, car_mass, truck_speed, car_speed) <= 0:
        raise ValueError("BSA345_POSITIVE_MASS_AND_SPEED_REQUIRED")
    truck = _momentum(truck_mass, truck_speed, _NORTH)
    car = _momentum(car_mass, car_speed, car_heading)
    p2 = tuple(sum(component**2 for component in p) for p in (truck, car))
    dot = sum(a * b for a, b in zip(truck, car, strict=True))
    # Along either cardinal heading, p has a single positive component, mv.
    # Its other component is zero and its squared norm is (mv)^2.
    if (truck != (0, truck_mass * truck_speed)
            or car != tuple(car_mass * car_speed * axis for axis in car_heading)
            or p2 != ((truck_mass * truck_speed)**2, (car_mass * car_speed)**2)):
        raise ValueError("BSA345_MASS_TIMES_VELOCITY_NOT_DERIVED")
    return {
        "masses": [str(truck_mass), str(car_mass)], "speeds": [str(truck_speed), str(car_speed)],
        "momentaEastNorth": [list(map(str, truck)), list(map(str, car))],
        "squaredMagnitudes": list(map(str, p2)), "dotProduct": str(dot), "vectorsEqual": truck == car,
    }


def _derive_comparison() -> dict:
    heavy, light, speed = F(19, 4), F(3, 2), F(7, 5)
    cases = [_model(F(8), F(2), F(3), F(3), _EAST), _model(heavy, light, speed, speed, _EAST)]
    # For any common positive speed, |p_truck|/|p_car| = m_truck/m_car.
    # Perpendicular nonzero momenta are unequal even when their norms match.
    for case in cases:
        truck_mass, car_mass = map(F, case["masses"])
        truck_p2, car_p2 = map(F, case["squaredMagnitudes"])
        if (case["speeds"][0] != case["speeds"][1] or not truck_mass > car_mass > 0
                or not truck_p2 > car_p2 > 0 or truck_p2 * car_mass**2 != car_p2 * truck_mass**2
                or case["dotProduct"] != "0" or case["vectorsEqual"]):
            raise ValueError("BSA345_EQUAL_SPEED_VECTOR_COMPARISON_NOT_DERIVED")
    same_mass = _model(heavy, heavy, speed, speed, _EAST)
    same_mass_aligned = _model(heavy, heavy, speed, speed, _NORTH)
    # A light car can match the truck's momentum magnitude at a higher
    # speed. The common-speed premise is essential to the mass ordering.
    unequal_speed = _model(heavy, light, speed, heavy * speed / light, _EAST)
    for case in (same_mass, unequal_speed):
        first, second = case["squaredMagnitudes"]
        if first != second or case["dotProduct"] != "0" or case["vectorsEqual"]:
            raise ValueError("BSA345_EQUAL_MAGNITUDE_DIRECTION_CONTROL_NOT_DERIVED")
    if not same_mass_aligned["vectorsEqual"] or F(same_mass_aligned["dotProduct"]) <= 0:
        raise ValueError("BSA345_SAME_HEADING_CONTROL_NOT_DERIVED")
    return {
        "equalSpeedUnequalMass": cases, "equalMassPerpendicular": same_mass,
        "equalMassSameHeading": same_mass_aligned, "unequalSpeedEqualMagnitude": unequal_speed,
    }


def independently_prove_equal_speed_prompt_meaning(*, source_pdf: Path, candidate_path: Path) -> dict:
    if any(path.is_symlink() or not path.is_file() for path in (source_pdf, candidate_path)):
        raise ValueError("BSA345_SOURCE_BINDING_MISMATCH_EXACT_SERWAY_AND_V20_REQUIRED")
    raw = candidate_path.read_bytes()
    if sha256(raw).hexdigest() != _CANDIDATE_SHA or sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA:
        raise ValueError("BSA345_SOURCE_BINDING_MISMATCH_EXACT_SERWAY_AND_V20_REQUIRED")
    package = json.loads(raw)
    activities = package["activities"]
    if len(activities) != 18:
        raise ValueError("BSA345_FROZEN_SIXTH_ACTIVITY_REQUIRED")
    activity = activities[_POSITION - 1]
    if activity["id"] != _ACTIVITY or activity["type"] != "mcq":
        raise ValueError("BSA345_FROZEN_SIXTH_ACTIVITY_REQUIRED")
    prompt = activity.get(_SURFACE)
    questions = _parse_questions(prompt)
    if any(question != _QUESTION for question in questions.values()):
        raise ValueError("BSA345_PROMPT_MEANING_DISAGREES_WITH_EQUAL_SPEED_VECTOR_QUESTION")

    axioms = _source_axioms(source_pdf, _SOURCE_SHA)
    if any(axioms.get(premise, 0) < 1 for premise in _PREMISES):
        raise ValueError("BSA345_ORIGINAL_VECTOR_AND_MASS_VELOCITY_PREMISES_REQUIRED")
    models = _derive_comparison()
    pages = extract_pages(source_pdf)
    anchor, = _source_activity_anchors(pages=pages, activities=[activity])
    page = anchor.get("physicalPage")
    if (anchor.get("activityId") != _ACTIVITY or anchor.get("uniquePagePassageLocated") is not True
            or type(page) is not int or not 1 <= page <= len(pages)
            or not SHA.fullmatch(str(anchor.get("passageSha256")))):
        raise ValueError("BSA345_ORIGINAL_EQUAL_SPEED_SOURCE_ANCHOR_REQUIRED")

    queue = plan_full_semantic_proofs(package=package, source_sha256=_SOURCE_SHA)
    hits = [task for task in queue["tasks"] if task["activityId"] == _ACTIVITY
            and task["kind"] == _KIND and task["surfacePath"] == _SURFACE]
    if queue["taskCount"] != 429 or len(hits) != 1 or hits[0]["surfaceSha256"] != _digest(prompt):
        raise ValueError("BSA345_CANONICAL_EQUAL_SPEED_PROMPT_MEANING_TASK_NOT_REDERIVED")
    if (sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA
            or sha256(candidate_path.read_bytes()).hexdigest() != _CANDIDATE_SHA):
        raise ValueError("BSA345_SOURCE_BINDING_MISMATCH_SOURCE_OR_CANDIDATE_CHANGED_DURING_PROOF")
    return {
        **hits[0], "sourceSha256": _SOURCE_SHA, "candidateSha256": _CANDIDATE_SHA,
        "sourcePageIndex": page, "sourcePassageSha256": anchor["passageSha256"],
        "sourcePhysicsPremisesSha256": _digest({premise: axioms[premise] for premise in _PREMISES}),
        "localeQuestions": questions, "exactVectorModels": models,
        "academicTaskAccepted": False, "completeAcademicProofGatesStillOpen": 90,
        "newProviderCalls": 0, "publicationAuthorized": False,
    }
