"""Original Serway proof of the complete Interactive 08 answer logic."""
from __future__ import annotations

import json
import re
from fractions import Fraction as F
from hashlib import sha256
from pathlib import Path

from app_generator.validation.full_semantic_proof_queue import plan_full_semantic_proofs
from app_generator.validation.section91_conservation_selection_explanation_proof import (
    _model,
)
from app_generator.validation.section91_conservation_selection_prompt_meaning_proof import (
    _ACTIVITY,
    _POSITION,
    independently_prove_conservation_selection_prompt_meaning,
)
from app_generator.validation.section91_formal_physics import (
    _CANDIDATE_SHA,
    _SOURCE_SHA,
    _digest,
)

_KIND = "TRILINGUAL_MEANING_EQUIVALENCE"
_SURFACE = "answerLogic"
_CONTACT = r"F_21 (?P<contact_op>[+-]) F_12 = (?P<contact_rhs>[01])"
_RATE = r"F = (?P<rate_formula>dp/dt|p/t|p)"
_TOTAL = r"d\(p1\)/dt (?P<rate_op>[+-]) d\(p2\)/dt = (?P<sum_rate>d\(p1 [+-] p2\)/dt) = (?P<rate_rhs>[01])"
_GRAMMARS = {
    "en": (
        rf"By Newton's (?P<contact_law>third|second) law, {_CONTACT}[.] "
        rf"Substituting Newton's (?P<rate_law>second|third) law {_RATE} gives {_TOTAL}, proving "
        r"total system momentum is (?P<total>conserved|zero)[.] The individual puck's momentum is "
        r"(?P<individual>not conserved|conserved) because each experiences a (?P<force>non-zero|zero) "
        r"net force from the other[.] Furthermore, net force represents the rate of change of momentum "
        r"\(dp/dt\), (?P<value>not|as well as) the value of momentum \(p\)[.]"
    ),
    "ms": (
        rf"Menurut hukum (?P<contact_law>ketiga|kedua) Newton, {_CONTACT}[.] "
        rf"Menggantikan hukum (?P<rate_law>kedua|ketiga) Newton {_RATE} menghasilkan {_TOTAL}, "
        r"membuktikan jumlah momentum sistem adalah (?P<total>terpelihara|sifar)[.] "
        r"Momentum puk individu (?P<individual>tidak terpelihara|terpelihara) kerana masing-masing "
        r"mengalami daya padu (?P<force>bukan sifar|sifar) daripada puk yang lain[.] Tambahan pula, "
        r"daya padu mewakili kadar perubahan momentum \(dp/dt\), (?P<value>bukan|serta) nilai momentum \(p\) itu sendiri[.]"
    ),
    "zh": (
        rf"根据牛顿第(?P<contact_law>三|二)定律，{_CONTACT}。"
        rf"代入牛顿第(?P<rate_law>二|三)定律 {_RATE} 可得 {_TOTAL}，证明系统总动量(?P<total>守恒|为零)。"
        r"单只冰球的动量(?P<individual>不守恒|守恒)，因为每只冰球都受到来自对方的(?P<force>非零|零)合力。"
        r"此外，合力代表动量的变化率（dp/dt），(?P<value>而非|以及)动量本身的值（p）。"
    ),
}


def _interpret(surface: object) -> dict:
    if not isinstance(surface, dict) or surface.keys() != _GRAMMARS.keys():
        raise ValueError("BSA375_COMPLETE_SELECTION_ANSWER_LOGIC_LOCALES_REQUIRED")
    meanings = {}
    for locale, grammar in _GRAMMARS.items():
        text = surface[locale]
        match = re.fullmatch(grammar, text) if isinstance(text, str) else None
        if match is None:
            raise ValueError("BSA375_UNSUPPORTED_COMPLETE_SELECTION_ANSWER_LOGIC")
        meanings[locale] = {
            "contactLaw": 3 if match["contact_law"] in {"third", "ketiga", "三"} else 2,
            "contactEquation": [match["contact_op"], int(match["contact_rhs"])],
            "netForceLaw": 2 if match["rate_law"] in {"second", "kedua", "二"} else 3,
            "netForceFormula": match["rate_formula"],
            "pairRateEquation": [match["rate_op"], match["sum_rate"], int(match["rate_rhs"])],
            "pairMomentumConserved": match["total"] in {"conserved", "terpelihara", "守恒"},
            "eachPuckMomentumChangesDuringContact": match["individual"] in {"not conserved", "tidak terpelihara", "不守恒"},
            "nonzeroNetForceFromPartnerDuringContact": match["force"] in {"non-zero", "bukan sifar", "非零"},
            "netForceEqualsMomentumValue": match["value"] not in {"not", "bukan", "而非"},
        }
    return meanings


def _derive_meaning(prompt_proof: dict) -> tuple[dict, dict]:
    prompt_models = prompt_proof["exactModels"]
    rates = prompt_models["vectorRateCoefficients"]
    if rates != {"particle1Rate": [1, 1, 0], "particle2Rate": [-1, 0, 1], "systemRate": [0, 1, 1]}:
        raise ValueError("BSA375_CONTACT_AND_EXTERNAL_FORCE_COEFFICIENTS_NOT_DERIVED")

    # Nonconstant contact in both directions, with nonzero initial total
    # momentum. A separate control retains the contact and adds external force.
    start = (F(0), F(5, 2))
    duration = F(3, 2)
    forward = _model(start, F(2), F(-1, 2), duration)
    reverse = _model(start, F(-3), F(1, 2), duration)
    externally_forced = _model(start, F(2), F(-1, 2), duration, F(3, 2))
    for isolated in (forward, reverse):
        rate1, rate2 = map(F, isolated["puckMomentumRatesAtTime"])
        before = tuple(map(F, isolated["puckMomentumBefore"]))
        after = tuple(map(F, isolated["puckMomentumAtTime"]))
        if (before != start or sum(before) == 0 or sum(after) != sum(before)
                or rate1 == 0 or rate1 + rate2 != 0
                or any(initial == final for initial, final in zip(before, after, strict=True))
                or rate1 == F(isolated["meanPuck1MomentumRate"]) or rate1 == after[0]):
            raise ValueError("BSA375_INDIVIDUAL_RATE_OR_ISOLATED_PAIR_CONSTANCY_NOT_DERIVED")
    external_rate = sum(map(F, externally_forced["puckMomentumRatesAtTime"]))
    total_change = F(externally_forced["totalMomentumAtTime"]) - F(externally_forced["totalMomentumBefore"])
    if external_rate != F(3, 2) or total_change != external_rate * duration:
        raise ValueError("BSA375_EXTERNAL_FORCE_CONTROL_NOT_DERIVED")

    coast = prompt_models["zeroContactControl"]
    if coast["particleMomentumChanges"] != [["0", "0"], ["0", "0"]]:
        raise ValueError("BSA375_INDIVIDUAL_CHANGE_REQUIRES_CONTACT_CONTROL")
    if (prompt_models["momentumDimensionsMLT"], prompt_models["forceDimensionsMLT"]) != ([1, 1, -1], [1, 1, -2]):
        raise ValueError("BSA375_DISTINCT_FORCE_AND_MOMENTUM_DIMENSIONS_NOT_DERIVED")

    return {
        "contactLaw": 3, "contactEquation": ["+", 0],
        "netForceLaw": 2, "netForceFormula": "dp/dt",
        "pairRateEquation": ["+", "d(p1 + p2)/dt", 0],
        "pairMomentumConserved": True, "eachPuckMomentumChangesDuringContact": True,
        "nonzeroNetForceFromPartnerDuringContact": True, "netForceEqualsMomentumValue": False,
    }, {
        "vectorRateCoefficients": rates, "forwardVariableContact": forward, "reverseVariableContact": reverse,
        "externalForceControl": externally_forced, "isolatedCoastingControl": coast,
        "momentumDimensionsMLT": prompt_models["momentumDimensionsMLT"],
        "forceDimensionsMLT": prompt_models["forceDimensionsMLT"],
    }


def independently_prove_conservation_selection_answer_logic_meaning(*, source_pdf: Path, candidate_path: Path) -> dict:
    if candidate_path.is_symlink() or not candidate_path.is_file():
        raise ValueError("BSA375_SOURCE_BINDING_MISMATCH_EXACT_V20_REQUIRED")
    raw = candidate_path.read_bytes()
    if sha256(raw).hexdigest() != _CANDIDATE_SHA:
        raise ValueError("BSA375_SOURCE_BINDING_MISMATCH_EXACT_V20_REQUIRED")
    package = json.loads(raw)
    activities = package["activities"]
    if len(activities) != 18:
        raise ValueError("BSA375_FROZEN_SEVENTEENTH_ACTIVITY_REQUIRED")
    activity = activities[_POSITION - 1]
    if (activity["id"], activity["type"], activity.get("interactionMode")) != (_ACTIVITY, "interactive", "selection"):
        raise ValueError("BSA375_FROZEN_SEVENTEENTH_ACTIVITY_REQUIRED")
    surface = activity[_SURFACE]
    meanings = _interpret(surface)

    # Reopen the original source and rederive the prompt's scenario and choices.
    # A84's prompt witness contextualizes the contact claims in this surface.
    prompt = independently_prove_conservation_selection_prompt_meaning(source_pdf=source_pdf, candidate_path=candidate_path)
    derived, models = _derive_meaning(prompt)
    if any(meaning != derived for meaning in meanings.values()):
        raise ValueError("BSA375_ANSWER_LOGIC_MEANING_DISAGREES_WITH_SERWAY_CONSERVATION")
    queue = plan_full_semantic_proofs(package=package, source_sha256=_SOURCE_SHA)
    hits = [row for row in queue["tasks"] if row["activityId"] == _ACTIVITY
            and row["kind"] == _KIND and row["surfacePath"] == _SURFACE]
    if (queue["taskCount"] != 429 or len(hits) != 1 or hits[0]["surfaceSha256"] != _digest(surface)
            or hits[0]["activitySha256"] != prompt["activitySha256"] or hits[0]["taskId"] == prompt["taskId"]):
        raise ValueError("BSA375_CANONICAL_SELECTION_ANSWER_LOGIC_TASK_NOT_REDERIVED")
    if (sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA
            or sha256(candidate_path.read_bytes()).hexdigest() != _CANDIDATE_SHA):
        raise ValueError("BSA375_SOURCE_BINDING_MISMATCH_SOURCE_OR_CANDIDATE_CHANGED_DURING_PROOF")
    proof = {
        **hits[0], "sourceSha256": _SOURCE_SHA, "candidateSha256": _CANDIDATE_SHA,
        "sourcePageIndex": prompt["sourcePageIndex"], "sourcePassageSha256": prompt["sourcePassageSha256"],
        "sourcePhysicsPremisesSha256": prompt["sourcePhysicsPremisesSha256"],
        "contextPromptTaskId": prompt["taskId"], "contextPromptWitnessSha256": prompt["witnessSha256"],
        "localeMeanings": meanings, "derivedMeaning": derived, "exactModels": models,
        "academicTaskAccepted": False, "completeAcademicProofGatesStillOpen": 90,
        "newProviderCalls": 0, "publicationAuthorized": False,
    }
    return {**proof, "witnessSha256": _digest(proof)}
