"""Original Serway proof of the complete MCQ05 question across three locales."""
from __future__ import annotations

from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path
import re

from app_generator.runtime.v3_selected_textbook_scientific_provenance import _source_activity_anchors
from app_generator.validation.full_semantic_proof_queue import LANGS, SHA, plan_full_semantic_proofs
from app_generator.validation.section91_conservation_derivation_explanation_proof import _derive_rate, _evolve
from app_generator.validation.section91_formal_physics import _CANDIDATE_SHA, _SOURCE_SHA, _digest, _source_axioms
from app_generator.validation.section91_third_law_option_meaning_proof import _ACTIVITY, _KIND, _POSITION, _PREMISES
from app_generator.validation.source_passages import extract_pages

_SURFACE = "prompt"
_GRAMMARS = {
    "en": (
        r"(?:(?P<two_particles>Two)|Three) particles (?:(?P<mutual_interaction>interact)|do not interact) "
        r"with each other inside an (?:(?P<isolated>isolated)|open) system where "
        r"(?:(?P<no_external_forces>no external forces act)|only the net external force is zero)\. "
        r"Which statement correctly (?:(?P<asks_for_cause>explains why)|predicts when) the "
        r"(?:(?P<system_total_linear_momentum>total linear momentum of the system)|momentum of the first particle) "
        r"(?:(?P<conserved>is conserved)|changes), even though the momentum of "
        r"(?:(?P<each_particle>each particle)|one particle) (?:(?P<individual_changes>changes)|is conserved)\?"
    ),
    "ms": (
        r"(?:(?P<two_particles>Dua)|Tiga) zarah (?:(?P<mutual_interaction>berinteraksi)|tidak berinteraksi) "
        r"antara satu sama lain di dalam satu sistem (?:(?P<isolated>terpencil)|terbuka) di mana "
        r"(?:(?P<no_external_forces>tiada daya luar bertindak)|hanya daya luar padu sifar)\. "
        r"Pernyataan manakah yang (?:(?P<asks_for_cause>menerangkan dengan betul mengapa)|meramalkan bila) "
        r"(?:(?P<system_total_linear_momentum>jumlah momentum linear sistem)|momentum zarah pertama) "
        r"(?:(?P<conserved>terpelihara)|berubah), walaupun momentum "
        r"(?:(?P<each_particle>setiap zarah)|satu zarah) (?:(?P<individual_changes>berubah)|terpelihara)\?"
    ),
    "zh": (
        r"在(?:(?P<no_external_forces>没有外力作用)|仅合外力为零)的(?:(?P<isolated>孤立)|开放)系统内，"
        r"(?:(?P<two_particles>两)|三)个粒子(?:(?P<mutual_interaction>发生相互作用)|没有相互作用)。"
        r"下列哪项陈述(?:(?P<asks_for_cause>正确解释了为什么)|预言了何时)即使"
        r"(?:(?P<each_particle>每个)|一个)粒子的动量(?:(?P<individual_changes>都发生了变化)|保持不变)，"
        r"(?:(?P<system_total_linear_momentum>系统的总线动量)|第一个粒子的动量)"
        r"(?:(?P<conserved>依然保持守恒)|发生变化)？"
    ),
}


def _parse_questions(prompt: object) -> dict:
    if not isinstance(prompt, dict) or set(prompt) != set(LANGS):
        raise ValueError("BSA342_COMPLETE_THIRD_LAW_PROMPT_LOCALES_REQUIRED")
    questions = {}
    for locale, grammar in _GRAMMARS.items():
        sentence = prompt[locale]
        match = re.fullmatch(grammar, sentence) if isinstance(sentence, str) else None
        if match is None:
            raise ValueError("BSA342_UNSUPPORTED_COMPLETE_THIRD_LAW_PROMPT")
        questions[locale] = {claim: value is not None for claim, value in match.groupdict().items()}
    if any(not all(question.values()) for question in questions.values()):
        raise ValueError("BSA342_PROMPT_DISAGREES_WITH_ISOLATED_PAIR_QUESTION")
    return questions


def _derive_physics() -> dict:
    # Coefficients of the mutual force on particle 1 and each external force.
    # The cancellation is pointwise, so the law also holds for varying forces.
    rates = _derive_rate()
    if rates != {"particle1Rate": [1, 1, 0], "particle2Rate": [-1, 0, 1], "systemRate": [0, 1, 1]}:
        raise ValueError("BSA342_SYSTEM_RATE_MUST_EQUAL_NET_EXTERNAL_FORCE")

    zero = (F(0), F(0))
    first = ((F(5, 3), F(3)), ((F(2), F(-5, 2)), (F(1, 2), F(2))), (F(3, 4), F(-7, 5)))
    second = ((F(4), F(7, 2)), ((F(-3, 2), F(2)), (F(2), F(0))), (F(-2, 3), F(5, 4)))
    dt = F(2, 3)
    isolated = [_evolve(*first, (zero, zero), dt), _evolve(*second, (zero, zero), F(4, 7))]
    for pair in isolated:
        impulse = tuple(F(x) * F(pair["duration"]) for x in pair["mutualForceOnParticle1"])
        changes = [tuple(map(F, change)) for change in pair["particleMomentumChanges"]]
        if (not any(impulse) or changes != [impulse, tuple(-x for x in impulse)]
                or pair["systemMomentumBefore"] == ["0", "0"]
                or pair["systemMomentumBefore"] != pair["systemMomentumAfter"]):
            raise ValueError("BSA342_CHANGING_INDIVIDUAL_MOMENTA_AND_CONSTANT_TOTAL_NOT_DERIVED")

    idle = _evolve(first[0], first[1], zero, (zero, zero), dt)
    external = (F(2), F(-1, 3))
    unbalanced = _evolve(*first, (zero, external), dt)
    balanced = _evolve(*first, (external, tuple(-x for x in external)), dt)
    total_change = tuple(F(b) - F(a) for a, b in zip(
        unbalanced["systemMomentumBefore"], unbalanced["systemMomentumAfter"], strict=True,
    ))
    if (idle["particleMomentumChanges"] != [["0", "0"], ["0", "0"]]
            or idle["systemMomentumBefore"] != idle["systemMomentumAfter"]
            or total_change != tuple(x * dt for x in external)
            or balanced["externalForces"] != [list(map(str, external)), [str(-x) for x in external]]
            or balanced["systemMomentumBefore"] != balanced["systemMomentumAfter"]):
        raise ValueError("BSA342_INTERACTION_AND_EXTERNAL_FORCE_CONTROLS_NOT_DERIVED")
    return {
        "vectorRateCoefficients": rates, "isolatedPairs": isolated, "zeroInteractionControl": idle,
        "unbalancedExternalForceControl": unbalanced, "balancedNonzeroExternalForcesControl": balanced,
    }


def independently_prove_third_law_prompt_meaning(*, source_pdf: Path, candidate_path: Path) -> dict:
    if any(path.is_symlink() or not path.is_file() for path in (source_pdf, candidate_path)):
        raise ValueError("BSA342_SOURCE_BINDING_MISMATCH_EXACT_SERWAY_AND_V20_REQUIRED")
    raw = candidate_path.read_bytes()
    if sha256(raw).hexdigest() != _CANDIDATE_SHA or sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA:
        raise ValueError("BSA342_SOURCE_BINDING_MISMATCH_EXACT_SERWAY_AND_V20_REQUIRED")
    package = json.loads(raw)
    activities = package["activities"]
    if len(activities) != 18:
        raise ValueError("BSA342_FROZEN_FIFTH_ACTIVITY_REQUIRED")
    activity = activities[_POSITION - 1]
    if activity["id"] != _ACTIVITY or activity["type"] != "mcq":
        raise ValueError("BSA342_FROZEN_FIFTH_ACTIVITY_REQUIRED")
    prompt = activity.get(_SURFACE)
    questions = _parse_questions(prompt)
    physics = _derive_physics()

    axioms = _source_axioms(source_pdf, _SOURCE_SHA)
    if any(axioms.get(premise, 0) < count for premise, count in _PREMISES.items()):
        raise ValueError("BSA342_ORIGINAL_MUTUAL_FORCE_PREMISES_REQUIRED")
    pages = extract_pages(source_pdf)
    page_one = " ".join(pages[0].casefold().split()) if pages else ""
    if "equal in magnitude" not in page_one or "opposite in direction" not in page_one:
        raise ValueError("BSA342_ORIGINAL_MUTUAL_FORCE_CLAUSE_REQUIRED")
    anchor, = _source_activity_anchors(pages=pages, activities=[activity])
    if (anchor.get("activityId") != _ACTIVITY or anchor.get("uniquePagePassageLocated") is not True
            or type(anchor.get("physicalPage")) is not int or anchor["physicalPage"] != 1
            or not SHA.fullmatch(str(anchor.get("passageSha256")))):
        raise ValueError("BSA342_ORIGINAL_THIRD_LAW_SOURCE_ANCHOR_REQUIRED")
    if (sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA
            or sha256(candidate_path.read_bytes()).hexdigest() != _CANDIDATE_SHA):
        raise ValueError("BSA342_SOURCE_BINDING_MISMATCH_SOURCE_OR_CANDIDATE_CHANGED_DURING_PROOF")

    queue = plan_full_semantic_proofs(package=package, source_sha256=_SOURCE_SHA)
    hits = [task for task in queue["tasks"] if task["activityId"] == _ACTIVITY
            and task["kind"] == _KIND and task["surfacePath"] == _SURFACE]
    if queue["taskCount"] != 429 or len(hits) != 1 or hits[0]["surfaceSha256"] != _digest(prompt):
        raise ValueError("BSA342_CANONICAL_THIRD_LAW_PROMPT_MEANING_TASK_NOT_REDERIVED")
    return {
        **hits[0], "sourceSha256": _SOURCE_SHA, "candidateSha256": _CANDIDATE_SHA,
        "sourcePageIndex": anchor["physicalPage"], "sourcePassageSha256": anchor["passageSha256"],
        "sourcePhysicsPremisesSha256": _digest({premise: axioms[premise] for premise in _PREMISES}),
        "localeQuestions": questions, "exactVectorModels": physics,
        "academicTaskAccepted": False, "completeAcademicProofGatesStillOpen": 90,
        "newProviderCalls": 0, "publicationAuthorized": False,
    }
