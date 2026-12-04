"""Original-source trilingual proof of the complete MCQ09 explanation."""
from __future__ import annotations

from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path
import re

from app_generator.validation.full_semantic_proof_queue import LANGS, SHA, plan_full_semantic_proofs
from app_generator.validation.section91_conservation_derivation_explanation_proof import _add, _evolve
from app_generator.validation.section91_formal_physics import _CANDIDATE_SHA, _SOURCE_SHA, _digest
from app_generator.validation.section91_spring_buffer_explanation_proof import (
    _ACTIVITY, independently_prove_spring_buffer_explanation,
)

_POSITION = 9
_KIND = "TRILINGUAL_MEANING_EQUIVALENCE"
_SURFACE = "explanation"

# These grammars cover the entire frozen learner-facing surface. The named
# groups distinguish claims that could change independently in a translation.
_GRAMMARS = {
    "en": (
        r"Section 9\.1 emphasizes two essential differences between kinetic energy and linear momentum: "
        r"directionality \(kinetic energy is a (?:(?P<energy_scalar>scalar)|vector), linear momentum is a "
        r"(?:(?P<momentum_vector>vector)|scalar)\) and transformation capacity\. Kinetic energy "
        r"(?:(?P<energy_can_convert>can)|must) readily convert into "
        r"(?:(?P<potential>potential)|momentum), (?:(?P<thermal>thermal)|linear), or "
        r"(?:(?P<internal>internal)|vector) energy\. However, there is strictly "
        r"(?:(?P<one_momentum_kind>only one kind)|more than one kind) of linear momentum\. Linear momentum "
        r"(?:(?P<no_potential_momentum>cannot)|can) be stored as potential momentum; whenever an object loses "
        r"linear momentum, that momentum is (?:(?P<transfer_to_other_objects>transferred directly to other objects)|destroyed) "
        r"through (?:(?P<interaction_forces>interaction forces)|energy conversion) in accordance with Newton's "
        r"(?:(?P<second_law>second)|first) and (?:(?P<third_law>third)|first) laws\."
    ),
    "ms": (
        r"Seksyen 9\.1 menekankan dua perbezaan penting antara tenaga kinetik dan momentum linear: "
        r"keberarahan \(tenaga kinetik ialah (?:(?P<energy_scalar>skalar)|vektor), momentum linear ialah "
        r"(?:(?P<momentum_vector>vektor)|skalar)\) dan keupayaan penukaran\. Tenaga kinetik "
        r"(?:(?P<energy_can_convert>boleh)|mesti) bertukar dengan mudah kepada tenaga "
        r"(?:(?P<potential>keupayaan)|momentum), (?:(?P<thermal>terma)|linear), atau "
        r"(?:(?P<internal>dalaman)|vektor)\. Walau bagaimanapun, secara tegasnya "
        r"(?:(?P<one_momentum_kind>hanya ada satu jenis momentum linear sahaja)|ada lebih daripada satu jenis momentum linear)\. "
        r"Momentum linear (?:(?P<no_potential_momentum>tidak boleh)|boleh) disimpan sebagai momentum keupayaan; "
        r"setiap kali sesuatu objek kehilangan momentum linear, momentum tersebut "
        r"(?:(?P<transfer_to_other_objects>dipindahkan secara langsung kepada objek lain)|dimusnahkan) melalui "
        r"(?:(?P<interaction_forces>daya interaksi)|penukaran tenaga) selaras dengan hukum "
        r"(?:(?P<second_law>kedua)|pertama) dan (?:(?P<third_law>ketiga)|pertama) Newton\."
    ),
    "zh": (
        r"第9\.1节强调了动能与线动量之间的两个本质区别：方向性（动能是(?:(?P<energy_scalar>标量)|矢量)，"
        r"线动量是(?:(?P<momentum_vector>矢量)|标量)）和转化能力。动能(?:(?P<energy_can_convert>可以)|必须)轻易地转化为"
        r"(?:(?P<potential>势能)|势动量)、(?:(?P<thermal>热能)|线动量)或(?:(?P<internal>内能)|矢量)。"
        r"然而，严格来说线动量(?:(?P<one_momentum_kind>只有一种)|有多种)。线动量"
        r"(?:(?P<no_potential_momentum>不能)|可以)被储存为势动量；每当一个物体失去线动量时，该动量都会根据牛顿第"
        r"(?:(?P<second_law>二)|一)和第(?:(?P<third_law>三)|一)定律，通过(?:(?P<interaction_forces>相互作用力)|能量转化)"
        r"(?:(?P<transfer_to_other_objects>直接传递给其他物体)|消失)。"
    ),
}


def _parse_meanings(explanation: object) -> dict[str, dict[str, bool]]:
    if not isinstance(explanation, dict) or set(explanation) != set(LANGS):
        raise ValueError("BSA351_COMPLETE_SPRING_BUFFER_EXPLANATION_LOCALES_REQUIRED")
    meanings = {}
    for locale, grammar in _GRAMMARS.items():
        text = explanation[locale]
        match = re.fullmatch(grammar, text) if isinstance(text, str) else None
        if match is None:
            raise ValueError("BSA351_UNSUPPORTED_COMPLETE_SPRING_BUFFER_EXPLANATION")
        meanings[locale] = {claim: value is not None for claim, value in match.groupdict().items()}
    return meanings


def _compression(masses: tuple, velocities: tuple, duration: F, stiffness: F, resistance: F) -> dict:
    """Compare peak compression and approach in the same inertial frame."""
    if stiffness <= 0 or resistance < 0:
        raise ValueError("BSA351_PASSIVE_BUFFER_REQUIRES_POSITIVE_STIFFNESS_AND_NONNEGATIVE_RESISTANCE")
    pod_mass, receiver_mass = masses
    pod_velocity, receiver_velocity = velocities
    relative = tuple(pod - receiver for pod, receiver in zip(*velocities, strict=True))
    total_mass = pod_mass + receiver_mass
    reduced_mass = pod_mass * receiver_mass / total_mass
    # Equal final velocities require an impulse of -mu * relative_v on the
    # pod. Use an equivalent average force to integrate that impulse. A
    # finite receiver can retain bulk kinetic energy at compression.
    force_on_pod = tuple(-reduced_mass * x / duration for x in relative)
    zero = (F(0), F(0))
    motion = _evolve(masses, velocities, force_on_pod, (zero, zero), duration)
    impulses = tuple(tuple(map(F, row)) for row in motion["particleMomentumChanges"])
    p_before = (tuple(pod_mass * x for x in pod_velocity), tuple(receiver_mass * x for x in receiver_velocity))
    p_after = tuple(_add(p, j) for p, j in zip(p_before, impulses, strict=True))

    k_before = sum(sum(x * x for x in p) / (2 * mass) for p, mass in zip(p_before, masses, strict=True))
    k_after = sum(sum(x * x for x in p) / (2 * mass) for p, mass in zip(p_after, masses, strict=True))
    # On compression only, both the spring force and the dissipative
    # resistance are proportional to displacement. Integrate each over that
    # displacement. The relative kinetic energy fixes its maximum square.
    compression_squared = reduced_mass * sum(x * x for x in relative) / (stiffness + resistance)
    elastic = stiffness * compression_squared / 2
    dissipated = resistance * compression_squared / 2
    if (tuple(x / pod_mass for x in p_after[0]) != tuple(x / receiver_mass for x in p_after[1])
            or k_after + elastic + dissipated != k_before
            or not all(tuple(x / duration for x in j) == force
                       for j, force in zip(impulses, (force_on_pod, tuple(-x for x in force_on_pod)), strict=True))
            or _add(*p_before) != _add(*p_after)
            or motion["systemMomentumBefore"] != motion["systemMomentumAfter"]):
        raise ValueError("BSA351_COMPRESSION_ENERGY_OR_IMPULSE_BALANCE_FAILED")
    return {
        "motion": motion, "podMomentumBefore": list(map(str, p_before[0])),
        "podMomentumAtCompression": list(map(str, p_after[0])), "initialKineticEnergy": str(k_before),
        "bulkKineticEnergyAtCompression": str(k_after), "elasticPotentialEnergy": str(elastic),
        "dissipatedInternalEnergy": str(dissipated), "maximumCompressionSquared": str(compression_squared),
        "springStiffness": str(stiffness), "loadingResistanceCoefficient": str(resistance),
    }


def _derive_meaning() -> tuple[dict, dict]:
    masses, duration = (F(2), F(3)), F(3, 2)
    pod, rest = (F(3, 2), F(-2)), (F(0), F(0))
    elastic = _compression(masses, (pod, rest), duration, F(5), F(0))
    damped = _compression(masses, (pod, rest), duration, F(2), F(3))
    reverse = _compression(masses, (tuple(-x for x in pod), rest), duration, F(5), F(0))
    co_moving = _compression(masses, (pod, pod), duration, F(5), F(0))
    opposing_velocity = tuple(-masses[0] * x / masses[1] for x in pod)
    stopped = _compression(masses, (pod, opposing_velocity), duration, F(5), F(0))

    zero = ["0", "0"]
    change, received = elastic["motion"]["particleMomentumChanges"]
    reversed_change = reverse["motion"]["particleMomentumChanges"][0]
    transfer = change != zero and _add(tuple(map(F, change)), tuple(map(F, received))) == (0, 0)
    invariant_energy = all(elastic[key] == reverse[key] for key in (
        "initialKineticEnergy", "bulkKineticEnergyAtCompression", "elasticPotentialEnergy",
    ))
    dissipative_conversion = (F(damped["dissipatedInternalEnergy"]) > 0
                              and F(damped["elasticPotentialEnergy"]) < F(elastic["elasticPotentialEnergy"]))
    if (damped["motion"] != elastic["motion"] or co_moving["motion"]["particleMomentumChanges"] != [zero, zero]
            or co_moving["initialKineticEnergy"] != co_moving["bulkKineticEnergyAtCompression"]
            or stopped["podMomentumAtCompression"] != zero or stopped["podMomentumBefore"] == zero
            or elastic["podMomentumAtCompression"] == zero):
        raise ValueError("BSA351_MOMENTUM_TRANSFER_CONTROL_FAILED")

    # p = mv and K = m(v dot v)/2 yield different dimensions under any
    # energy split. The paired impulses account for the entire vector change.
    mass_dim, velocity_dim = (1, 0, 0), (0, 1, -1)
    momentum_dim, energy_dim = _add(mass_dim, velocity_dim), _add(mass_dim, _add(velocity_dim, velocity_dim))
    meaning = {
        "energy_scalar": invariant_energy,
        "momentum_vector": change != zero and tuple(map(F, reversed_change)) == tuple(-F(x) for x in change),
        "energy_can_convert": F(elastic["initialKineticEnergy"]) > F(elastic["bulkKineticEnergyAtCompression"]),
        "potential": F(elastic["elasticPotentialEnergy"]) > 0,
        "thermal": dissipative_conversion,
        "internal": dissipative_conversion,  # Heating is one way to increase internal energy.
        "one_momentum_kind": transfer and momentum_dim != energy_dim,
        "no_potential_momentum": transfer and damped["motion"] == elastic["motion"],
        "transfer_to_other_objects": transfer,
        "interaction_forces": transfer and elastic["motion"]["mutualForceOnParticle1"] != zero,
        "second_law": tuple(F(x) / duration for x in change) == tuple(map(F, elastic["motion"]["mutualForceOnParticle1"])),
        "third_law": transfer,
    }
    if not all(meaning.values()):
        raise ValueError("BSA351_ENERGY_CONVERSION_AND_MOMENTUM_TRANSFER_NOT_DERIVED")
    return meaning, {
        "elastic": elastic, "damped": damped, "reversed": reverse,
        "coMoving": co_moving, "zeroTotalMomentumAtCompression": stopped,
        "momentumDimension": momentum_dim, "energyDimension": energy_dim,
    }


def independently_prove_spring_buffer_explanation_meaning(*, source_pdf: Path, candidate_path: Path) -> dict:
    if any(path.is_symlink() or not path.is_file() for path in (source_pdf, candidate_path)):
        raise ValueError("BSA351_SOURCE_BINDING_MISMATCH_EXACT_SERWAY_AND_V20_REQUIRED")
    raw = candidate_path.read_bytes()
    if sha256(raw).hexdigest() != _CANDIDATE_SHA or sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA:
        raise ValueError("BSA351_SOURCE_BINDING_MISMATCH_EXACT_SERWAY_AND_V20_REQUIRED")
    package = json.loads(raw)
    activities = package["activities"]
    if len(activities) != 18 or activities[_POSITION - 1]["id"] != _ACTIVITY:
        raise ValueError("BSA351_FROZEN_NINTH_ACTIVITY_REQUIRED")
    explanation = activities[_POSITION - 1][_SURFACE]
    meanings = _parse_meanings(explanation)
    derived, models = _derive_meaning()
    if any(meaning != derived for meaning in meanings.values()):
        raise ValueError("BSA351_EXPLANATION_DISAGREES_WITH_ENERGY_AND_IMPULSE_PHYSICS")

    # Reopen the cited Serway passage and source premises through A36's
    # producer. Its science row is distinct from this explanation equivalence.
    science = independently_prove_spring_buffer_explanation(source_pdf=source_pdf, candidate_path=candidate_path)
    queue = plan_full_semantic_proofs(package=package, source_sha256=_SOURCE_SHA)
    hits = [task for task in queue["tasks"] if task["activityId"] == _ACTIVITY
            and task["kind"] == _KIND and task["surfacePath"] == _SURFACE]
    if (queue["taskCount"] != 429 or len(hits) != 1 or hits[0]["surfaceSha256"] != _digest(explanation)
            or hits[0]["surfaceSha256"] != science["surfaceSha256"] or hits[0]["taskId"] == science["taskId"]
            or not SHA.fullmatch(science["sourcePassageSha256"])):
        raise ValueError("BSA351_CANONICAL_SPRING_BUFFER_EXPLANATION_MEANING_TASK_NOT_REDERIVED")
    if (sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA
            or sha256(candidate_path.read_bytes()).hexdigest() != _CANDIDATE_SHA):
        raise ValueError("BSA351_SOURCE_BINDING_MISMATCH_SOURCE_OR_CANDIDATE_CHANGED_DURING_PROOF")
    return {
        **hits[0], "sourceSha256": _SOURCE_SHA, "candidateSha256": _CANDIDATE_SHA,
        "sourcePageIndex": science["sourcePageIndex"], "sourcePassageSha256": science["sourcePassageSha256"],
        "independentScienceWitnessSha256": science["witnessSha256"],
        "localeMeanings": meanings, "derivedMeaning": derived, "exactModels": models,
        "academicTaskAccepted": False, "completeAcademicProofGatesStillOpen": 90,
        "newProviderCalls": 0, "publicationAuthorized": False,
    }
