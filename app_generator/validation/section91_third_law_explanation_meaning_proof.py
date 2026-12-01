"""Original Serway proof of MCQ05 explanation equivalence."""
from __future__ import annotations

from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path
import re

from app_generator.runtime.v3_selected_textbook_scientific_provenance import _source_activity_anchors
from app_generator.validation.full_semantic_proof_queue import LANGS, SHA, plan_full_semantic_proofs
from app_generator.validation.section91_conservation_derivation_explanation_proof import _derive_rate, _evolve
from app_generator.validation.section91_conservation_selection_explanation_proof import _pitfall_location
from app_generator.validation.section91_formal_physics import _CANDIDATE_SHA, _SOURCE_SHA, _digest, _source_axioms
from app_generator.validation.section91_third_law_explanation_proof import _ACTIVITY, _PROMPT, _locales
from app_generator.validation.source_passages import extract_pages

_POSITION = 5
_KIND = "TRILINGUAL_MEANING_EQUIVALENCE"
_SURFACE = "explanation"
_PREMISES = {
    "third law": 3,
    "isolated system": 3,
    "time rate of change of the linear momentum": 1,
    "defined to be the product of the mass and velocity": 1,
}
# Finite grammars for the complete V20 explanation. The alternatives expose
# changes of law, negation, causal relation, and scope to the semantic check.
_GRAMMARS = {
    "en": (
        r"This derivation is central to Section 9\.1: conservation of momentum for an isolated system "
        r"directly arises from Newton's (?:(?P<third_law>third)|first) law of motion\. "
        r"A common (?:(?P<individual_conservation_is_a_misconception>misconception)|conclusion) "
        r"\(Pitfall Prevention 9\.1\) is believing that the momentum of an individual particle within the system "
        r"must be conserved; in fact, individual particles (?:(?P<accelerate>accelerate)|remain at constant velocity) "
        r"and (?:(?P<exchange>exchange)|retain) momentum precisely "
        r"(?:(?P<mutual_force_cause>because)|even though) mutual forces act upon them\. "
        r"Momentum conservation applies strictly to the (?:(?P<whole_isolated_system>isolated system as a whole)"
        r"|individual particles)\."
    ),
    "ms": (
        r"Penerbitan ini merupakan teras Seksyen 9\.1: pemuliharaan momentum bagi suatu sistem terpencil "
        r"terbit secara langsung daripada hukum (?:(?P<third_law>ketiga)|pertama) gerakan Newton\. "
        r"Satu (?:(?P<individual_conservation_is_a_misconception>salah faham)|kesimpulan) biasa "
        r"\(Pencegahan Perangkap 9\.1\) ialah mempercayai bahawa momentum sesuatu zarah individu dalam sistem "
        r"mesti terpelihara; hakikatnya, zarah individu (?:(?P<accelerate>memecut)|bergerak pada halaju malar) "
        r"dan (?:(?P<exchange>bertukar)|mengekalkan) momentum tepat "
        r"(?:(?P<mutual_force_cause>kerana)|walaupun) daya saling bertindak ke atasnya\. "
        r"Pemuliharaan momentum hanya terpakai kepada (?:(?P<whole_isolated_system>keseluruhan sistem terpencil)"
        r"|zarah individu)\."
    ),
    "zh": (
        r"该推导是第9\.1节的核心内容：孤立系统的动量守恒直接源自牛顿第(?:(?P<third_law>三)|一)运动定律。"
        r"一个常见的(?:(?P<individual_conservation_is_a_misconception>误区)|结论)"
        r"（警示预防 9\.1）是误认为系统中单个粒子的动量也必须守恒；事实上，"
        r"单个粒子之所以会(?:(?P<accelerate>加速)|保持速度不变)并(?:(?P<exchange>交换)|保持)动量，"
        r"(?:(?P<mutual_force_cause>正是因为)|即使)它们之间存在相互作用力。"
        r"动量守恒严格适用于(?:(?P<whole_isolated_system>孤立系统整体)|单个粒子)。"
    ),
}


def _parse_meanings(explanation: object) -> dict:
    if not isinstance(explanation, dict) or set(explanation) != set(LANGS):
        raise ValueError("BSA340_COMPLETE_THIRD_LAW_EXPLANATION_LOCALES_REQUIRED")
    meanings = {}
    for locale, grammar in _GRAMMARS.items():
        text = explanation[locale]
        match = re.fullmatch(grammar, text) if isinstance(text, str) else None
        if match is None:
            raise ValueError("BSA340_UNSUPPORTED_COMPLETE_THIRD_LAW_EXPLANATION")
        meanings[locale] = {claim: value is not None for claim, value in match.groupdict().items()}
    return meanings


def _derive_meaning() -> tuple[dict, dict]:
    rates = _derive_rate()
    zero = (F(0), F(0))
    first = ((F(2), F(3)), ((F(1), F(2)), (F(-1), F(3))), (F(3, 2), F(-2)))
    second = ((F(5, 2), F(7, 3)), ((F(-2), F(1, 2)), (F(3), F(-1))), (F(-1), F(5, 4)))
    duration = F(2, 3)
    isolated = [_evolve(*first, (zero, zero), duration), _evolve(*second, (zero, zero), F(3, 5))]
    no_interaction = _evolve(first[0], first[1], zero, (zero, zero), duration)
    external = _evolve(*first, ((F(1), F(-1)), zero), duration)

    for case in isolated:
        deltas = [tuple(map(F, delta)) for delta in case["particleMomentumChanges"]]
        force = tuple(map(F, case["mutualForceOnParticle1"]))
        dt = F(case["duration"])
        if (not any(force) or deltas[0] != tuple(f * dt for f in force) or deltas[1] != tuple(-x for x in deltas[0])
                or case["systemMomentumBefore"] == ["0", "0"]
                or case["systemMomentumBefore"] != case["systemMomentumAfter"]):
            raise ValueError("BSA340_ISOLATED_PAIR_MOMENTUM_EXCHANGE_NOT_DERIVED")
    if (no_interaction["particleMomentumChanges"] != [["0", "0"], ["0", "0"]]
            or external["systemMomentumBefore"] == external["systemMomentumAfter"]):
        raise ValueError("BSA340_INTERACTION_AND_EXTERNAL_FORCE_CONTROLS_NOT_DERIVED")

    # For the two interacting particles in the prompt, p_i = m_i v_i
    # converts each nonzero momentum change to a velocity change. Applying
    # the second law to both particles gives d(p1+p2)/dt = Fext1 + Fext2
    # because the third-law pair cancels in the system sum at every instant.
    derived = {
        "third_law": rates["particle1Rate"][0] == 1 and rates["particle2Rate"][0] == -1,
        "individual_conservation_is_a_misconception": all(
            ["0", "0"] not in case["particleMomentumChanges"] for case in isolated
        ),
        "accelerate": all(
            any(x / F(mass) for x in map(F, delta))
            for case in isolated
            for mass, delta in zip(case["masses"], case["particleMomentumChanges"], strict=True)
        ),
        "exchange": all(
            all(F(a) + F(b) == 0 for a, b in zip(*case["particleMomentumChanges"], strict=True))
            for case in isolated
        ),
        "mutual_force_cause": no_interaction["particleMomentumChanges"] == [["0", "0"], ["0", "0"]],
        "whole_isolated_system": rates["systemRate"] == [0, 1, 1] and all(
            case["systemMomentumBefore"] == case["systemMomentumAfter"] for case in isolated
        ),
    }
    if not all(derived.values()):
        raise ValueError("BSA340_THIRD_LAW_EXPLANATION_MEANING_NOT_DERIVED")
    return derived, {
        "vectorRateCoefficients": rates, "isolatedPairs": isolated,
        "zeroInteractionControl": no_interaction, "externalForceControl": external,
    }


def independently_prove_third_law_explanation_meaning(*, source_pdf: Path, candidate_path: Path) -> dict:
    if any(path.is_symlink() or not path.is_file() for path in (source_pdf, candidate_path)):
        raise ValueError("BSA340_SOURCE_BINDING_MISMATCH_EXACT_SERWAY_AND_V20_REQUIRED")
    raw = candidate_path.read_bytes()
    if sha256(raw).hexdigest() != _CANDIDATE_SHA or sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA:
        raise ValueError("BSA340_SOURCE_BINDING_MISMATCH_EXACT_SERWAY_AND_V20_REQUIRED")
    package = json.loads(raw)
    activities = package["activities"]
    if len(activities) != 18:
        raise ValueError("BSA340_FROZEN_FIFTH_ACTIVITY_REQUIRED")
    activity = activities[_POSITION - 1]
    if activity["id"] != _ACTIVITY or activity["type"] != "mcq" or activity["answerKey"]["correct"] != "opt-a":
        raise ValueError("BSA340_FROZEN_FIFTH_ACTIVITY_REQUIRED")
    prompt_hashes = _locales(activity["prompt"], _PROMPT)
    explanation = activity.get(_SURFACE)
    meanings = _parse_meanings(explanation)
    derived, models = _derive_meaning()
    if any(meaning != derived for meaning in meanings.values()):
        raise ValueError("BSA340_EXPLANATION_DISAGREES_WITH_ISOLATED_PAIR_PHYSICS")

    axioms = _source_axioms(source_pdf, _SOURCE_SHA)
    if any(axioms.get(premise, 0) < count for premise, count in _PREMISES.items()):
        raise ValueError("BSA340_ORIGINAL_MUTUAL_FORCE_PREMISES_REQUIRED")
    pages = extract_pages(source_pdf)
    page_one = " ".join(pages[0].casefold().split()) if pages else ""
    if "equal in magnitude" not in page_one or "opposite in direction" not in page_one:
        raise ValueError("BSA340_ORIGINAL_MUTUAL_FORCE_CLAUSE_REQUIRED")
    anchor, = _source_activity_anchors(pages=pages, activities=[activity])
    if (anchor.get("activityId") != _ACTIVITY or anchor.get("uniquePagePassageLocated") is not True
            or type(anchor.get("physicalPage")) is not int or anchor["physicalPage"] != 1
            or not SHA.fullmatch(str(anchor.get("passageSha256")))):
        raise ValueError("BSA340_ORIGINAL_THIRD_LAW_SOURCE_ANCHOR_REQUIRED")
    pitfall_page, pitfall_hash = _pitfall_location(pages)
    if (sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA
            or sha256(candidate_path.read_bytes()).hexdigest() != _CANDIDATE_SHA):
        raise ValueError("BSA340_SOURCE_BINDING_MISMATCH_SOURCE_OR_CANDIDATE_CHANGED_DURING_PROOF")

    queue = plan_full_semantic_proofs(package=package, source_sha256=_SOURCE_SHA)
    hits = [task for task in queue["tasks"] if task["activityId"] == _ACTIVITY
            and task["kind"] == _KIND and task["surfacePath"] == _SURFACE]
    if queue["taskCount"] != 429 or len(hits) != 1 or hits[0]["surfaceSha256"] != _digest(explanation):
        raise ValueError("BSA340_CANONICAL_THIRD_LAW_EXPLANATION_MEANING_TASK_NOT_REDERIVED")
    return {
        **hits[0], "sourceSha256": _SOURCE_SHA, "candidateSha256": _CANDIDATE_SHA,
        "sourcePageIndex": anchor["physicalPage"], "sourcePassageSha256": anchor["passageSha256"],
        "sourcePhysicsPremisesSha256": _digest({premise: axioms[premise] for premise in _PREMISES}),
        "pitfallPageIndex": pitfall_page, "pitfallContextSha256": pitfall_hash,
        "promptLocaleSha256": prompt_hashes, "localeMeanings": meanings,
        "derivedMeaning": derived, "exactVectorModels": models,
        "academicTaskAccepted": False, "completeAcademicProofGatesStillOpen": 90,
        "newProviderCalls": 0, "publicationAuthorized": False,
    }
