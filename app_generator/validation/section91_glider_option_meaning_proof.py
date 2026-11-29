"""Original Serway proof of the complete MCQ04 correct-answer label."""
from __future__ import annotations

from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path
import re

from app_generator.runtime.v3_selected_textbook_scientific_provenance import _source_activity_anchors
from app_generator.validation.full_semantic_proof_queue import LANGS, SHA, plan_full_semantic_proofs
from app_generator.validation.section91_formal_physics import _CANDIDATE_SHA, _SOURCE_SHA, _digest, _source_axioms
from app_generator.validation.section91_glider_explanation_meaning_proof import _KIND, _POSITION, _PREMISES, _model
from app_generator.validation.section91_glider_explanation_proof import _ACTIVITY, _PROMPT, _locale_hashes
from app_generator.validation.source_passages import extract_pages

_SURFACE = "answerKey/options/0/label"
_GLIDER_PROMPT_ISOLATION = "MALAY_SIMILARITY_DOES_NOT_ESTABLISH_EQUAL_GLIDER_MASS"
_GRAMMARS = {
    "en": (
        r"The (?:(?P<system_momentum>total)|first glider's) linear momentum is (?:(?P<zero>zero)|non-zero), "
        r"(?:(?P<contrast>whereas)|because) the (?:(?P<system_energy>total)|first glider's) kinetic energy "
        r"is (?:(?P<positive>positive)|negative) and (?:(?P<nonzero>non-zero)|zero)\."
    ),
    "ms": (
        r"(?:(?P<system_momentum>Jumlah momentum linear)|Momentum linear peluncur pertama) "
        r"adalah (?:(?P<zero>sifar)|bukan sifar), (?:(?P<contrast>manakala)|kerana) "
        r"(?:(?P<system_energy>jumlah tenaga kinetik)|tenaga kinetik peluncur pertama) adalah "
        r"(?:(?P<positive>positif)|negatif) dan (?:(?P<nonzero>bukan sifar)|sifar)\."
    ),
    "zh": (
        r"(?:(?P<system_momentum>总线动量)|第一个滑块的线动量)为(?:(?P<zero>零)|非零)，"
        r"(?:(?P<contrast>而)|因为)(?:(?P<system_energy>总动能)|第一个滑块的动能)为"
        r"(?:(?P<positive>正)|负)且(?:(?P<nonzero>非零)|为零)。"
    ),
}


def _parse_meanings(labels: object) -> dict:
    if not isinstance(labels, dict) or set(labels) != set(LANGS):
        raise ValueError("BSA339_COMPLETE_GLIDER_OPTION_LOCALES_REQUIRED")
    meanings = {}
    for locale, grammar in _GRAMMARS.items():
        label = labels[locale]
        match = re.fullmatch(grammar, label) if isinstance(label, str) else None
        if match is None:
            raise ValueError("BSA339_UNSUPPORTED_COMPLETE_GLIDER_OPTION_MEANING")
        meanings[locale] = {claim: value is not None for claim, value in match.groupdict().items()}
    return meanings


def _derive_meaning() -> tuple[dict, dict]:
    m, v = F(3, 2), (F(3, 5), F(4, 5))
    w, other_mass = (F(-5, 7), F(12, 7)), F(11, 4)
    reverse = tuple(-x for x in v)
    rest = (F(0), F(0))
    models = {
        "opposed": _model((m, m), (v, reverse)),
        "opposedOtherHeading": _model((other_mass, other_mass), (w, tuple(-x for x in w))),
        "unequalMass": _model((m, other_mass), (v, reverse)),
        "unequalSpeed": _model((m, m), (v, tuple(2 * x for x in reverse))),
        "sameDirection": _model((m, m), (v, v)),
        "stationary": _model((m, m), (rest, rest)),
    }
    # With m > 0 and v != 0, m v + m (-v) = 0 and the two terms
    # m |v|² / 2 sum to m |v|² > 0, for any heading and speed.
    for name in ("opposed", "opposedOtherHeading"):
        case = models[name]
        first, second = (tuple(map(F, p)) for p in case["momenta"])
        k1, k2 = map(F, case["kineticEnergies"])
        if (not any(first) or second != tuple(-x for x in first) or case["totalMomentum"] != ["0", "0"]
                or not k1 == k2 > 0 or F(case["totalKineticEnergy"]) != k1 + k2):
            raise ValueError("BSA339_GLIDER_OPTION_OUTCOME_NOT_DERIVED")
    for name in ("unequalMass", "unequalSpeed", "sameDirection"):
        case = models[name]
        if case["totalMomentum"] == ["0", "0"] or F(case["totalKineticEnergy"]) <= 0:
            raise ValueError("BSA339_GLIDER_OPTION_MOTION_CONTROL_NOT_DERIVED")
    stationary = models["stationary"]
    if stationary["totalMomentum"] != ["0", "0"] or stationary["totalKineticEnergy"] != "0":
        raise ValueError("BSA339_GLIDER_OPTION_REST_CONTROL_NOT_DERIVED")
    # Positive kinetic energy permits both zero and nonzero total momentum.
    # Zero total momentum permits both positive and zero kinetic energy.
    # The frozen label contrasts the two system totals.
    result = models["opposed"]
    energy = F(result["totalKineticEnergy"])
    return {
        "system_momentum": True, "system_energy": True, "contrast": True,
        "zero": result["totalMomentum"] == ["0", "0"], "positive": energy > 0, "nonzero": energy != 0,
    }, models


def independently_prove_glider_option_meaning(*, source_pdf: Path, candidate_path: Path) -> dict:
    if any(path.is_symlink() or not path.is_file() for path in (source_pdf, candidate_path)):
        raise ValueError("BSA339_EXACT_SERWAY_AND_V20_REQUIRED")
    raw = candidate_path.read_bytes()
    if sha256(raw).hexdigest() != _CANDIDATE_SHA or sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA:
        raise ValueError("BSA339_EXACT_SERWAY_AND_V20_REQUIRED")
    package = json.loads(raw)
    activities = package["activities"]
    if len(activities) != 18:
        raise ValueError("BSA339_FROZEN_FOURTH_ACTIVITY_REQUIRED")
    activity = activities[_POSITION - 1]
    if activity["id"] != _ACTIVITY or activity["type"] != "mcq":
        raise ValueError("BSA339_FROZEN_FOURTH_ACTIVITY_REQUIRED")
    prompt_hashes = _locale_hashes(activity.get("prompt"), _PROMPT)
    key = activity["answerKey"]
    options = key["options"]
    if key["correct"] != "opt-a" or [option["id"] for option in options] != ["opt-a", "opt-b", "opt-c", "opt-d"]:
        raise ValueError("BSA339_FROZEN_CORRECT_GLIDER_OPTION_REQUIRED")
    labels = options[0]["label"]
    meanings = _parse_meanings(labels)
    derived, models = _derive_meaning()
    if any(meaning != derived for meaning in meanings.values()):
        raise ValueError("BSA339_GLIDER_OPTION_DISAGREES_WITH_MOMENTUM_AND_ENERGY")

    axioms = _source_axioms(source_pdf, _SOURCE_SHA)
    if any(axioms.get(premise, 0) < 1 for premise in _PREMISES):
        raise ValueError("BSA339_ORIGINAL_MOMENTUM_ENERGY_PREMISES_REQUIRED")
    anchor, = _source_activity_anchors(pages=extract_pages(source_pdf), activities=[activity])
    if (anchor.get("activityId") != _ACTIVITY or anchor.get("uniquePagePassageLocated") is not True
            or type(anchor.get("physicalPage")) is not int or not 1 <= anchor["physicalPage"] <= 3
            or not SHA.fullmatch(str(anchor.get("passageSha256")))):
        raise ValueError("BSA339_ORIGINAL_GLIDER_OPTION_SOURCE_ANCHOR_REQUIRED")
    if (sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA
            or sha256(candidate_path.read_bytes()).hexdigest() != _CANDIDATE_SHA):
        raise ValueError("BSA339_SOURCE_OR_CANDIDATE_CHANGED_DURING_PROOF")

    queue = plan_full_semantic_proofs(package=package, source_sha256=_SOURCE_SHA)
    hits = [task for task in queue["tasks"] if task["activityId"] == _ACTIVITY
            and task["kind"] == _KIND and task["surfacePath"] == _SURFACE]
    if queue["taskCount"] != 429 or len(hits) != 1 or hits[0]["surfaceSha256"] != _digest(labels):
        raise ValueError("BSA339_CANONICAL_GLIDER_OPTION_MEANING_TASK_NOT_REDERIVED")
    return {
        **hits[0], "sourceSha256": _SOURCE_SHA, "candidateSha256": _CANDIDATE_SHA,
        "sourcePageIndex": anchor["physicalPage"], "sourcePassageSha256": anchor["passageSha256"],
        "sourcePhysicsPremisesSha256": _digest({premise: axioms[premise] for premise in _PREMISES}),
        "promptLocaleSha256": prompt_hashes, "promptEquivalenceBlocker": _GLIDER_PROMPT_ISOLATION,
        "localeMeanings": meanings, "derivedMeaning": derived, "exactVectorModels": models,
        "academicTaskAccepted": False, "completeAcademicProofGatesStillOpen": 90,
        "newProviderCalls": 0, "publicationAuthorized": False,
    }
