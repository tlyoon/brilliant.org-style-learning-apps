"""Source-bound meaning of the frozen MCQ08 correct option."""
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
from app_generator.validation.section91_isolated_pair_false_options_proof import _ACTIVITY, _OPTIONS_ORDER

_POSITION = 8
_OPTION = "opt-nadia-momentum-changes"
_KIND = "TRILINGUAL_MEANING_EQUIVALENCE"
_SURFACE = "answerKey/options/0/label"

# These complete-label grammars resolve "external" against the named
# recipient. The frozen prompt asks about Nadia alone during the push.
_GRAMMARS = {
    "en": (
        r"Nadia's momentum (?:(?P<momentum_changes>changes)|remains zero) because "
        r"(?:(?P<leo_exerts_force_on_nadia>Leo exerts)|Nadia exerts) an "
        r"(?:(?P<contact_external_to_nadia>external contact force on her)|internal contact force on her); "
        r"the (?:(?P<net_force_on_nadia>net force on Nadia)|net force on Leo|contact force on Nadia) equals "
        r"(?:(?P<individual_momentum_rate>the time rate of change of her individual momentum)|her instantaneous momentum)\."
    ),
    "ms": (
        r"Momentum Nadia (?:(?P<momentum_changes>berubah)|kekal sifar) kerana "
        r"(?:(?P<leo_exerts_force_on_nadia>Leo mengenakan)|Nadia mengenakan) daya sentuhan "
        r"(?:(?P<contact_external_to_nadia>luar ke atasnya)|dalaman ke atasnya); "
        r"(?:(?P<net_force_on_nadia>daya padu ke atas Nadia)|daya padu ke atas Leo|daya sentuhan ke atas Nadia) "
        r"adalah bersamaan dengan (?:(?P<individual_momentum_rate>kadar perubahan momentum individunya terhadap masa)"
        r"|momentum individunya pada ketika itu)\."
    ),
    "zh": (
        r"纳迪娅的动量(?:(?P<momentum_changes>发生改变)|保持为零)，因为"
        r"(?:(?P<leo_exerts_force_on_nadia>利奥对她)|纳迪娅对利奥)施加了一个"
        r"(?:(?P<contact_external_to_nadia>外在接触力)|内部接触力)；"
        r"(?:(?P<net_force_on_nadia>纳迪娅所受的合力)|利奥所受的合力|纳迪娅所受的接触力)等于"
        r"(?:(?P<individual_momentum_rate>她个人动量对时间的变化率)|她的瞬时动量)。"
    ),
}


def _parse_meanings(labels: object) -> dict[str, dict[str, bool]]:
    if not isinstance(labels, dict) or labels.keys() != _GRAMMARS.keys():
        raise ValueError("BSA349_COMPLETE_ISOLATED_PAIR_OPTION_LOCALES_REQUIRED")
    meanings = {}
    for locale in LANGS:
        label = labels[locale]
        match = re.fullmatch(_GRAMMARS[locale], label) if isinstance(label, str) else None
        if match is None:
            raise ValueError("BSA349_UNSUPPORTED_COMPLETE_ISOLATED_PAIR_OPTION")
        meanings[locale] = {name: token is not None for name, token in match.groupdict().items()}
    return meanings


def _measured_rate(model: dict, particle: int) -> tuple[F, ...]:
    duration = F(model["duration"])
    return tuple(F(delta) / duration for delta in model["particleMomentumChanges"][particle])


def _derive_meaning() -> tuple[dict, dict]:
    # Newton's second law applies separately to each body. In Nadia's
    # one-body subsystem Leo is outside the boundary. Summing the two rates
    # cancels their mutual force by Newton's third law.
    coefficients = _derive_rate()
    zero = (F(0), F(0))
    isolated = (zero, zero)
    masses = (F(2), F(3))
    pushes = ((F(-3), F(0)), (F(5, 2), F(0)))
    durations = (F(1, 2), F(4, 3))
    cases = [_evolve(masses, isolated, push, isolated, duration)
             for push, duration in zip(pushes, durations)]
    no_push = _evolve(masses, isolated, zero, isolated, durations[0])
    external_on_nadia = (F(1, 3), F(0))
    extra_force = _evolve(masses, isolated, pushes[0], (external_on_nadia, zero), durations[0])

    if (coefficients["particle1Rate"] != [1, 1, 0]
            or coefficients["particle2Rate"] != [-1, 0, 1]
            or coefficients["systemRate"] != [0, 1, 1]
            or any(_measured_rate(model, 0) != push
                   or _measured_rate(model, 1) != tuple(-force for force in push)
                   or model["systemMomentumBefore"] != ["0", "0"]
                   or model["systemMomentumAfter"] != ["0", "0"]
                   for model, push in zip(cases, pushes))
            or any(_measured_rate(no_push, particle) != zero for particle in (0, 1))
            or _measured_rate(extra_force, 0) != (pushes[0][0] + external_on_nadia[0], F(0))
            or _measured_rate(extra_force, 0) == pushes[0]
            or tuple(map(F, extra_force["systemMomentumAfter"])) != (
                external_on_nadia[0] * durations[0], F(0))):
        raise ValueError("BSA349_SUBSYSTEM_FORCE_AND_INDIVIDUAL_MOMENTUM_RATE_NOT_DERIVED")

    nadia_rate = _measured_rate(cases[0], 0)
    return {
        "momentum_changes": nadia_rate != zero,
        "leo_exerts_force_on_nadia": nadia_rate == pushes[0],
        "contact_external_to_nadia": coefficients["particle1Rate"][0] == 1 and coefficients["systemRate"][0] == 0,
        "net_force_on_nadia": _measured_rate(extra_force, 0) != pushes[0],
        "individual_momentum_rate": nadia_rate == pushes[0] and nadia_rate != zero,
    }, {
        "vectorRateCoefficients": coefficients, "isolatedPushFromRest": cases,
        "noPush": no_push, "additionalExternalForceOnNadia": extra_force,
    }


def independently_prove_isolated_pair_option_meaning(*, source_pdf: Path, candidate_path: Path) -> dict:
    if any(path.is_symlink() or not path.is_file() for path in (source_pdf, candidate_path)):
        raise ValueError("BSA349_SOURCE_BINDING_MISMATCH_EXACT_SERWAY_AND_V20_REQUIRED")
    raw = candidate_path.read_bytes()
    if sha256(raw).hexdigest() != _CANDIDATE_SHA or sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA:
        raise ValueError("BSA349_SOURCE_BINDING_MISMATCH_EXACT_SERWAY_AND_V20_REQUIRED")
    package = json.loads(raw)
    activities = package["activities"]
    if len(activities) != 18 or activities[_POSITION - 1]["id"] != _ACTIVITY:
        raise ValueError("BSA349_FROZEN_EIGHTH_ACTIVITY_REQUIRED")
    activity = activities[_POSITION - 1]
    key = activity["answerKey"]
    options = key["options"]
    if (activity["type"] != "mcq" or key["correct"] != _OPTION
            or [option["id"] for option in options] != [_OPTION, *_OPTIONS_ORDER]):
        raise ValueError("BSA349_FROZEN_CORRECT_ISOLATED_PAIR_OPTION_REQUIRED")
    labels = options[0]["label"]
    meanings = _parse_meanings(labels)
    derived, models = _derive_meaning()
    if any(meaning != derived for meaning in meanings.values()):
        raise ValueError("BSA349_OPTION_MEANING_DISAGREES_WITH_ISOLATED_PAIR_PHYSICS")

    # Independently reopen the original PDF, the force/momentum premises,
    # and the frozen prompt that supplies the single-astronaut boundary.
    science = independently_prove_isolated_pair_explanation(source_pdf=source_pdf, candidate_path=candidate_path)
    queue = plan_full_semantic_proofs(package=package, source_sha256=_SOURCE_SHA)
    hits = [task for task in queue["tasks"] if task["activityId"] == _ACTIVITY
            and task["kind"] == _KIND and task["surfacePath"] == _SURFACE]
    if (queue["taskCount"] != 429 or len(hits) != 1 or hits[0]["surfaceSha256"] != _digest(labels)
            or not SHA.fullmatch(science["sourcePassageSha256"])):
        raise ValueError("BSA349_CANONICAL_ISOLATED_PAIR_OPTION_MEANING_TASK_NOT_REDERIVED")
    if (sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA
            or sha256(candidate_path.read_bytes()).hexdigest() != _CANDIDATE_SHA):
        raise ValueError("BSA349_SOURCE_BINDING_MISMATCH_SOURCE_OR_CANDIDATE_CHANGED_DURING_PROOF")
    return {
        **hits[0], "optionId": _OPTION, "sourceSha256": _SOURCE_SHA, "candidateSha256": _CANDIDATE_SHA,
        "sourcePageIndex": science["sourcePageIndex"], "sourcePassageSha256": science["sourcePassageSha256"],
        "independentScienceWitnessSha256": science["witnessSha256"],
        "localeMeanings": meanings, "derivedMeaning": derived, "exactVectorModels": models,
        "academicTaskAccepted": False, "completeAcademicProofGatesStillOpen": 90,
        "newProviderCalls": 0, "publicationAuthorized": False,
    }
