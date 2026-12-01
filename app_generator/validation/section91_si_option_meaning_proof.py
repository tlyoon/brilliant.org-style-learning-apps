"""Exact-source trilingual meaning proof for the complete MCQ02 correct option."""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import re

from app_generator.runtime.v3_selected_textbook_scientific_provenance import _source_activity_anchors
from app_generator.validation.full_semantic_proof_queue import LANGS, SHA, plan_full_semantic_proofs
from app_generator.validation.section91_formal_physics import _CANDIDATE_SHA, _SOURCE_SHA, _digest, _source_axioms
from app_generator.validation.section91_si_explanation_meaning_proof import _PREMISES, _derive_meaning, _exponents
from app_generator.validation.section91_si_unit_false_options_proof import _ACTIVITY, _PROMPT
from app_generator.validation.source_passages import extract_pages

_POSITION = 2
_KIND = "TRILINGUAL_MEANING_EQUIVALENCE"
_SURFACE = "answerKey/options/0/label"
_UNIT = r"(?P<unit>kg · [ms]/[ms])"
_DIMENSION = r"(?P<dimension>[MLT]+/[MLT]+)"
_GRAMMARS = {
    "en": (
        rf"Unit of {_UNIT}, dimensions {_DIMENSION}, and requiring "
        r"(?:(?P<both>both magnitude and direction)|magnitude alone|direction alone) "
        r"(?:(?P<because>because)|although) it is a (?P<type>vector|scalar)\."
    ),
    "ms": (
        rf"Unit {_UNIT}, dimensi {_DIMENSION}, dan memerlukan "
        r"(?:(?P<both>kedua-dua magnitud dan arah)|magnitud sahaja|arah sahaja) "
        r"(?:(?P<because>kerana)|walaupun) ia adalah (?P<type>vektor|skalar)\."
    ),
    "zh": (
        rf"单位为 {_UNIT}，量纲为 {_DIMENSION}，且(?:(?P<because>因为)|虽然)它是(?P<type>矢量|标量)"
        r"而需要(?:(?P<both>同时指定大小和方向)|仅指定大小|仅指定方向)。"
    ),
}


def _parse_meanings(labels: object) -> dict:
    if not isinstance(labels, dict) or set(labels) != set(LANGS):
        raise ValueError("BSA333_COMPLETE_SI_OPTION_LOCALES_REQUIRED")
    meanings = {}
    for lang, grammar in _GRAMMARS.items():
        label = labels[lang]
        match = re.fullmatch(grammar, label) if isinstance(label, str) else None
        if match is None:
            raise ValueError("BSA333_UNSUPPORTED_COMPLETE_SI_OPTION_MEANING")
        meanings[lang] = {
            "siUnitExponents": _exponents(match["unit"], ("kg", "m", "s"), unit=True),
            "dimensionExponents": _exponents(match["dimension"], ("M", "L", "T")),
            "isVector": match["type"] in {"vector", "vektor", "矢量"},
            "requiresMagnitudeAndDirection": match["both"] is not None,
            "vectorExplainsWhyBothAreRequired": match["because"] is not None,
        }
    return meanings


def independently_prove_si_option_meaning(*, source_pdf: Path, candidate_path: Path) -> dict:
    if any(path.is_symlink() or not path.is_file() for path in (source_pdf, candidate_path)):
        raise ValueError("BSA333_EXACT_SERWAY_AND_V20_REQUIRED")
    raw = candidate_path.read_bytes()
    if sha256(raw).hexdigest() != _CANDIDATE_SHA or sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA:
        raise ValueError("BSA333_EXACT_SERWAY_AND_V20_REQUIRED")
    package = json.loads(raw)
    activities = package["activities"]
    if len(activities) != 18:
        raise ValueError("BSA333_FROZEN_SECOND_ACTIVITY_REQUIRED")
    activity = activities[_POSITION - 1]
    if activity["id"] != _ACTIVITY or activity["type"] != "mcq" or activity["prompt"] != _PROMPT:
        raise ValueError("BSA333_FROZEN_MOVING_PARTICLE_PROMPT_REQUIRED")
    key = activity["answerKey"]
    options = key["options"]
    if key["correct"] != "opt-a" or [option["id"] for option in options] != ["opt-a", "opt-b", "opt-c", "opt-d"]:
        raise ValueError("BSA333_FROZEN_CORRECT_SI_OPTION_REQUIRED")
    labels = options[0]["label"]
    meanings = _parse_meanings(labels)

    axioms = _source_axioms(source_pdf, _SOURCE_SHA)
    if any(axioms.get(premise, 0) < 1 for premise in _PREMISES):
        raise ValueError("BSA333_ORIGINAL_SI_VECTOR_PREMISES_REQUIRED")
    # In each model reversing v changes p at the same magnitude. Increasing
    # positive m changes the magnitude at the same heading. Both properties
    # are necessary to specify the nonzero momentum in the question.
    derived, models = _derive_meaning()
    is_vector = derived["scalarTimesVectorIsVector"]
    both = derived["hasMagnitudeAndDirection"]
    expected = {
        "siUnitExponents": derived["siUnits"]["momentum"],
        "dimensionExponents": derived["dimensions"]["momentum"],
        "isVector": is_vector,
        "requiresMagnitudeAndDirection": both,
        "vectorExplainsWhyBothAreRequired": is_vector and both,
    }
    if any(meaning != expected for meaning in meanings.values()):
        raise ValueError("BSA333_OPTION_MEANING_DISAGREES_WITH_SOURCE_SI_VECTOR_LAW")
    anchor, = _source_activity_anchors(pages=extract_pages(source_pdf), activities=[activity])
    if (anchor.get("activityId") != _ACTIVITY or anchor.get("uniquePagePassageLocated") is not True
            or type(anchor.get("physicalPage")) is not int or not 1 <= anchor["physicalPage"] <= 3
            or not SHA.fullmatch(str(anchor.get("passageSha256")))):
        raise ValueError("BSA333_ORIGINAL_SI_OPTION_SOURCE_ANCHOR_REQUIRED")
    if (sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA
            or sha256(candidate_path.read_bytes()).hexdigest() != _CANDIDATE_SHA):
        raise ValueError("BSA333_SOURCE_OR_CANDIDATE_CHANGED_DURING_PROOF")

    queue = plan_full_semantic_proofs(package=package, source_sha256=_SOURCE_SHA)
    hits = [task for task in queue["tasks"] if task["activityId"] == _ACTIVITY
            and task["kind"] == _KIND and task["surfacePath"] == _SURFACE]
    if queue["taskCount"] != 429 or len(hits) != 1 or hits[0]["surfaceSha256"] != _digest(labels):
        raise ValueError("BSA333_CANONICAL_SI_OPTION_MEANING_TASK_NOT_REDERIVED")
    return {
        **hits[0], "sourceSha256": _SOURCE_SHA, "candidateSha256": _CANDIDATE_SHA,
        "sourcePageIndex": anchor["physicalPage"], "sourcePassageSha256": anchor["passageSha256"],
        "sourcePhysicsPremisesSha256": _digest({premise: axioms[premise] for premise in _PREMISES}),
        "localeMeanings": meanings, "exactVectorModels": models, "academicTaskAccepted": False,
        "completeAcademicProofGatesStillOpen": 90, "newProviderCalls": 0, "publicationAuthorized": False,
    }
