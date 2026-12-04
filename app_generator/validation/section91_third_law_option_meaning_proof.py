"""Original Serway proof of the complete MCQ05 correct-answer label."""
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
from app_generator.validation.section91_third_law_explanation_proof import _ACTIVITY, _PROMPT, _locales
from app_generator.validation.source_passages import extract_pages

_POSITION = 5
_KIND = "TRILINGUAL_MEANING_EQUIVALENCE"
_SURFACE = "answerKey/options/0/label"
_PREMISES = {
    "third law": 3,
    "isolated system": 3,
    "time rate of change of the linear momentum": 1,
    "defined to be the product of the mass and velocity": 1,
}
_GRAMMARS = {
    "en": (
        r"The (?:(?P<internal>internal)|external) forces form an "
        r"(?:(?P<mutual_pair>action-reaction pair)|unrelated pair) that are "
        r"(?:(?P<equal_magnitude>equal)|unequal) and (?:(?P<opposed>opposite)|parallel), "
        r"(?:(?P<consequence>so)|although) the (?:(?P<vector_sum>sum)|sum of the magnitudes) of the "
        r"(?:(?P<time_rates>time rates of change of momentum)|momenta) of the "
        r"(?:(?P<both_particles>two particles)|first particle) is (?:(?P<zero>zero)|nonzero)\."
    ),
    "ms": (
        r"Daya (?:(?P<internal>dalaman)|luaran) membentuk pasangan "
        r"(?:(?P<mutual_pair>tindakan-tindak balas)|tidak berkaitan) yang "
        r"(?:(?P<equal_magnitude>sama magnitud)|berbeza magnitud) dan "
        r"(?:(?P<opposed>bertentangan arah)|searah), (?:(?P<consequence>jadi)|walaupun) "
        r"(?:(?P<vector_sum>jumlah)|jumlah magnitud) "
        r"(?:(?P<time_rates>kadar perubahan momentum terhadap masa)|momentum) bagi "
        r"(?:(?P<both_particles>kedua-dua zarah)|zarah pertama) adalah (?:(?P<zero>sifar)|bukan sifar)\."
    ),
    "zh": (
        r"(?:(?P<internal>内部)|外部)相互作用力构成(?:(?P<equal_magnitude>大小相等)|大小不等)、"
        r"(?:(?P<opposed>方向相反)|方向相同)的(?:(?P<mutual_pair>作用力与反作用力对)|一对无关的力)，"
        r"(?:(?P<consequence>因此)|尽管)(?:(?P<both_particles>两粒子)|第一个粒子)"
        r"(?:(?P<time_rates>动量随时间变化率)|动量)的(?:(?P<vector_sum>矢量和)|大小之和)"
        r"为(?:(?P<zero>零)|非零)。"
    ),
}


def _parse_meanings(labels: object) -> dict:
    if not isinstance(labels, dict) or set(labels) != set(LANGS):
        raise ValueError("BSA341_COMPLETE_THIRD_LAW_OPTION_LOCALES_REQUIRED")
    meanings = {}
    for locale, grammar in _GRAMMARS.items():
        label = labels[locale]
        match = re.fullmatch(grammar, label) if isinstance(label, str) else None
        if match is None:
            raise ValueError("BSA341_UNSUPPORTED_COMPLETE_THIRD_LAW_OPTION_MEANING")
        meanings[locale] = {claim: value is not None for claim, value in match.groupdict().items()}
    return meanings


def _model_rates(case: dict) -> tuple:
    duration = F(case["duration"])
    return tuple(tuple(F(x) / duration for x in delta) for delta in case["particleMomentumChanges"])


def _derive_meaning() -> tuple[dict, dict]:
    coefficients = _derive_rate()
    if coefficients != {"particle1Rate": [1, 1, 0], "particle2Rate": [-1, 0, 1], "systemRate": [0, 1, 1]}:
        raise ValueError("BSA341_INTERNAL_FORCE_MUST_CANCEL_FROM_SYSTEM_RATE")
    zero = (F(0), F(0))
    isolated = (zero, zero)
    first = ((F(2), F(7, 3)), ((F(1), F(0)), (F(1, 3), F(-1))), (F(3, 2), F(-2)))
    second = ((F(3, 2), F(4)), (zero, (F(-1, 3), F(2))), (F(-5, 4), F(-3)))
    pairs = [_evolve(*first, isolated, F(2, 3)), _evolve(*second, isolated, F(5, 7))]
    norms = []
    for case, force in zip(pairs, (first[2], second[2]), strict=True):
        rate1, rate2 = _model_rates(case)
        size1 = sum(x * x for x in rate1)
        size2 = sum(x * x for x in rate2)
        if (rate1 != force or rate2 != tuple(-x for x in force) or not size1 == size2 > 0
                or case["systemMomentumBefore"] == ["0", "0"]
                or case["systemMomentumBefore"] != case["systemMomentumAfter"]):
            raise ValueError("BSA341_OPPOSING_NONZERO_RATES_NOT_DERIVED")
        norms.append(str(size1))

    # Add twice the mutual force to particle 2 from outside the system. Its
    # net force now points in the same direction as particle 1's and has the
    # same magnitude. Equal magnitudes alone would not imply cancellation.
    force = first[2]
    added = tuple(2 * x for x in force)
    external = _evolve(*first, (zero, added), F(2, 3))
    rates = _model_rates(external)
    if (rates != (force, force) or tuple(map(sum, zip(*rates, strict=True))) != added
            or external["systemMomentumBefore"] == external["systemMomentumAfter"]):
        raise ValueError("BSA341_EXTERNAL_FORCE_AND_DIRECTION_CONTROL_NOT_DERIVED")

    rate1, rate2 = _model_rates(pairs[0])
    # The coefficient sum applies componentwise at each instant, even for
    # time-dependent internal forces. The cases distinguish zero vector sum
    # from either individual rate, a sum of magnitudes, or total momentum.
    return {
        "internal": coefficients["systemRate"][0] == 0,
        "mutual_pair": coefficients["particle1Rate"][0] == -coefficients["particle2Rate"][0],
        "equal_magnitude": sum(x * x for x in rate1) == sum(x * x for x in rate2),
        "opposed": rate2 == tuple(-x for x in rate1),
        "consequence": coefficients["systemRate"] == [0, 1, 1],
        "vector_sum": all(F(value) > 0 for value in norms),
        "time_rates": pairs[0]["systemMomentumBefore"] != ["0", "0"],
        "both_particles": any(rate1) and any(rate2),
        "zero": tuple(map(sum, zip(rate1, rate2, strict=True))) == zero,
    }, {"vectorRateCoefficients": coefficients, "isolatedPairs": pairs,
        "squaredIndividualRateMagnitudes": norms, "parallelNetForceControl": external}


def independently_prove_third_law_option_meaning(*, source_pdf: Path, candidate_path: Path) -> dict:
    if any(path.is_symlink() or not path.is_file() for path in (source_pdf, candidate_path)):
        raise ValueError("BSA341_SOURCE_BINDING_MISMATCH_EXACT_SERWAY_AND_V20_REQUIRED")
    raw = candidate_path.read_bytes()
    if sha256(raw).hexdigest() != _CANDIDATE_SHA or sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA:
        raise ValueError("BSA341_SOURCE_BINDING_MISMATCH_EXACT_SERWAY_AND_V20_REQUIRED")
    package = json.loads(raw)
    activities = package["activities"]
    if len(activities) != 18:
        raise ValueError("BSA341_FROZEN_FIFTH_ACTIVITY_REQUIRED")
    activity = activities[_POSITION - 1]
    if activity["id"] != _ACTIVITY or activity["type"] != "mcq":
        raise ValueError("BSA341_FROZEN_FIFTH_ACTIVITY_REQUIRED")
    prompt_hashes = _locales(activity.get("prompt"), _PROMPT)
    key = activity["answerKey"]
    options = key["options"]
    if key["correct"] != "opt-a" or [option["id"] for option in options] != ["opt-a", "opt-b", "opt-c", "opt-d"]:
        raise ValueError("BSA341_FROZEN_CORRECT_THIRD_LAW_OPTION_REQUIRED")
    labels = options[0]["label"]
    meanings = _parse_meanings(labels)
    derived, models = _derive_meaning()
    if not all(derived.values()) or any(meaning != derived for meaning in meanings.values()):
        raise ValueError("BSA341_OPTION_DISAGREES_WITH_ISOLATED_PAIR_MOMENTUM_RATES")

    axioms = _source_axioms(source_pdf, _SOURCE_SHA)
    if any(axioms.get(premise, 0) < count for premise, count in _PREMISES.items()):
        raise ValueError("BSA341_ORIGINAL_MUTUAL_FORCE_PREMISES_REQUIRED")
    pages = extract_pages(source_pdf)
    page_one = " ".join(pages[0].casefold().split()) if pages else ""
    if "equal in magnitude" not in page_one or "opposite in direction" not in page_one:
        raise ValueError("BSA341_ORIGINAL_MUTUAL_FORCE_CLAUSE_REQUIRED")
    anchor, = _source_activity_anchors(pages=pages, activities=[activity])
    if (anchor.get("activityId") != _ACTIVITY or anchor.get("uniquePagePassageLocated") is not True
            or type(anchor.get("physicalPage")) is not int or anchor["physicalPage"] != 1
            or not SHA.fullmatch(str(anchor.get("passageSha256")))):
        raise ValueError("BSA341_ORIGINAL_THIRD_LAW_SOURCE_ANCHOR_REQUIRED")
    if (sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA
            or sha256(candidate_path.read_bytes()).hexdigest() != _CANDIDATE_SHA):
        raise ValueError("BSA341_SOURCE_BINDING_MISMATCH_SOURCE_OR_CANDIDATE_CHANGED_DURING_PROOF")

    queue = plan_full_semantic_proofs(package=package, source_sha256=_SOURCE_SHA)
    hits = [task for task in queue["tasks"] if task["activityId"] == _ACTIVITY
            and task["kind"] == _KIND and task["surfacePath"] == _SURFACE]
    if queue["taskCount"] != 429 or len(hits) != 1 or hits[0]["surfaceSha256"] != _digest(labels):
        raise ValueError("BSA341_CANONICAL_THIRD_LAW_OPTION_MEANING_TASK_NOT_REDERIVED")
    return {
        **hits[0], "sourceSha256": _SOURCE_SHA, "candidateSha256": _CANDIDATE_SHA,
        "sourcePageIndex": anchor["physicalPage"], "sourcePassageSha256": anchor["passageSha256"],
        "sourcePhysicsPremisesSha256": _digest({premise: axioms[premise] for premise in _PREMISES}),
        "promptLocaleSha256": prompt_hashes, "localeMeanings": meanings,
        "derivedMeaning": derived, "exactVectorModels": models,
        "academicTaskAccepted": False, "completeAcademicProofGatesStillOpen": 90,
        "newProviderCalls": 0, "publicationAuthorized": False,
    }
