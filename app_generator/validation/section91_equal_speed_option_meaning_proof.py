"""Original Serway proof of the complete MCQ06 correct-answer meaning."""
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
from app_generator.validation.source_passages import extract_pages


_POSITION = 6
_KIND = "TRILINGUAL_MEANING_EQUIVALENCE"
_SURFACE = "answerKey/options/0/label"
_PREMISES = ("linear momentum is a vector", "defined to be the product of the mass and velocity")
_GRAMMARS = {
    "en": (
        r"The (?:(?P<truck>truck)|car) has a (?:(?P<greater>greater)|smaller) "
        r"(?:(?P<magnitude>magnitude of linear momentum)|speed) due to its "
        r"(?:(?P<mass_reason>larger mass)|higher speed), and their linear momenta "
        r"(?:(?P<unequal>cannot)|can) be equal because they point in "
        r"(?:(?P<perpendicular>perpendicular)|parallel) directions\."
    ),
    "ms": (
        r"(?:(?P<truck>Lori)|Kereta) tersebut mempunyai "
        r"(?:(?P<magnitude>magnitud momentum linear)|laju) yang lebih "
        r"(?:(?P<greater>besar)|kecil) disebabkan "
        r"(?:(?P<mass_reason>jisimnya yang lebih besar)|lajunya yang lebih tinggi), "
        r"dan momentum linear mereka (?:(?P<unequal>tidak boleh)|boleh) sama kerana menunjuk "
        r"dalam arah (?:(?P<perpendicular>serenjang)|selari)\."
    ),
    "zh": (
        r"(?:(?P<truck>货车)|轿车)由于(?:(?P<mass_reason>质量较大)|速率较高)而具有"
        r"(?:(?P<greater>更大的)|更小的)(?:(?P<magnitude>线动量大小)|速率)，且由于两者指向"
        r"(?:(?P<perpendicular>正交垂直)|平行)的方向，它们的线动量"
        r"(?:(?P<unequal>不可能)|可能)相等。"
    ),
}


def _parse_meanings(labels: object) -> dict:
    if not isinstance(labels, dict) or set(labels) != set(LANGS):
        raise ValueError("BSA344_COMPLETE_EQUAL_SPEED_OPTION_LOCALES_REQUIRED")
    meanings = {}
    for locale, grammar in _GRAMMARS.items():
        label = labels[locale]
        match = re.fullmatch(grammar, label) if isinstance(label, str) else None
        if match is None:
            raise ValueError("BSA344_UNSUPPORTED_COMPLETE_EQUAL_SPEED_OPTION_MEANING")
        meanings[locale] = {claim: value is not None for claim, value in match.groupdict().items()}
    return meanings


def _momentum(mass: F, speed: F, heading: tuple[int, int]) -> tuple[F, F]:
    east, north = heading
    return mass * speed * east, mass * speed * north


def _comparison(truck_mass: F, car_mass: F, speed: F, *, car_heads_east: bool) -> dict:
    if min(truck_mass, car_mass, speed) <= 0:
        raise ValueError("BSA344_POSITIVE_MASS_AND_SPEED_REQUIRED")
    truck = _momentum(truck_mass, speed, (0, 1))
    car = _momentum(car_mass, speed, (1, 0) if car_heads_east else (0, 1))
    truck_sq, car_sq = (sum(component**2 for component in p) for p in (truck, car))
    dot = sum(a * b for a, b in zip(truck, car, strict=True))
    # For positive masses and speed, the component along each heading is
    # its magnitude. The general gap is (truck_mass - car_mass) * speed.
    magnitude_gap = sum(truck) - sum(car)
    if (truck != (0, truck_mass * speed)
            or car != ((car_mass * speed, 0) if car_heads_east else (0, car_mass * speed))
            or (truck_sq, car_sq) != ((truck_mass * speed)**2, (car_mass * speed)**2)
            or magnitude_gap != (truck_mass - car_mass) * speed):
        raise ValueError("BSA344_EQUAL_SPEED_VECTOR_LAW_NOT_DERIVED")
    return {
        "masses": [str(truck_mass), str(car_mass)], "commonSpeed": str(speed),
        "momentaEastNorth": [list(map(str, truck)), list(map(str, car))],
        "squaredMagnitudes": [str(truck_sq), str(car_sq)], "magnitudeGap": str(magnitude_gap),
        "dotProduct": str(dot), "vectorsEqual": truck == car,
    }


def _derive_meaning() -> tuple[dict, dict]:
    comparisons = [
        _comparison(F(9), F(2), F(4), car_heads_east=True),
        _comparison(F(13, 4), F(5, 6), F(7, 3), car_heads_east=True),
    ]
    heavy, light, speed = F(13, 4), F(5, 6), F(7, 3)
    orthogonal_equal_mass = _comparison(heavy, heavy, speed, car_heads_east=True)
    parallel_unequal_mass = _comparison(heavy, light, speed, car_heads_east=False)
    parallel_equal_mass = _comparison(heavy, heavy, speed, car_heads_east=False)
    # Equal magnitude leaves the orthogonal vectors unequal. Remove both
    # differences and the vectors become equal. A perpendicular pair can
    # only be equal if its common squared norm is zero, ruled out above.
    if (orthogonal_equal_mass["magnitudeGap"] != "0" or orthogonal_equal_mass["dotProduct"] != "0"
            or orthogonal_equal_mass["vectorsEqual"]
            or F(parallel_unequal_mass["magnitudeGap"]) <= 0
            or F(parallel_unequal_mass["dotProduct"]) <= 0 or parallel_unequal_mass["vectorsEqual"]
            or parallel_equal_mass["magnitudeGap"] != "0"
            or F(parallel_equal_mass["dotProduct"]) <= 0 or not parallel_equal_mass["vectorsEqual"]):
        raise ValueError("BSA344_MASS_AND_DIRECTION_CONTROLS_NOT_DERIVED")
    return {
        "truck": all(F(row["masses"][0]) > F(row["masses"][1]) for row in comparisons),
        "greater": all(F(row["magnitudeGap"]) > 0 for row in comparisons),
        "magnitude": all(F(row["squaredMagnitudes"][0]) > F(row["squaredMagnitudes"][1]) > 0
                         for row in comparisons),
        "mass_reason": parallel_unequal_mass["magnitudeGap"] == comparisons[1]["magnitudeGap"],
        "unequal": all(not row["vectorsEqual"] for row in comparisons),
        "perpendicular": all(row["dotProduct"] == "0" for row in comparisons),
    }, {
        "equalSpeedComparisons": comparisons, "orthogonalEqualMass": orthogonal_equal_mass,
        "parallelUnequalMass": parallel_unequal_mass, "parallelEqualMass": parallel_equal_mass,
    }


def independently_prove_equal_speed_option_meaning(*, source_pdf: Path, candidate_path: Path) -> dict:
    if any(path.is_symlink() or not path.is_file() for path in (source_pdf, candidate_path)):
        raise ValueError("BSA344_SOURCE_BINDING_MISMATCH_EXACT_SERWAY_AND_V20_REQUIRED")
    raw = candidate_path.read_bytes()
    if sha256(raw).hexdigest() != _CANDIDATE_SHA or sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA:
        raise ValueError("BSA344_SOURCE_BINDING_MISMATCH_EXACT_SERWAY_AND_V20_REQUIRED")
    package = json.loads(raw)
    activities = package["activities"]
    if len(activities) != 18:
        raise ValueError("BSA344_FROZEN_SIXTH_ACTIVITY_REQUIRED")
    activity = activities[_POSITION - 1]
    if activity["id"] != _ACTIVITY or activity["type"] != "mcq":
        raise ValueError("BSA344_FROZEN_SIXTH_ACTIVITY_REQUIRED")
    prompt_digests = _locale_digests(activity["prompt"], _PROMPT)
    key = activity["answerKey"]
    options = key["options"]
    if key["correct"] != "opt-a" or [option["id"] for option in options] != ["opt-a", "opt-b", "opt-c", "opt-d"]:
        raise ValueError("BSA344_FROZEN_CORRECT_EQUAL_SPEED_OPTION_REQUIRED")
    labels = options[0]["label"]
    meanings = _parse_meanings(labels)
    derived, models = _derive_meaning()
    if not all(derived.values()) or any(meaning != derived for meaning in meanings.values()):
        raise ValueError("BSA344_OPTION_DISAGREES_WITH_EQUAL_SPEED_VECTOR_PHYSICS")

    axioms = _source_axioms(source_pdf, _SOURCE_SHA)
    if any(axioms.get(premise, 0) < 1 for premise in _PREMISES):
        raise ValueError("BSA344_ORIGINAL_VECTOR_AND_MASS_VELOCITY_PREMISES_REQUIRED")
    pages = extract_pages(source_pdf)
    anchor, = _source_activity_anchors(pages=pages, activities=[activity])
    page = anchor.get("physicalPage")
    if (anchor.get("activityId") != _ACTIVITY or anchor.get("uniquePagePassageLocated") is not True
            or type(page) is not int or not 1 <= page <= len(pages)
            or not SHA.fullmatch(str(anchor.get("passageSha256")))):
        raise ValueError("BSA344_ORIGINAL_EQUAL_SPEED_SOURCE_ANCHOR_REQUIRED")

    queue = plan_full_semantic_proofs(package=package, source_sha256=_SOURCE_SHA)
    hits = [task for task in queue["tasks"] if task["activityId"] == _ACTIVITY
            and task["kind"] == _KIND and task["surfacePath"] == _SURFACE]
    if queue["taskCount"] != 429 or len(hits) != 1 or hits[0]["surfaceSha256"] != _digest(labels):
        raise ValueError("BSA344_CANONICAL_EQUAL_SPEED_OPTION_MEANING_TASK_NOT_REDERIVED")
    if (sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA
            or sha256(candidate_path.read_bytes()).hexdigest() != _CANDIDATE_SHA):
        raise ValueError("BSA344_SOURCE_BINDING_MISMATCH_SOURCE_OR_CANDIDATE_CHANGED_DURING_PROOF")
    return {
        **hits[0], "optionId": "opt-a", "sourceSha256": _SOURCE_SHA, "candidateSha256": _CANDIDATE_SHA,
        "sourcePageIndex": page, "sourcePassageSha256": anchor["passageSha256"],
        "sourcePhysicsPremisesSha256": _digest({premise: axioms[premise] for premise in _PREMISES}),
        "promptLocaleSha256": prompt_digests, "localeMeanings": meanings,
        "derivedMeaning": derived, "exactVectorModels": models,
        "academicTaskAccepted": False, "completeAcademicProofGatesStillOpen": 90,
        "newProviderCalls": 0, "publicationAuthorized": False,
    }
