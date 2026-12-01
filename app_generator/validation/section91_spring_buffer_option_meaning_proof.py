"""Original-source trilingual proof of the complete MCQ09 correct answer."""
from __future__ import annotations

from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path
import re

from app_generator.validation.full_semantic_proof_queue import LANGS, SHA, plan_full_semantic_proofs
from app_generator.validation.section91_formal_physics import _CANDIDATE_SHA, _SOURCE_SHA, _digest
from app_generator.validation.section91_spring_buffer_explanation_meaning_proof import _compression
from app_generator.validation.section91_spring_buffer_explanation_proof import independently_prove_spring_buffer_explanation
from app_generator.validation.section91_spring_buffer_false_options_proof import _ACTIVITY, _OPTIONS_ORDER

_POSITION = 9
_OPTION = "opt-ke-transforms-momentum-transfers"
_KIND = "TRILINGUAL_MEANING_EQUIVALENCE"
_SURFACE = "answerKey/options/0/label"

_GRAMMARS = {
    "en": (
        r"(?:(?P<kinetic_energy>Kinetic energy)|Linear momentum) transforms into "
        r"(?:(?P<elastic_potential_energy>elastic potential energy)|thermal energy) stored in the "
        r"(?:(?P<storage_in_spring>spring)|guide rail), whereas "
        r"(?:(?P<linear_momentum>linear momentum)|kinetic energy) "
        r"(?:(?P<no_potential_momentum>cannot)|can) transform into potential forms and is "
        r"(?:(?P<transfer_to_rail>transferred to the guide rail system)|retained by the pod|transferred from the guide rail system) "
        r"through (?:(?P<contact_force>contact forces)|energy conversion)\."
    ),
    "ms": (
        r"(?:(?P<kinetic_energy>Tenaga kinetik)|Momentum linear) berubah menjadi "
        r"(?:(?P<elastic_potential_energy>tenaga keupayaan kenyal)|tenaga terma) yang tersimpan di dalam "
        r"(?:(?P<storage_in_spring>spring)|rel panduan), manakala "
        r"(?:(?P<linear_momentum>momentum linear)|tenaga kinetik) "
        r"(?:(?P<no_potential_momentum>tidak boleh)|boleh) bertukar menjadi bentuk keupayaan dan "
        r"(?:(?P<transfer_to_rail>dipindahkan ke sistem rel panduan)|kekal di dalam pod|dipindahkan dari sistem rel panduan) "
        r"melalui (?:(?P<contact_force>daya sentuhan)|penukaran tenaga)\."
    ),
    "zh": (
        r"(?:(?P<kinetic_energy>动能)|线动量)转化为储存在(?:(?P<storage_in_spring>弹簧)|导轨)中的"
        r"(?:(?P<elastic_potential_energy>弹性势能)|热能)，而(?:(?P<linear_momentum>线动量)|动能)"
        r"(?:(?P<no_potential_momentum>不能)|可以)转化为势能形式，它通过"
        r"(?:(?P<contact_force>接触力)|能量转化)(?:(?P<transfer_to_rail>转移到了导轨系统)|留在了对接舱内|从导轨系统转移出来)。"
    ),
}


def _parse_meanings(labels: object) -> dict[str, dict[str, bool]]:
    if not isinstance(labels, dict) or labels.keys() != _GRAMMARS.keys():
        raise ValueError("BSA352_COMPLETE_SPRING_BUFFER_OPTION_LOCALES_REQUIRED")
    meanings = {}
    for locale in LANGS:
        label = labels[locale]
        match = re.fullmatch(_GRAMMARS[locale], label) if isinstance(label, str) else None
        if match is None:
            raise ValueError("BSA352_UNSUPPORTED_COMPLETE_SPRING_BUFFER_OPTION")
        meanings[locale] = {name: token is not None for name, token in match.groupdict().items()}
    return meanings


def _fixed_rail_compression(mass: F, incoming_velocity: F, stiffness: F) -> dict:
    """An ideal spring anchored to the rail, up to the first turning point."""
    if mass <= 0 or incoming_velocity == 0 or stiffness <= 0:
        raise ValueError("BSA352_NONZERO_APPROACH_AND_PASSIVE_SPRING_REQUIRED")
    # x(t) = v0 sin(wt)/w with w^2 = k/m. The exact quarter-cycle endpoint
    # has sin(wt) = 1 and cos(wt) = 0. Only the displacement squared is needed.
    omega_squared = stiffness / mass
    compression_squared = incoming_velocity**2 / omega_squared
    spring_energy = stiffness * compression_squared / 2
    spring_work_on_pod = -stiffness * compression_squared / 2
    initial_kinetic_energy = mass * incoming_velocity**2 / 2
    momentum_before, momentum_at_peak = mass * incoming_velocity, F(0)
    # Integrate the contact forces over the quarter cycle. The opposite
    # impulse reaches the rail and its support, whose displacement is zero
    # in this idealization. The spring stores energy through deformation.
    pod_impulse = mass * incoming_velocity * (F(0) - F(1))
    rail_impulse = mass * incoming_velocity * (F(1) - F(0))
    if (initial_kinetic_energy + spring_work_on_pod != 0 or initial_kinetic_energy != spring_energy
            or momentum_before + pod_impulse != momentum_at_peak or momentum_at_peak + rail_impulse != momentum_before
            or pod_impulse + rail_impulse != 0 or incoming_velocity * rail_impulse <= 0):
        raise ValueError("BSA352_FIXED_RAIL_WORK_AND_CONTACT_IMPULSE_NOT_DERIVED")
    return {
        "mass": str(mass), "incomingVelocity": str(incoming_velocity), "springStiffness": str(stiffness),
        "maximumCompressionSquared": str(compression_squared), "initialPodKineticEnergy": str(initial_kinetic_energy),
        "springPotentialEnergy": str(spring_energy), "springWorkOnPod": str(spring_work_on_pod),
        "initialPodMomentum": str(momentum_before), "podMomentumAtCompression": str(momentum_at_peak),
        "contactImpulseOnPod": str(pod_impulse), "contactImpulseOnRailSystem": str(rail_impulse),
    }


def _derive_meaning() -> tuple[dict, dict]:
    fixed = _fixed_rail_compression(F(3), F(2), F(12))
    reversed_case = _fixed_rail_compression(F(3), F(-2), F(12))
    softer = _fixed_rail_compression(F(3), F(2), F(3))
    # A free, finite rail can move with the pod at peak compression. With
    # damping, the same impulse can accompany a different split of energy.
    masses = (F(2), F(3))
    velocities = ((F(3, 2), F(0)), (F(0), F(0)))
    elastic = _compression(masses, velocities, F(1), F(5), F(0))
    damped = _compression(masses, velocities, F(1), F(2), F(3))
    impulse = F(fixed["contactImpulseOnRailSystem"])
    pod_impulse = F(fixed["contactImpulseOnPod"])
    stored = F(fixed["springPotentialEnergy"])
    transfer = impulse == F(fixed["initialPodMomentum"]) - F(fixed["podMomentumAtCompression"])
    if (stored <= 0 or stored != F(reversed_case["springPotentialEnergy"])
            or impulse != -F(reversed_case["contactImpulseOnRailSystem"]) or impulse != -pod_impulse or not transfer
            or softer["contactImpulseOnRailSystem"] != fixed["contactImpulseOnRailSystem"]
            or F(softer["maximumCompressionSquared"]) <= F(fixed["maximumCompressionSquared"])
            or elastic["podMomentumAtCompression"] == ["0", "0"]
            or F(elastic["bulkKineticEnergyAtCompression"]) <= 0
            or elastic["motion"]["particleMomentumChanges"] != damped["motion"]["particleMomentumChanges"]
            or F(damped["dissipatedInternalEnergy"]) <= 0
            or F(damped["elasticPotentialEnergy"]) >= F(elastic["elasticPotentialEnergy"])):
        raise ValueError("BSA352_MOMENTUM_TRANSFER_AND_ELASTIC_STORAGE_CONTROLS_FAILED")

    meaning = {
        "kinetic_energy": stored == F(fixed["initialPodKineticEnergy"]),
        "elastic_potential_energy": stored == -F(fixed["springWorkOnPod"]),
        "storage_in_spring": stored == F(fixed["springStiffness"]) * F(fixed["maximumCompressionSquared"]) / 2,
        "linear_momentum": impulse != 0 and impulse == -F(reversed_case["contactImpulseOnRailSystem"]),
        "no_potential_momentum": transfer and impulse == -pod_impulse,
        "transfer_to_rail": transfer and impulse == -pod_impulse and impulse != 0,
        "contact_force": pod_impulse != 0 and impulse == -pod_impulse,
    }
    if not all(meaning.values()):
        raise ValueError("BSA352_SPRING_STORAGE_AND_RAIL_TRANSFER_NOT_DERIVED")
    return meaning, {"fixedRail": fixed, "reversedApproach": reversed_case, "softerSpring": softer,
                     "freeElasticRail": elastic, "freeDampedRail": damped}


def independently_prove_spring_buffer_option_meaning(*, source_pdf: Path, candidate_path: Path) -> dict:
    if any(path.is_symlink() or not path.is_file() for path in (source_pdf, candidate_path)):
        raise ValueError("BSA352_SOURCE_BINDING_MISMATCH_EXACT_SERWAY_AND_V20_REQUIRED")
    raw = candidate_path.read_bytes()
    if sha256(raw).hexdigest() != _CANDIDATE_SHA or sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA:
        raise ValueError("BSA352_SOURCE_BINDING_MISMATCH_EXACT_SERWAY_AND_V20_REQUIRED")
    package = json.loads(raw)
    activities = package["activities"]
    if len(activities) != 18 or activities[_POSITION - 1]["id"] != _ACTIVITY:
        raise ValueError("BSA352_FROZEN_NINTH_ACTIVITY_REQUIRED")
    activity = activities[_POSITION - 1]
    key = activity["answerKey"]
    options = key["options"]
    if (activity["type"] != "mcq" or key["correct"] != _OPTION
            or [option["id"] for option in options] != [_OPTION, *_OPTIONS_ORDER]):
        raise ValueError("BSA352_FROZEN_CORRECT_SPRING_BUFFER_OPTION_REQUIRED")
    labels = options[0]["label"]
    meanings = _parse_meanings(labels)
    derived, models = _derive_meaning()
    if any(meaning != derived for meaning in meanings.values()):
        raise ValueError("BSA352_OPTION_MEANING_DISAGREES_WITH_SPRING_STORAGE_AND_RAIL_IMPULSE")

    # Reopen the original Serway premises and the frozen prompt establishing
    # the pod's stop at maximum deflection. A36's row covers the explanation.
    science = independently_prove_spring_buffer_explanation(source_pdf=source_pdf, candidate_path=candidate_path)
    queue = plan_full_semantic_proofs(package=package, source_sha256=_SOURCE_SHA)
    hits = [task for task in queue["tasks"] if task["activityId"] == _ACTIVITY
            and task["kind"] == _KIND and task["surfacePath"] == _SURFACE]
    if (queue["taskCount"] != 429 or len(hits) != 1 or hits[0]["surfaceSha256"] != _digest(labels)
            or hits[0]["taskId"] == science["taskId"] or not SHA.fullmatch(science["sourcePassageSha256"])):
        raise ValueError("BSA352_CANONICAL_SPRING_BUFFER_OPTION_MEANING_TASK_NOT_REDERIVED")
    if (sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA
            or sha256(candidate_path.read_bytes()).hexdigest() != _CANDIDATE_SHA):
        raise ValueError("BSA352_SOURCE_BINDING_MISMATCH_SOURCE_OR_CANDIDATE_CHANGED_DURING_PROOF")
    return {
        **hits[0], "optionId": _OPTION, "sourceSha256": _SOURCE_SHA, "candidateSha256": _CANDIDATE_SHA,
        "sourcePageIndex": science["sourcePageIndex"], "sourcePassageSha256": science["sourcePassageSha256"],
        "independentScienceWitnessSha256": science["witnessSha256"],
        "localeMeanings": meanings, "derivedMeaning": derived, "exactModels": models,
        "academicTaskAccepted": False, "completeAcademicProofGatesStillOpen": 90,
        "newProviderCalls": 0, "publicationAuthorized": False,
    }
