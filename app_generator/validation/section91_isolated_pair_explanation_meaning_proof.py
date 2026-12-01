"""Reprove the complete MCQ08 explanation in all three frozen locales."""
from __future__ import annotations

from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path
import re

from app_generator.validation.full_semantic_proof_queue import LANGS, SHA, plan_full_semantic_proofs
from app_generator.validation.section91_conservation_derivation_explanation_proof import _derive_rate, _evolve
from app_generator.validation.section91_formal_physics import _CANDIDATE_SHA, _SOURCE_SHA, _digest
from app_generator.validation.section91_isolated_pair_explanation_proof import independently_prove_isolated_pair_explanation
from app_generator.validation.section91_isolated_pair_false_options_proof import _ACTIVITY

_POSITION = 8
_KIND = "TRILINGUAL_MEANING_EQUIVALENCE"
_SURFACE = "explanation"
_MCQ07_PROMPT_ISOLATION = "MCQ07_MALAY_SERUPA_DOES_NOT_UNAMBIGUOUSLY_STATE_EXACT_EQUAL_KINETIC_ENERGY"

# Full-sentence grammars for this candidate. Captures distinguish claims
# that can change independently, including the system boundary and the rate law.
_GRAMMARS = {
    "en": (
        r"A widespread (?:(?P<individual_conservation_is_a_pitfall>pitfall)|rule) is assuming that because a system is isolated, "
        r"every constituent particle must also keep its momentum constant\. In reality, "
        r"(?:(?P<internal_exchange>internal forces redistribute)|external forces preserve) momentum between system members\. "
        r"When Nadia pushes Leo, (?:(?P<force_on_nadia>Leo exerts)|Nadia exerts) an "
        r"(?:(?P<opposite_equal_force>equal and opposite)|equal and parallel) force on Nadia "
        r"\(Newton's (?:(?P<third_law>third)|first) law\)\. This force constitutes a "
        r"(?:(?P<nonzero_individual_net_force>non-zero net force acting on Nadia alone)|zero net force acting on Nadia alone)\. "
        r"By Newton's (?:(?P<second_law>second)|third) law, this net force dictates the "
        r"(?:(?P<instantaneous_momentum_rate>time rate of change of her linear momentum)|value of her linear momentum), "
        r"causing her momentum to (?:(?P<individual_momentum_changes>change)|remain constant) even while "
        r"the system's total momentum remains strictly (?:(?P<zero_total_momentum>zero)|positive)\."
    ),
    "ms": (
        r"(?:(?P<individual_conservation_is_a_pitfall>Perangkap pemikiran)|Peraturan) yang meluas ialah menganggap bahawa kerana "
        r"sesuatu sistem itu terpencil, setiap zarah juzuk juga mesti mengekalkan momentumnya sebagai malar\. Pada hakikatnya, "
        r"(?:(?P<internal_exchange>daya dalaman mengagihkan semula)|daya luar mengekalkan) momentum antara ahli sistem\. "
        r"Apabila Nadia menolak Leo, (?:(?P<force_on_nadia>Leo mengenakan)|Nadia mengenakan) daya yang sama magnitud dan "
        r"(?:(?P<opposite_equal_force>bertentangan arah)|searah) ke atas Nadia "
        r"\(hukum (?:(?P<third_law>ketiga)|pertama) Newton\)\. Daya ini membentuk daya padu "
        r"(?:(?P<nonzero_individual_net_force>bukan sifar)|sifar) yang bertindak ke atas Nadia secara individu\. "
        r"Menurut hukum (?:(?P<second_law>kedua)|ketiga) Newton, daya padu ini menentukan "
        r"(?:(?P<instantaneous_momentum_rate>kadar perubahan momentum linearnya terhadap masa)|nilai momentum linearnya), "
        r"menyebabkan momentumnya (?:(?P<individual_momentum_changes>berubah)|kekal malar) walaupun "
        r"jumlah momentum sistem kekal (?:(?P<zero_total_momentum>sifar)|positif) dengan tepat\."
    ),
    "zh": (
        r"一个常见的(?:(?P<individual_conservation_is_a_pitfall>误区)|规则)是认为既然一个系统是孤立的，那么其中的每个组成粒子也必须保持其动量不变。"
        r"事实上，(?:(?P<internal_exchange>内力会在系统成员之间重新分配动量)|外力使每个成员的动量保持不变)。"
        r"当纳迪娅推利奥时，(?:(?P<force_on_nadia>利奥对纳迪娅)|纳迪娅对利奥)施加大小相等、"
        r"(?:(?P<opposite_equal_force>方向相反)|方向相同)的反作用力（牛顿第(?:(?P<third_law>三)|一)定律）。"
        r"对纳迪娅单独而言，该力构成了一个(?:(?P<nonzero_individual_net_force>非零)|为零)的合力。"
        r"根据牛顿第(?:(?P<second_law>二)|三)定律，该合力决定了她"
        r"(?:(?P<instantaneous_momentum_rate>线动量对时间的变化率)|线动量的数值)，"
        r"从而使她的动量(?:(?P<individual_momentum_changes>发生改变)|保持不变)，"
        r"尽管系统的总动量严格保持为(?:(?P<zero_total_momentum>零)|正值)。"
    ),
}


def _parse_meanings(explanation: object) -> dict:
    if not isinstance(explanation, dict) or set(explanation) != set(LANGS):
        raise ValueError("BSA348_COMPLETE_ISOLATED_PAIR_EXPLANATION_LOCALES_REQUIRED")
    meanings = {}
    for locale, grammar in _GRAMMARS.items():
        text = explanation[locale]
        match = re.fullmatch(grammar, text) if isinstance(text, str) else None
        if match is None:
            raise ValueError("BSA348_UNSUPPORTED_COMPLETE_ISOLATED_PAIR_EXPLANATION")
        meanings[locale] = {claim: value is not None for claim, value in match.groupdict().items()}
    return meanings


def _derive_meaning() -> tuple[dict, dict]:
    # Coefficients in the independent force vectors (Leo on Nadia, external
    # on Nadia, external on Leo). The pair's internal coefficients cancel at
    # each instant, including a varying push. From rest its total stays zero.
    rates = _derive_rate()
    nadia = rates["particle1Rate"]
    leo = rates["particle2Rate"]
    zero = (F(0), F(0))
    masses, duration = (F(5, 2), F(7, 3)), F(2, 3)
    push = (F(-9, 4), F(0))
    rest = (zero, zero)
    cases = [
        _evolve(masses, rest, push, rest, duration),
        _evolve((F(4), F(3)), rest, (F(5, 3), F(0)), rest, F(3, 5)),
    ]
    no_push = _evolve(masses, rest, zero, rest, duration)
    moving = _evolve(masses, ((F(1), F(0)), (F(1), F(0))), push, rest, duration)
    applied = (F(2), F(0))
    external = _evolve(masses, rest, push, (zero, applied), duration)
    zero_p = ["0", "0"]
    controls_hold = (
        no_push["particleMomentumChanges"] == [zero_p, zero_p]
        and moving["systemMomentumBefore"] == moving["systemMomentumAfter"] != zero_p
        and external["systemMomentumBefore"] == zero_p
        and tuple(map(F, external["systemMomentumAfter"])) == tuple(x * duration for x in applied)
    )
    rate_pairs = [tuple(tuple(F(x) / F(case["duration"]) for x in row)
                        for row in case["particleMomentumChanges"]) for case in cases]
    recipient_rate_matches = all(first == tuple(map(F, case["mutualForceOnParticle1"]))
                                 for (first, _), case in zip(rate_pairs, cases, strict=True))
    opposite_rates = all(first == tuple(-x for x in second) for first, second in rate_pairs)
    changes = all(zero_p not in case["particleMomentumChanges"] for case in cases)
    derived = {
        "individual_conservation_is_a_pitfall": changes,
        "internal_exchange": changes and rates["systemRate"] == [0, 1, 1] and opposite_rates,
        "force_on_nadia": nadia[0] == 1 and recipient_rate_matches,
        "opposite_equal_force": opposite_rates,
        "third_law": (nadia[0], leo[0]) == (1, -1),
        "nonzero_individual_net_force": all(first != zero for first, _ in rate_pairs),
        "second_law": nadia == [1, 1, 0] and leo == [-1, 0, 1] and recipient_rate_matches,
        "instantaneous_momentum_rate": recipient_rate_matches and opposite_rates,
        "individual_momentum_changes": changes,
        "zero_total_momentum": all(case["systemMomentumBefore"] == case["systemMomentumAfter"] == zero_p
                                   for case in cases),
    }
    if not controls_hold or not all(derived.values()):
        raise ValueError("BSA348_INDIVIDUAL_AND_SYSTEM_MOMENTUM_NOT_DERIVED")
    return derived, {
        "vectorRateCoefficients": rates, "isolatedPushFromRest": cases,
        "noPush": no_push, "isolatedCoMovingPair": moving, "externalForceOnLeo": external,
    }


def independently_prove_isolated_pair_explanation_meaning(*, source_pdf: Path, candidate_path: Path) -> dict:
    if any(path.is_symlink() or not path.is_file() for path in (source_pdf, candidate_path)):
        raise ValueError("BSA348_SOURCE_BINDING_MISMATCH_EXACT_SERWAY_AND_V20_REQUIRED")
    raw = candidate_path.read_bytes()
    if sha256(raw).hexdigest() != _CANDIDATE_SHA or sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA:
        raise ValueError("BSA348_SOURCE_BINDING_MISMATCH_EXACT_SERWAY_AND_V20_REQUIRED")
    package = json.loads(raw)
    activities = package["activities"]
    if len(activities) != 18 or activities[_POSITION - 1]["id"] != _ACTIVITY:
        raise ValueError("BSA348_FROZEN_EIGHTH_ACTIVITY_REQUIRED")
    activity = activities[_POSITION - 1]
    explanation = activity[_SURFACE]
    meanings = _parse_meanings(explanation)
    derived, models = _derive_meaning()
    if any(meaning != derived for meaning in meanings.values()):
        raise ValueError("BSA348_EXPLANATION_DISAGREES_WITH_ISOLATED_PAIR_PHYSICS")

    # A35 supplies the original source anchor and force-law premises. Its
    # science task cannot substitute for this distinct translation task.
    science = independently_prove_isolated_pair_explanation(source_pdf=source_pdf, candidate_path=candidate_path)
    queue = plan_full_semantic_proofs(package=package, source_sha256=_SOURCE_SHA)
    hits = [task for task in queue["tasks"] if task["activityId"] == _ACTIVITY
            and task["kind"] == _KIND and task["surfacePath"] == _SURFACE]
    if (queue["taskCount"] != 429 or len(hits) != 1 or hits[0]["surfaceSha256"] != _digest(explanation)
            or hits[0]["surfaceSha256"] != science["surfaceSha256"] or hits[0]["taskId"] == science["taskId"]
            or not SHA.fullmatch(science["sourcePassageSha256"])):
        raise ValueError("BSA348_CANONICAL_ISOLATED_PAIR_EXPLANATION_MEANING_TASK_NOT_REDERIVED")
    if (sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA
            or sha256(candidate_path.read_bytes()).hexdigest() != _CANDIDATE_SHA):
        raise ValueError("BSA348_SOURCE_BINDING_MISMATCH_SOURCE_OR_CANDIDATE_CHANGED_DURING_PROOF")
    return {
        **hits[0], "sourceSha256": _SOURCE_SHA, "candidateSha256": _CANDIDATE_SHA,
        "sourcePageIndex": science["sourcePageIndex"], "sourcePassageSha256": science["sourcePassageSha256"],
        "independentScienceWitnessSha256": science["witnessSha256"],
        "localeMeanings": meanings, "derivedMeaning": derived, "exactVectorModels": models,
        "academicTaskAccepted": False, "completeAcademicProofGatesStillOpen": 90,
        "newProviderCalls": 0, "publicationAuthorized": False,
    }
