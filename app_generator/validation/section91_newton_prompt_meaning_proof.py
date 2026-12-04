"""Original Serway proof of the complete MCQ03 question across three locales."""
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
from app_generator.validation.section91_newton_explanation_proof import _ACTIVITY
from app_generator.validation.source_passages import extract_pages

_POSITION = 3
_KIND = "TRILINGUAL_MEANING_EQUIVALENCE"
_SURFACE = "prompt"
_GRAMMARS = {
    "en": (
        r"A deep-space probe is subjected to a (?:(?P<constant>constant)|varying) "
        r"(?:(?P<nonzero>nonzero)|zero) net force acting (?:(?P<aligned>in the direction of)|"
        r"against the direction of|perpendicular to) its motion\. According to Newton's second law "
        r"expressed in terms of momentum, how is the net force related to the probe's "
        r"(?:(?P<linear>linear momentum)|linear velocity)\?"
    ),
    "ms": (
        r"Suatu kuar angkasa lepas dikenakan daya padu (?:(?P<nonzero>bukan sifar)|sifar) yang "
        r"(?:(?P<constant>malar)|berubah) dan bertindak (?:(?P<aligned>mengikut arah)|melawan arah|"
        r"berserenjang dengan arah) pergerakannya\. Menurut hukum kedua Newton yang dinyatakan "
        r"dalam sebutan momentum, bagaimanakah daya padu berkaitan dengan "
        r"(?:(?P<linear>momentum linear)|halaju linear) kuar tersebut\?"
    ),
    "zh": (
        r"深空探测器受到(?:(?P<aligned>沿其运动方向)|与其运动方向相反|垂直于其运动方向)的"
        r"(?:(?P<constant>恒定)|变化)(?:(?P<nonzero>非零)|零)合外力作用。根据用动量表示的牛顿第二定律，"
        r"合外力与探测器的(?:(?P<linear>线动量)|线速度)之间有何关系？"
    ),
}


def _parse_questions(prompt: object) -> dict:
    if not isinstance(prompt, dict) or set(prompt) != set(LANGS):
        raise ValueError("BSA337_COMPLETE_NEWTON_PROMPT_LOCALES_REQUIRED")
    questions = {}
    for locale, grammar in _GRAMMARS.items():
        sentence = prompt[locale]
        match = re.fullmatch(grammar, sentence) if isinstance(sentence, str) else None
        if match is None:
            raise ValueError("BSA337_UNSUPPORTED_COMPLETE_NEWTON_PROMPT_MEANING")
        questions[locale] = {
            "system": "deepSpaceProbe",
            "law": "newtonSecondLawInMomentumForm",
            "asksFor": "netForceRelationToProbeLinearMomentum" if match["linear"] else "netForceRelationToProbeLinearVelocity",
            "constantNetForce": match["constant"] is not None,
            "nonzeroNetForce": match["nonzero"] is not None,
            "netForceAlongMotion": match["aligned"] is not None,
        }
    return questions


def _derive_meaning() -> tuple[dict, dict]:
    zero = (F(0), F(0))
    mass, velocity, force, dt = F(5, 4), (F(3), F(-4)), (F(6, 5), F(-8, 5)), F(3, 2)
    models = {
        "alignedOblique": _model(mass, velocity, force, zero, dt),
        "alignedOppositeHeading": _model(F(7, 3), (F(-2), F(1)), (F(-3), F(3, 2)), zero, F(2, 3)),
        "zeroForce": _model(mass, velocity, zero, zero, dt),
        "opposing": _model(mass, velocity, tuple(-f for f in force), zero, dt),
        "perpendicularInitially": _model(mass, velocity, (F(4), F(3)), zero, dt),
        "varyingAlongMotion": _model(mass, velocity, force, force, dt),
    }
    for name in ("alignedOblique", "alignedOppositeHeading"):
        row = models[name]
        rate = row["constantAlignedMomentumScaleRate"]
        if (rate is None or F(rate) <= 0 or not row["momentumMagnitudeIncreases"]
                or row["initialMomentumRate"] == row["initialMomentum"]):
            raise ValueError("BSA337_ALIGNED_NEWTON_PROMPT_GROWTH_NOT_DERIVED")

    idle, opposing, perpendicular, varying = (
        models[name] for name in ("zeroForce", "opposing", "perpendicularInitially", "varyingAlongMotion")
    )
    if (idle["netMomentumChangeOverInterval"] or opposing["momentumMagnitudeIncreases"]
            or F(opposing["squaredMomentumMagnitudeInitialRate"]) >= 0
            or not perpendicular["netMomentumChangeOverInterval"]
            or F(perpendicular["squaredMomentumMagnitudeInitialRate"]) != 0
            or not varying["initialForceAlongMotion"]
            or varying["initialMomentumRate"] == varying["finalMomentumRate"]):
        raise ValueError("BSA337_NEWTON_PROMPT_CONTROLS_NOT_DERIVED")

    # The source's vector law holds across these cases. Only the stated
    # positive alignment and constant force imply the steady positive
    # magnitude rate: F = λp(0), so p(t) = (1 + λt)p(0) for λ > 0.
    return {
        "netForceEqualsInstantaneousLinearMomentumRate": True,
        "constantNonzeroNetForceAlongMotionGivesSteadyMomentumMagnitudeIncrease": True,
    }, models


def independently_prove_newton_prompt_meaning(*, source_pdf: Path, candidate_path: Path) -> dict:
    if any(path.is_symlink() or not path.is_file() for path in (source_pdf, candidate_path)):
        raise ValueError("BSA337_EXACT_SERWAY_AND_V20_REQUIRED")
    raw = candidate_path.read_bytes()
    if sha256(raw).hexdigest() != _CANDIDATE_SHA or sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA:
        raise ValueError("BSA337_EXACT_SERWAY_AND_V20_REQUIRED")
    package = json.loads(raw)
    activities = package["activities"]
    if len(activities) != 18:
        raise ValueError("BSA337_FROZEN_THIRD_ACTIVITY_REQUIRED")
    activity = activities[_POSITION - 1]
    if activity["id"] != _ACTIVITY or activity["type"] != "mcq":
        raise ValueError("BSA337_FROZEN_THIRD_ACTIVITY_REQUIRED")
    prompt = activity.get(_SURFACE)
    questions = _parse_questions(prompt)
    expected = {
        "system": "deepSpaceProbe", "law": "newtonSecondLawInMomentumForm",
        "asksFor": "netForceRelationToProbeLinearMomentum",
        "constantNetForce": True, "nonzeroNetForce": True, "netForceAlongMotion": True,
    }
    if any(question != expected for question in questions.values()):
        raise ValueError("BSA337_PROMPT_MEANING_DISAGREES_WITH_NEWTON_QUESTION_AND_PREMISES")

    axioms = _source_axioms(source_pdf, _SOURCE_SHA)
    if any(axioms.get(premise, 0) < 1 for premise in _PREMISES):
        raise ValueError("BSA337_ORIGINAL_NEWTON_VECTOR_PREMISES_REQUIRED")
    derived, models = _derive_meaning()
    anchor, = _source_activity_anchors(pages=extract_pages(source_pdf), activities=[activity])
    if (anchor.get("activityId") != _ACTIVITY or anchor.get("uniquePagePassageLocated") is not True
            or type(anchor.get("physicalPage")) is not int or not 1 <= anchor["physicalPage"] <= 3
            or not SHA.fullmatch(str(anchor.get("passageSha256")))):
        raise ValueError("BSA337_ORIGINAL_NEWTON_PROMPT_SOURCE_ANCHOR_REQUIRED")
    if (sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA
            or sha256(candidate_path.read_bytes()).hexdigest() != _CANDIDATE_SHA):
        raise ValueError("BSA337_SOURCE_OR_CANDIDATE_CHANGED_DURING_PROOF")

    queue = plan_full_semantic_proofs(package=package, source_sha256=_SOURCE_SHA)
    hits = [task for task in queue["tasks"] if task["activityId"] == _ACTIVITY
            and task["kind"] == _KIND and task["surfacePath"] == _SURFACE]
    if queue["taskCount"] != 429 or len(hits) != 1 or hits[0]["surfaceSha256"] != _digest(prompt):
        raise ValueError("BSA337_CANONICAL_NEWTON_PROMPT_MEANING_TASK_NOT_REDERIVED")
    return {
        **hits[0], "sourceSha256": _SOURCE_SHA, "candidateSha256": _CANDIDATE_SHA,
        "sourcePageIndex": anchor["physicalPage"], "sourcePassageSha256": anchor["passageSha256"],
        "sourcePhysicsPremisesSha256": _digest({premise: axioms[premise] for premise in _PREMISES}),
        "localeQuestions": questions, "derivedMeaning": derived, "exactVectorModels": models,
        "academicTaskAccepted": False, "completeAcademicProofGatesStillOpen": 90,
        "newProviderCalls": 0, "publicationAuthorized": False,
    }
