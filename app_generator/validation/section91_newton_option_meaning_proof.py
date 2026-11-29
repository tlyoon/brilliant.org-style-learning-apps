"""Original Serway proof of the complete MCQ03 correct-answer meaning."""
from __future__ import annotations

from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path
import re

from app_generator.runtime.v3_selected_textbook_scientific_provenance import _source_activity_anchors
from app_generator.validation.full_semantic_proof_queue import LANGS, SHA, plan_full_semantic_proofs
from app_generator.validation.section91_formal_physics import _CANDIDATE_SHA, _SOURCE_SHA, _digest, _source_axioms
from app_generator.validation.section91_newton_explanation_meaning_proof import _PREMISES, _model
from app_generator.validation.section91_newton_explanation_proof import _ACTIVITY, _PROMPT, _locale_hashes
from app_generator.validation.source_passages import extract_pages

_POSITION = 3
_KIND = "TRILINGUAL_MEANING_EQUIVALENCE"
_SURFACE = "answerKey/options/0/label"
_GRAMMARS = {
    "en": (
        r"The net force equals the rate at which (?:(?P<momentum>linear momentum)|mass) changes "
        r"with respect to (?:(?P<time>time)|distance), (?:(?P<result>so)|while) the probe's momentum "
        r"(?P<continuous>continuously|initially) (?P<trend>increases|decreases)\."
    ),
    "ms": (
        r"Daya padu adalah sama dengan kadar perubahan (?:(?P<momentum>momentum linear)|jisim) "
        r"terhadap (?:(?P<time>masa)|jarak), (?:(?P<result>jadi)|manakala) momentum kuar "
        r"(?P<trend>meningkat|berkurang) secara (?P<continuous>berterusan|sementara)\."
    ),
    "zh": (
        r"合外力等于(?:(?P<momentum>线动量)|质量)对(?:(?P<time>时间)|距离)的变化率，"
        r"(?:(?P<result>因此)|同时)探测器的动量会(?P<continuous>持续|暂时)(?P<trend>增加|减少)。"
    ),
}


def _parse_meanings(labels: object) -> dict:
    if not isinstance(labels, dict) or set(labels) != set(LANGS):
        raise ValueError("BSA336_COMPLETE_NEWTON_OPTION_LOCALES_REQUIRED")
    meanings = {}
    for locale, grammar in _GRAMMARS.items():
        label = labels[locale]
        match = re.fullmatch(grammar, label) if isinstance(label, str) else None
        if match is None:
            raise ValueError("BSA336_UNSUPPORTED_COMPLETE_NEWTON_OPTION_MEANING")
        meanings[locale] = {
            "differentiatedQuantity": "linearMomentum" if match["momentum"] else "mass",
            "derivativeVariable": "time" if match["time"] else "distance",
            "growthPresentedAsConsequence": match["result"] is not None,
            "continuousGrowth": match["continuous"] in {"continuously", "berterusan", "持续"},
            "momentumMagnitudeTrend": "increase" if match["trend"] in {"increases", "meningkat", "增加"} else "decrease",
        }
    return meanings


def _derive_option_meaning() -> tuple[dict, dict]:
    zero = (F(0), F(0))
    mass, v, force, dt = F(5, 3), (F(-3), F(4)), (F(-6, 5), F(8, 5)), F(3, 2)
    models = {
        "alignedOblique": _model(mass, v, force, zero, dt),
        "alignedOppositeHeading": _model(F(7, 4), (F(5), F(-2)), (F(5, 3), F(-2, 3)), zero, F(7, 3)),
        "forceRamp": _model(mass, v, force, force, dt),
        "opposing": _model(mass, v, tuple(-f for f in force), zero, dt),
        "zeroForce": _model(mass, v, zero, zero, dt),
    }
    # The shared model derives p(t) by integrating acceleration and checks
    # dp/dt at both endpoints component by component. Positive collinearity
    # with constant F gives p(t) = (1 + lambda*t)*p(0), lambda > 0, so |p|
    # grows at every instant while the conditions in the prompt hold.
    for name in ("alignedOblique", "alignedOppositeHeading"):
        row = models[name]
        rate = row["constantAlignedMomentumScaleRate"]
        if (rate is None or F(rate) <= 0 or not row["momentumMagnitudeIncreases"]
                or row["initialMomentumRate"] == row["initialMomentum"]):
            raise ValueError("BSA336_ALIGNED_FORCE_GROWTH_NOT_DERIVED")

    ramp = models["forceRamp"]
    interval = F(ramp["elapsedTime"])
    average_rate = [(F(end) - F(start)) / interval
                    for start, end in zip(ramp["initialMomentum"], ramp["finalMomentum"])]
    if (list(map(str, average_rate)) in (ramp["initialMomentumRate"], ramp["finalMomentumRate"])
            or not models["opposing"]["netMomentumChangeOverInterval"]
            or models["opposing"]["momentumMagnitudeIncreases"]
            or models["zeroForce"]["netMomentumChangeOverInterval"]):
        raise ValueError("BSA336_NEWTON_OPTION_CONTROLS_NOT_DERIVED")
    ramp["intervalAverageMomentumRate"] = list(map(str, average_rate))
    return {
        "differentiatedQuantity": "linearMomentum", "derivativeVariable": "time",
        "growthPresentedAsConsequence": True, "continuousGrowth": True,
        "momentumMagnitudeTrend": "increase",
    }, models


def independently_prove_newton_option_meaning(*, source_pdf: Path, candidate_path: Path) -> dict:
    if any(path.is_symlink() or not path.is_file() for path in (source_pdf, candidate_path)):
        raise ValueError("BSA336_EXACT_SERWAY_AND_V20_REQUIRED")
    raw = candidate_path.read_bytes()
    if sha256(raw).hexdigest() != _CANDIDATE_SHA or sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA:
        raise ValueError("BSA336_EXACT_SERWAY_AND_V20_REQUIRED")
    package = json.loads(raw)
    activities = package["activities"]
    if len(activities) != 18:
        raise ValueError("BSA336_FROZEN_THIRD_ACTIVITY_REQUIRED")
    activity = activities[_POSITION - 1]
    if activity["id"] != _ACTIVITY or activity["type"] != "mcq":
        raise ValueError("BSA336_FROZEN_THIRD_ACTIVITY_REQUIRED")
    prompt_hashes = _locale_hashes(activity.get("prompt"), _PROMPT)
    key = activity["answerKey"]
    options = key["options"]
    if key["correct"] != "opt-a" or [option["id"] for option in options] != ["opt-a", "opt-b", "opt-c", "opt-d"]:
        raise ValueError("BSA336_FROZEN_CORRECT_NEWTON_OPTION_REQUIRED")
    labels = options[0]["label"]
    meanings = _parse_meanings(labels)

    axioms = _source_axioms(source_pdf, _SOURCE_SHA)
    if any(axioms.get(premise, 0) < 1 for premise in _PREMISES):
        raise ValueError("BSA336_ORIGINAL_NEWTON_VECTOR_PREMISES_REQUIRED")
    derived, models = _derive_option_meaning()
    if any(meaning != derived for meaning in meanings.values()):
        raise ValueError("BSA336_OPTION_MEANING_DISAGREES_WITH_NEWTON_LAW_IN_CONTEXT")
    anchor, = _source_activity_anchors(pages=extract_pages(source_pdf), activities=[activity])
    if (anchor.get("activityId") != _ACTIVITY or anchor.get("uniquePagePassageLocated") is not True
            or type(anchor.get("physicalPage")) is not int or not 1 <= anchor["physicalPage"] <= 3
            or not SHA.fullmatch(str(anchor.get("passageSha256")))):
        raise ValueError("BSA336_ORIGINAL_NEWTON_OPTION_SOURCE_ANCHOR_REQUIRED")
    if (sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA
            or sha256(candidate_path.read_bytes()).hexdigest() != _CANDIDATE_SHA):
        raise ValueError("BSA336_SOURCE_OR_CANDIDATE_CHANGED_DURING_PROOF")

    queue = plan_full_semantic_proofs(package=package, source_sha256=_SOURCE_SHA)
    hits = [task for task in queue["tasks"] if task["activityId"] == _ACTIVITY
            and task["kind"] == _KIND and task["surfacePath"] == _SURFACE]
    if queue["taskCount"] != 429 or len(hits) != 1 or hits[0]["surfaceSha256"] != _digest(labels):
        raise ValueError("BSA336_CANONICAL_NEWTON_OPTION_MEANING_TASK_NOT_REDERIVED")
    return {
        **hits[0], "sourceSha256": _SOURCE_SHA, "candidateSha256": _CANDIDATE_SHA,
        "sourcePageIndex": anchor["physicalPage"], "sourcePassageSha256": anchor["passageSha256"],
        "sourcePhysicsPremisesSha256": _digest({premise: axioms[premise] for premise in _PREMISES}),
        "promptLocaleSha256": prompt_hashes, "localeMeanings": meanings, "derivedMeaning": derived,
        "exactVectorModels": models, "academicTaskAccepted": False,
        "completeAcademicProofGatesStillOpen": 90, "newProviderCalls": 0, "publicationAuthorized": False,
    }
