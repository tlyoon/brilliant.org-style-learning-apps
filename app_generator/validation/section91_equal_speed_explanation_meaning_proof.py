"""Original Serway and exact mechanics proof of MCQ06 explanation equivalence."""
from __future__ import annotations

from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path
import re

from app_generator.runtime.v3_selected_textbook_scientific_provenance import _source_activity_anchors
from app_generator.validation.full_semantic_proof_queue import LANGS, SHA, plan_full_semantic_proofs
from app_generator.validation.section91_equal_speed_false_options_proof import _ACTIVITY, _PROMPT, _locale_digests
from app_generator.validation.section91_formal_physics import _CANDIDATE_SHA, _SOURCE_SHA, _digest, _source_axioms
from app_generator.validation.source_passages import _normalized, extract_pages

_POSITION = 6
_KIND = "TRILINGUAL_MEANING_EQUIVALENCE"
_SURFACE = "explanation"
_PREMISES = (
    "linear momentum is a vector",
    "defined to be the product of the mass and velocity",
    "kinetic energy can transform",
)
# Scope these grammars to the entire frozen explanation. The captures
# identify the claims that must agree across locales and with the derivation.
_GRAMMARS = {
    "en": (
        r"This question addresses two fundamental aspects of Section 9\.1: momentum provides a quantitative "
        r"distinction between heavy and light objects traveling at the (?:(?P<equal_speed>same)|different) speed "
        r"\(the bowling ball versus tennis ball example in the text\), and momentum is strictly a "
        r"(?:(?P<momentum_vector>vector)|scalar) quantity\. Students who treat momentum as a scalar like kinetic "
        r"energy (?:(?P<scalar_treatment_is_error>miss)|understand) the essential requirement that momentum carries "
        r"the spatial direction of (?:(?P<velocity_direction>velocity)|force)\."
    ),
    "ms": (
        r"Soalan ini menangani dua aspek asas dalam Seksyen 9\.1: momentum memberikan perbezaan kuantitatif "
        r"antara objek berat dan ringan yang bergerak pada laju yang (?:(?P<equal_speed>sama)|berbeza) "
        r"\(contoh bola boling berbanding bola tenis dalam teks\), dan momentum ialah kuantiti "
        r"(?:(?P<momentum_vector>vektor)|skalar) sepenuhnya\. Murid yang menganggap momentum sebagai skalar "
        r"seperti tenaga kinetik (?:(?P<scalar_treatment_is_error>terlepas pandang)|memahami) syarat penting "
        r"bahawa momentum membawa arah ruang bagi (?:(?P<velocity_direction>halaju)|daya)\."
    ),
    "zh": (
        r"此问题探讨了第9\.1节的两个基本方面：动量在定量上区分了以(?:(?P<equal_speed>相同)|不同)速率运动的重物与轻物"
        r"（正如教材中所举的保龄球与网球的例子），并且动量严格是一个(?:(?P<momentum_vector>矢量)|标量)。"
        r"将动量误认为像动能一样的标量的学生，往往会(?:(?P<scalar_treatment_is_error>忽略)|理解)动量具有"
        r"(?:(?P<velocity_direction>速度)|力)的空间方向这一本质要求。"
    ),
}
_BALL_PAIR = re.compile(r"\b(?:bowling balls?\b.{0,250}\btennis balls?|tennis balls?\b.{0,250}\bbowling balls?)\b")


def _parse_meanings(explanation: object) -> dict:
    if not isinstance(explanation, dict) or set(explanation) != set(LANGS):
        raise ValueError("BSA343_COMPLETE_EQUAL_SPEED_EXPLANATION_LOCALES_REQUIRED")
    meanings = {}
    for locale, grammar in _GRAMMARS.items():
        value = explanation[locale]
        match = re.fullmatch(grammar, value) if isinstance(value, str) else None
        if match is None:
            raise ValueError("BSA343_UNSUPPORTED_COMPLETE_EQUAL_SPEED_EXPLANATION")
        meanings[locale] = {claim: text is not None for claim, text in match.groupdict().items()}
    return meanings


def _motion(mass: F, velocity: tuple[F, F]) -> tuple[tuple[F, F], F]:
    return (mass * velocity[0], mass * velocity[1]), mass * sum(v * v for v in velocity) / 2


def _comparison(heavy: F, light: F, north: F, east: F) -> dict:
    # The truck points along one orthogonal axis and the car along the other.
    # The component pair can be rotated without altering either speed.
    truck_velocity, car_velocity = (-east, north), (north, east)
    speed_sq = north * north + east * east
    truck_p, truck_k = _motion(heavy, truck_velocity)
    car_p, car_k = _motion(light, car_velocity)
    turn_p, turn_k = _motion(heavy, car_velocity)
    reverse_p, reverse_k = _motion(heavy, (east, -north))
    heavy_p_sq = sum(p * p for p in truck_p)
    light_p_sq = sum(p * p for p in car_p)
    if (not heavy > light > 0 or speed_sq <= 0
            or not heavy_p_sq == heavy * heavy * speed_sq > light_p_sq == light * light * speed_sq > 0
            or truck_p == car_p or sum(a * b for a, b in zip(truck_p, car_p, strict=True)) != 0
            or truck_p != tuple(heavy * v for v in truck_velocity)
            or car_p != tuple(light * v for v in car_velocity)):
        raise ValueError("BSA343_EQUAL_SPEED_MASS_ORDER_AND_VELOCITY_DIRECTION_NOT_DERIVED")
    if (turn_p != tuple(heavy * v for v in car_velocity) or reverse_p != tuple(-p for p in truck_p)
            or turn_p == truck_p or reverse_p == truck_p
            or not turn_k == reverse_k == truck_k == heavy * speed_sq / 2
            or not truck_k > car_k == light * speed_sq / 2 > 0):
        raise ValueError("BSA343_VECTOR_SCALAR_DIRECTION_CONTROLS_NOT_DERIVED")
    return {
        "masses": [str(heavy), str(light)], "commonSpeedSquared": str(speed_sq),
        "velocities": [list(map(str, truck_velocity)), list(map(str, car_velocity))],
        "momenta": [list(map(str, truck_p)), list(map(str, car_p))],
        "momentumMagnitudesSquared": [str(heavy_p_sq), str(light_p_sq)],
        "kineticEnergies": [str(truck_k), str(car_k)],
        "turnedTruckMomentum": list(map(str, turn_p)), "reversedTruckMomentum": list(map(str, reverse_p)),
        "turnedTruckEnergy": str(turn_k), "reversedTruckEnergy": str(reverse_k),
    }


def _derive_meaning() -> tuple[dict, list[dict]]:
    # p=m*v gives |p|^2=m^2*s^2 and the direction of v when m>0.
    # K=m*(v dot v)/2 is a scalar invariant under a change of heading
    # that preserves speed, while p changes direction.
    models = [_comparison(F(8), F(2), F(3), F(0)), _comparison(F(7, 2), F(1, 3), F(3, 4), F(1))]
    return {
        "equal_speed": all(F(m["momentumMagnitudesSquared"][0]) > F(m["momentumMagnitudesSquared"][1]) for m in models),
        "momentum_vector": all(m["momenta"][0] != m["turnedTruckMomentum"] for m in models),
        "scalar_treatment_is_error": all(m["momenta"][0] != m["reversedTruckMomentum"]
                                         and m["kineticEnergies"][0] == m["reversedTruckEnergy"] for m in models),
        "velocity_direction": all(tuple(map(F, m["momenta"][0])) ==
                                  tuple(F(m["masses"][0]) * F(v) for v in m["velocities"][0]) for m in models),
    }, models


def _ball_example_location(pages: tuple[str, ...]) -> tuple[int, str]:
    hits = []
    for index, page in enumerate(pages, 1):
        match = _BALL_PAIR.search(_normalized(page))
        if match is not None and "\ufffd" not in match[0]:
            hits.append((index, sha256(match[0].encode("utf8")).hexdigest()))
    if len(hits) != 1:
        raise ValueError("BSA343_ORIGINAL_BALL_COMPARISON_LOCATION_REQUIRED")
    return hits[0]


def independently_prove_equal_speed_explanation_meaning(*, source_pdf: Path, candidate_path: Path) -> dict:
    if any(path.is_symlink() or not path.is_file() for path in (source_pdf, candidate_path)):
        raise ValueError("BSA343_SOURCE_BINDING_MISMATCH_EXACT_SERWAY_AND_V20_REQUIRED")
    raw = candidate_path.read_bytes()
    if sha256(raw).hexdigest() != _CANDIDATE_SHA or sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA:
        raise ValueError("BSA343_SOURCE_BINDING_MISMATCH_EXACT_SERWAY_AND_V20_REQUIRED")
    package = json.loads(raw)
    activities = package["activities"]
    if len(activities) != 18:
        raise ValueError("BSA343_FROZEN_SIXTH_ACTIVITY_REQUIRED")
    activity = activities[_POSITION - 1]
    if activity["id"] != _ACTIVITY or activity["type"] != "mcq" or activity["answerKey"]["correct"] != "opt-a":
        raise ValueError("BSA343_FROZEN_SIXTH_ACTIVITY_REQUIRED")
    prompt_digests = _locale_digests(activity["prompt"], _PROMPT)
    explanation = activity.get(_SURFACE)
    meanings = _parse_meanings(explanation)
    derived, models = _derive_meaning()
    if not all(derived.values()) or any(meaning != derived for meaning in meanings.values()):
        raise ValueError("BSA343_EXPLANATION_DISAGREES_WITH_EQUAL_SPEED_PHYSICS")

    axioms = _source_axioms(source_pdf, _SOURCE_SHA)
    if any(axioms.get(premise, 0) < 1 for premise in _PREMISES):
        raise ValueError("BSA343_ORIGINAL_VECTOR_AND_ENERGY_PREMISES_REQUIRED")
    pages = extract_pages(source_pdf)
    anchor, = _source_activity_anchors(pages=pages, activities=[activity])
    page = anchor.get("physicalPage")
    if (anchor.get("activityId") != _ACTIVITY or anchor.get("uniquePagePassageLocated") is not True
            or type(page) is not int or not 1 <= page <= len(pages)
            or not SHA.fullmatch(str(anchor.get("passageSha256")))):
        raise ValueError("BSA343_ORIGINAL_EQUAL_SPEED_SOURCE_ANCHOR_REQUIRED")
    example_page, example_sha = _ball_example_location(pages)
    if (sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA
            or sha256(candidate_path.read_bytes()).hexdigest() != _CANDIDATE_SHA):
        raise ValueError("BSA343_SOURCE_BINDING_MISMATCH_SOURCE_OR_CANDIDATE_CHANGED_DURING_PROOF")

    queue = plan_full_semantic_proofs(package=package, source_sha256=_SOURCE_SHA)
    hits = [task for task in queue["tasks"] if task["activityId"] == _ACTIVITY
            and task["kind"] == _KIND and task["surfacePath"] == _SURFACE]
    if queue["taskCount"] != 429 or len(hits) != 1 or hits[0]["surfaceSha256"] != _digest(explanation):
        raise ValueError("BSA343_CANONICAL_EQUAL_SPEED_EXPLANATION_MEANING_TASK_NOT_REDERIVED")
    return {
        **hits[0], "sourceSha256": _SOURCE_SHA, "candidateSha256": _CANDIDATE_SHA,
        "sourcePageIndex": page, "sourcePassageSha256": anchor["passageSha256"],
        "sourcePhysicsPremisesSha256": _digest({premise: axioms[premise] for premise in _PREMISES}),
        "ballExamplePageIndex": example_page, "ballExampleSha256": example_sha,
        "promptLocaleSha256": prompt_digests, "localeMeanings": meanings,
        "derivedMeaning": derived, "exactVectorModels": models,
        "academicTaskAccepted": False, "completeAcademicProofGatesStillOpen": 90,
        "newProviderCalls": 0, "publicationAuthorized": False,
    }
