"""Source-bound EN/MS/ZH equivalence of the Interactive 08 explanation."""
from __future__ import annotations

import json
import re
from fractions import Fraction
from hashlib import sha256
from pathlib import Path

from app_generator.validation.full_semantic_proof_queue import plan_full_semantic_proofs
from app_generator.validation.section91_conservation_selection_explanation_proof import (
    _ACTIVITY,
    _POSITION,
    independently_prove_conservation_selection_explanation,
)
from app_generator.validation.section91_formal_physics import _CANDIDATE_SHA, _SOURCE_SHA, _digest

_KIND = "TRILINGUAL_MEANING_EQUIVALENCE"
_SURFACE = "explanation"
_GRAMMARS = {
    "en": (
        r"In Section (?P<section>9[.]\d), (?P<quantity>linear momentum|kinetic energy) conservation is established "
        r"for an (?P<system>isolated|open) (?P<size>two|three)-particle system: (?P<forces>internal|external) forces "
        r"form an action-reaction pair summing to (?P<pair_sum>zero|one), which makes the "
        r"(?P<rate>time derivative|value) of the (?P<total>total|individual) momentum (?P<total_rate>zero|one)[.] "
        r"Pitfall Prevention (?P<note>9[.]\d) emphasizes that conservation applies to the isolated system as a whole, "
        r"(?P<individual>not to|as well as to) individual constituent particles that experience "
        r"(?P<interaction>internal|external) interaction forces[.]"
    ),
    "ms": (
        r"Dalam Seksyen (?P<section>9[.]\d), pemuliharaan (?P<quantity>momentum linear|tenaga kinetik) diasaskan "
        r"bagi sistem (?P<size>dua|tiga) zarah (?P<system>terpencil|terbuka): daya (?P<forces>dalaman|luaran) "
        r"membentuk pasangan tindakan-tindak balas yang berjumlah (?P<pair_sum>sifar|satu), menjadikan "
        r"(?P<rate>terbitan masa|nilai) bagi (?P<total>jumlah momentum|momentum individu) (?P<total_rate>sifar|satu)[.] "
        r"Petua Pencegahan Kesilapan (?P<note>9[.]\d) menekankan bahawa pemuliharaan terpakai kepada sistem terpencil "
        r"secara keseluruhan, (?P<individual>bukan kepada|serta kepada) zarah konstituen individu yang mengalami "
        r"daya interaksi (?P<interaction>dalaman|luaran)[.]"
    ),
    "zh": (
        r"在第 (?P<section>9[.]\d) 节中，(?P<quantity>线动量|动能)守恒定律是在(?P<system>孤立|开放)"
        r"(?P<size>双|三)粒子系统中建立的：(?P<forces>内力|外力)构成矢量和为(?P<pair_sum>零|一)的作用力与反作用力对，"
        r"从而使(?P<total>总动量|个体动量)(?P<rate>对时间的一阶导数|的值)为(?P<total_rate>零|一)。"
        r"“防错警示 (?P<note>9[.]\d)”强调守恒适用于整个孤立系统，(?P<individual>而不适用于|也适用于)"
        r"受到相互作用(?P<interaction>内力|外力)的各个组成粒子。"
    ),
}


def _interpret(surface: object) -> dict:
    if not isinstance(surface, dict) or surface.keys() != _GRAMMARS.keys():
        raise ValueError("BSA378_COMPLETE_SELECTION_EXPLANATION_LOCALES_REQUIRED")
    meanings = {}
    for locale, grammar in _GRAMMARS.items():
        text = surface[locale]
        match = re.fullmatch(grammar, text) if isinstance(text, str) else None
        if match is None:
            raise ValueError("BSA378_UNSUPPORTED_COMPLETE_SELECTION_EXPLANATION")
        meanings[locale] = {
            "section": match["section"], "pitfall": match["note"],
            "linearMomentum": match["quantity"] in {"linear momentum", "momentum linear", "线动量"},
            "isolatedPair": (match["system"] in {"isolated", "terpencil", "孤立"}
                             and match["size"] in {"two", "dua", "双"}),
            "internalActionReactionPair": match["forces"] in {"internal", "dalaman", "内力"},
            "forcePairSumsToZero": match["pair_sum"] in {"zero", "sifar", "零"},
            "zeroTimeDerivativeOfTotalMomentum": (
                match["rate"] in {"time derivative", "terbitan masa", "对时间的一阶导数"}
                and match["total"] in {"total", "jumlah momentum", "总动量"}
                and match["total_rate"] in {"zero", "sifar", "零"}),
            "systemConservationExcludesInternallyForcedConstituents": (
                match["individual"] in {"not to", "bukan kepada", "而不适用于"}
                and match["interaction"] in {"internal", "dalaman", "内力"}),
        }
    return meanings


def _momentum_balance(model: dict) -> tuple[Fraction, Fraction]:
    """Independently recover the instantaneous pair rate and its integrated change."""
    t = Fraction(model["elapsedTime"])
    f0 = Fraction(model["contactForceOnPuck1AtStart"])
    slope = Fraction(model["contactForceSlope"])
    external = Fraction(model["externalForceOnPuck1"])
    start = tuple(map(Fraction, model["puckMomentumBefore"]))
    finish = tuple(map(Fraction, model["puckMomentumAtTime"]))
    rates = tuple(map(Fraction, model["puckMomentumRatesAtTime"]))
    contact = f0 + slope * t
    impulse = t * (f0 + slope * t / 2)
    before, after = sum(start), sum(finish)
    if (t <= 0 or slope == 0 or f0 * contact <= 0
            or rates != (contact + external, -contact)
            or finish != (start[0] + impulse + external * t, start[1] - impulse)
            or before != Fraction(model["totalMomentumBefore"]) or after != Fraction(model["totalMomentumAtTime"])
            or after - before != external * t):
        raise ValueError("BSA378_INSTANTANEOUS_RATE_OR_CONTACT_IMPULSE_NOT_DERIVED")
    return sum(rates), after - before


def _derive_meaning(physics: dict) -> dict:
    rates = physics["vectorRateCoefficients"]
    first, second = rates["particle1Rate"], rates["particle2Rate"]
    combined = [a + b for a, b in zip(first, second, strict=True)]
    if first != [1, 1, 0] or second != [-1, 0, 1] or combined != [0, 1, 1] or combined != rates["systemRate"]:
        raise ValueError("BSA378_INTERNAL_FORCE_CANCELLATION_NOT_DERIVED")
    isolated = physics["isolatedModels"]
    if len(isolated) != 2 or {Fraction(model["contactForceOnPuck1AtStart"]) > 0 for model in isolated} != {True, False}:
        raise ValueError("BSA378_TWO_OPPOSING_CONTACT_CONTROLS_REQUIRED")
    for model in isolated:
        if _momentum_balance(model) != (0, 0) or Fraction(model["totalMomentumBefore"]) == 0:
            raise ValueError("BSA378_NONZERO_TOTAL_MOMENTUM_CONSTANCY_NOT_DERIVED")
    external_rate, external_change = _momentum_balance(physics["externalForceControl"])
    if external_rate == 0 or external_change == 0:
        raise ValueError("BSA378_EXTERNAL_FORCE_SCOPE_NOT_DERIVED")
    return {
        "section": "9.1", "pitfall": "9.1", "linearMomentum": True, "isolatedPair": True,
        "internalActionReactionPair": True, "forcePairSumsToZero": True,
        "zeroTimeDerivativeOfTotalMomentum": True, "systemConservationExcludesInternallyForcedConstituents": True,
    }


def independently_prove_conservation_selection_explanation_meaning(*, source_pdf: Path, candidate_path: Path) -> dict:
    if candidate_path.is_symlink() or not candidate_path.is_file():
        raise ValueError("BSA378_SOURCE_BINDING_MISMATCH_EXACT_V20_REQUIRED")
    raw = candidate_path.read_bytes()
    if sha256(raw).hexdigest() != _CANDIDATE_SHA:
        raise ValueError("BSA378_SOURCE_BINDING_MISMATCH_EXACT_V20_REQUIRED")
    package = json.loads(raw)
    activities = package["activities"]
    if len(activities) != 18:
        raise ValueError("BSA378_FROZEN_SEVENTEENTH_ACTIVITY_REQUIRED")
    activity = activities[_POSITION - 1]
    if (activity["id"], activity["type"], activity.get("interactionMode")) != (_ACTIVITY, "interactive", "selection"):
        raise ValueError("BSA378_FROZEN_SEVENTEENTH_ACTIVITY_REQUIRED")
    surface = activity[_SURFACE]
    meanings = _interpret(surface)

    # A43 locates the named note and reopens the exact Serway source. This
    # witness independently interprets the localized scope and causal claims.
    science = independently_prove_conservation_selection_explanation(source_pdf=source_pdf, candidate_path=candidate_path)
    physics = science["physics"]
    derived = _derive_meaning(physics)
    if any(meaning != derived for meaning in meanings.values()):
        raise ValueError("BSA378_EXPLANATION_MEANING_DISAGREES_WITH_SERWAY_CONSERVATION")

    queue = plan_full_semantic_proofs(package=package, source_sha256=_SOURCE_SHA)
    tasks = [row for row in queue["tasks"] if row["activityId"] == _ACTIVITY and row["kind"] == _KIND]
    hits = [row for row in tasks if row["surfacePath"] == _SURFACE]
    logic = [row for row in tasks if row["surfacePath"] == "answerLogic"]
    if (queue["taskCount"] != 429 or len(hits) != 1 or len(logic) != 1
            or hits[0]["surfaceSha256"] != _digest(surface) or hits[0]["surfaceSha256"] != science["surfaceSha256"]
            or hits[0]["activitySha256"] != science["activitySha256"]
            or len({hits[0]["taskId"], logic[0]["taskId"], science["taskId"]}) != 3):
        raise ValueError("BSA378_CANONICAL_SELECTION_EXPLANATION_TASK_NOT_REDERIVED")
    if (sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA
            or sha256(candidate_path.read_bytes()).hexdigest() != _CANDIDATE_SHA):
        raise ValueError("BSA378_SOURCE_BINDING_MISMATCH_SOURCE_OR_CANDIDATE_CHANGED_DURING_PROOF")
    proof = {
        **hits[0], "sourceSha256": _SOURCE_SHA, "candidateSha256": _CANDIDATE_SHA,
        "sourcePageIndex": science["sourcePageIndex"], "sourcePassageSha256": science["sourcePassageSha256"],
        "sourcePhysicsPremisesSha256": science["sourcePhysicsPremisesSha256"],
        "pitfallPageIndex": science["pitfallPageIndex"], "pitfallContextSha256": science["pitfallContextSha256"],
        "sourceScienceTaskId": science["taskId"], "sourceScienceWitnessSha256": science["witnessSha256"],
        "contextAnswerLogicTaskId": logic[0]["taskId"], "localeMeanings": meanings, "derivedMeaning": derived,
        "exactModels": physics, "academicTaskAccepted": False, "completeAcademicProofGatesStillOpen": 90,
        "newProviderCalls": 0, "publicationAuthorized": False,
    }
    return {**proof, "witnessSha256": _digest(proof)}
