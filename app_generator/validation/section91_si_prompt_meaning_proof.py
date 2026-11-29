"""Exact-source equivalence proof for the complete MCQ02 question in EN/MS/ZH."""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import re

from app_generator.runtime.v3_selected_textbook_scientific_provenance import _source_activity_anchors
from app_generator.validation.full_semantic_proof_queue import LANGS, SHA, plan_full_semantic_proofs
from app_generator.validation.section91_formal_physics import _CANDIDATE_SHA, _SOURCE_SHA, _digest, _source_axioms
from app_generator.validation.section91_si_explanation_meaning_proof import _PREMISES, _derive_meaning
from app_generator.validation.section91_si_unit_false_options_proof import _ACTIVITY
from app_generator.validation.source_passages import extract_pages

_POSITION = 2
_KIND = "TRILINGUAL_MEANING_EQUIVALENCE"
_SURFACE = "prompt"

# Full matches retain the ledger context, a single particle and the referent
# in both sentences. Named groups expose changes to the question's scope and
# what constitutes a correct answer, even when a candidate digest is repinned.
_GRAMMARS = {
    "en": (
        r"A laboratory measurement ledger records the physical properties of a "
        r"(?:(?P<moving>moving)|stationary) particle's linear momentum\. Which entry "
        r"(?:(?P<correct>correctly)|incorrectly) states the (?:(?P<si>SI unit)|CGS unit|unit), "
        r"(?:(?P<dimensions>dimensions)|magnitude), and "
        r"(?:(?P<directional>directional property)|scalar property) of linear momentum\?"
    ),
    "ms": (
        r"Buku lejar pengukuran makmal merekodkan sifat fizikal momentum linear bagi "
        r"suatu zarah yang (?:(?P<moving>bergerak)|pegun)\. Catatan manakah yang menyatakan "
        r"(?:(?P<si>unit SI)|unit CGS|unit), (?:(?P<dimensions>dimensi)|magnitud), dan "
        r"(?:(?P<directional>sifat berarah)|sifat skalar) momentum linear dengan "
        r"(?:(?P<correct>betul)|salah)\?"
    ),
    "zh": (
        r"一份实验室测量记录本记录了(?:(?P<moving>运动)|静止)粒子的线动量物理特性。下列哪一项"
        r"(?:(?P<correct>正确)|错误)陈述了线动量的(?:(?P<si>国际单位制（SI）单位)|CGS单位|单位)、"
        r"(?:(?P<dimensions>量纲)|大小)及(?:(?P<directional>方向属性)|标量属性)？"
    ),
}


def _parse_questions(prompt: object) -> dict:
    if not isinstance(prompt, dict) or set(prompt) != set(LANGS):
        raise ValueError("BSA334_COMPLETE_SI_PROMPT_LOCALES_REQUIRED")
    questions = {}
    for locale, grammar in _GRAMMARS.items():
        sentence = prompt[locale]
        match = re.fullmatch(grammar, sentence) if isinstance(sentence, str) else None
        if match is None:
            raise ValueError("BSA334_UNSUPPORTED_COMPLETE_SI_PROMPT_MEANING")
        questions[locale] = {
            "context": "laboratoryMeasurementLedger",
            "system": "singleParticle",
            "quantity": "linearMomentum",
            "movingParticle": match["moving"] is not None,
            "selectCorrectEntry": match["correct"] is not None,
            "asksForSiUnit": match["si"] is not None,
            "asksForDimensions": match["dimensions"] is not None,
            "asksForDirectionalProperty": match["directional"] is not None,
        }
    return questions


def independently_prove_si_prompt_meaning(*, source_pdf: Path, candidate_path: Path) -> dict:
    if any(path.is_symlink() or not path.is_file() for path in (source_pdf, candidate_path)):
        raise ValueError("BSA334_EXACT_SERWAY_AND_V20_REQUIRED")
    raw = candidate_path.read_bytes()
    if sha256(raw).hexdigest() != _CANDIDATE_SHA or sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA:
        raise ValueError("BSA334_EXACT_SERWAY_AND_V20_REQUIRED")
    package = json.loads(raw)
    activities = package["activities"]
    if len(activities) != 18:
        raise ValueError("BSA334_FROZEN_SECOND_ACTIVITY_REQUIRED")
    activity = activities[_POSITION - 1]
    if activity["id"] != _ACTIVITY or activity["type"] != "mcq":
        raise ValueError("BSA334_FROZEN_SECOND_ACTIVITY_REQUIRED")
    prompt = activity["prompt"]
    questions = _parse_questions(prompt)

    axioms = _source_axioms(source_pdf, _SOURCE_SHA)
    if any(axioms.get(premise, 0) < 1 for premise in _PREMISES):
        raise ValueError("BSA334_ORIGINAL_SI_VECTOR_PREMISES_REQUIRED")
    # Positive mass and nonzero velocity make momentum direction well-defined.
    # The exact controls reverse the direction at fixed magnitude, and change
    # magnitude at fixed heading, without changing the dimensions or SI unit.
    derived, models = _derive_meaning()
    expected = {
        "context": "laboratoryMeasurementLedger", "system": "singleParticle", "quantity": "linearMomentum",
        "movingParticle": True, "selectCorrectEntry": True, "asksForSiUnit": True,
        "asksForDimensions": True, "asksForDirectionalProperty": True,
    }
    if any(question != expected for question in questions.values()):
        raise ValueError("BSA334_PROMPT_MEANING_DISAGREES_WITH_SOURCE_SI_VECTOR_QUESTION")
    anchor, = _source_activity_anchors(pages=extract_pages(source_pdf), activities=[activity])
    if (anchor.get("activityId") != _ACTIVITY or anchor.get("uniquePagePassageLocated") is not True
            or type(anchor.get("physicalPage")) is not int or not 1 <= anchor["physicalPage"] <= 3
            or not SHA.fullmatch(str(anchor.get("passageSha256")))):
        raise ValueError("BSA334_ORIGINAL_SI_PROMPT_SOURCE_ANCHOR_REQUIRED")
    if (sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA
            or sha256(candidate_path.read_bytes()).hexdigest() != _CANDIDATE_SHA):
        raise ValueError("BSA334_SOURCE_OR_CANDIDATE_CHANGED_DURING_PROOF")

    queue = plan_full_semantic_proofs(package=package, source_sha256=_SOURCE_SHA)
    hits = [task for task in queue["tasks"] if task["activityId"] == _ACTIVITY
            and task["kind"] == _KIND and task["surfacePath"] == _SURFACE]
    if queue["taskCount"] != 429 or len(hits) != 1 or hits[0]["surfaceSha256"] != _digest(prompt):
        raise ValueError("BSA334_CANONICAL_SI_PROMPT_MEANING_TASK_NOT_REDERIVED")
    return {
        **hits[0], "sourceSha256": _SOURCE_SHA, "candidateSha256": _CANDIDATE_SHA,
        "sourcePageIndex": anchor["physicalPage"], "sourcePassageSha256": anchor["passageSha256"],
        "sourcePhysicsPremisesSha256": _digest({premise: axioms[premise] for premise in _PREMISES}),
        "localeQuestions": questions,
        "derivedAnswer": {
            "siUnitExponents": derived["siUnits"]["momentum"],
            "dimensionExponents": derived["dimensions"]["momentum"],
            "hasMagnitudeAndDirection": derived["hasMagnitudeAndDirection"],
        },
        "exactVectorModels": models, "academicTaskAccepted": False,
        "completeAcademicProofGatesStillOpen": 90, "newProviderCalls": 0, "publicationAuthorized": False,
    }
