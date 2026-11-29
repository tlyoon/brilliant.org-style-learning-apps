"""Exact source-bound science for the Interactive 09 matching explanation."""
from __future__ import annotations

from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path

from app_generator.runtime.v3_selected_textbook_scientific_provenance import _source_activity_anchors
from app_generator.validation.full_semantic_proof_queue import LANGS, SHA, plan_full_semantic_proofs
from app_generator.validation.section91_formal_physics import (
    _CANDIDATE_SHA, _SOURCE_SHA, _digest, _source_axioms,
)
from app_generator.validation.source_passages import extract_pages

_POSITION = 18
_ACTIVITY = "act-int-09-mechanics-models-match"
_KIND = "COMPLETE_SCIENTIFIC_MEANING"
_SURFACE = "explanation"
_LOCALES = {
    "prompt": "7dc63ce62697d07e344ce8b30bc369a6cbde8f2042e35116ba72aa0e707e0a8a",
    "explanation": "6444690b0b01172ec6591ca52e96273b6c068f7d029fa5d47340039fa04511a5",
    "items": {
        "item-rate-of-change": "7a977b87665378889605e7d6a40e12dcff6ddde179d37f13e74101ea5bc06e9c",
        "item-vector-no-transform": "ebfb2637b9c76b0954462c4c621bb9054c7ac028c4b78c5c20a78a500af813e2",
        "item-scalar-transforms": "8cc77baa9d8701741a85731bbd461b0e982b17360f8b56779c64f35e69c81595",
    },
    "targets": {
        "target-force": "c29af2462fd2c2b25fcfb85b967b6d72987676332a4a9027292eb694c8d7ea2e",
        "target-momentum": "25ecf774b66feca347956a25f3f340c309db96fb7b813b5a4b4401b514a54f0a",
        "target-energy": "cf95cafa957beb03f097811049ea8a9ce8ee3d45fdc1443587ea724fa0397747",
    },
}
_PREMISES = (
    "linear momentum is a vector", "defined to be the product of the mass and velocity",
    "dimensions ml/t", "time rate of change of the linear momentum", "third law",
    "kinetic energy can transform", "only one type of linear momentum",
)
_ZERO = (F(0), F(0))


def _scale(scalar, vector):
    return tuple(scalar * component for component in vector)


def _add(left, right):
    return tuple(a + b for a, b in zip(left, right))


def _norm_squared(vector):
    return sum(component**2 for component in vector)


def _particle(mass, velocity):
    return _scale(mass, velocity), mass * _norm_squared(velocity) / 2


def _conversion_model(masses, axis, drift, closing_speed, omega) -> dict:
    """Use a closed pair with a massless spring or a perfectly inelastic contact.

    During spring contact the compression x satisfies x'' = -omega²*x.
    At first contact x=0 and x'=closing_speed. A quarter period later
    x=closing_speed/omega, x'=0 and x''=-omega*closing_speed.
    """
    m1, m2 = masses
    if (any(type(value) is not F for value in (*masses, *axis, *drift, closing_speed, omega))
            or len(axis) != 2 or len(drift) != 2 or _norm_squared(axis) != 1
            or min(m1, m2, closing_speed, omega) <= 0):
        raise ValueError("BSA330_EXACT_POSITIVE_PAIR_AND_UNIT_AXIS_REQUIRED")
    total_mass = m1 + m2
    reduced_mass = m1 * m2 / total_mass
    shares = (m2 / total_mass, -m1 / total_mass)
    velocities = tuple(_add(drift, _scale(share * closing_speed, axis)) for share in shares)
    (p1, k1), (p2, k2) = (_particle(mass, v) for mass, v in zip(masses, velocities))
    reversed_p, reversed_k = _particle(m1, _scale(-1, velocities[0]))
    total_momentum = _add(p1, p2)
    kinetic_before = k1 + k2

    stiffness = reduced_mass * omega**2
    compression = closing_speed / omega
    spring_force = _scale(-stiffness * compression, axis)
    relative_acceleration = -omega * closing_speed
    rates = tuple(_scale(mass * share * relative_acceleration, axis)
                  for mass, share in zip(masses, shares))
    spring_energy = stiffness * compression**2 / 2
    at_compression = tuple(_particle(mass, drift)[0] for mass in masses)
    # A separate inelastic contact ends at the velocity fixed by the
    # incoming total momentum, with the kinetic loss entering internal energy.
    stuck_velocity = _scale(1 / total_mass, total_momentum)
    stuck_momentum, kinetic_after = _particle(total_mass, stuck_velocity)
    internal_energy_gain = kinetic_before - kinetic_after
    if (p1 == _ZERO or reversed_p != _scale(-1, p1) or reversed_k != k1
            or rates != (spring_force, _scale(-1, spring_force)) or spring_force == _ZERO
            or stuck_velocity != drift or stuck_momentum != total_momentum
            or _add(*at_compression) != total_momentum or at_compression == (p1, p2)
            or spring_energy != reduced_mass * closing_speed**2 / 2
            or internal_energy_gain != spring_energy or internal_energy_gain <= 0):
        raise ValueError("BSA330_FORCE_MOMENTUM_AND_ENERGY_DISTINCTIONS_NOT_DERIVED")
    return {
        "particleMomentumAtZeroSpringForce": list(map(str, p1)),
        "particleMomentumUnderVelocityReversal": list(map(str, reversed_p)),
        "particleMomentumAtMaximumCompression": list(map(str, at_compression[0])),
        "particleMomentumRateAtMaximumCompression": list(map(str, rates[0])),
        "forceAtMaximumCompression": list(map(str, spring_force)),
        "totalMomentumBefore": list(map(str, total_momentum)),
        "totalMomentumAtMaximumCompression": list(map(str, _add(*at_compression))),
        "totalMomentumAfterSticking": list(map(str, stuck_momentum)),
        "kineticEnergyBefore": str(kinetic_before), "kineticEnergyAtCommonVelocity": str(kinetic_after),
        "springPotentialEnergyGain": str(spring_energy), "inelasticInternalEnergyGain": str(internal_energy_gain),
        "particleKineticEnergyBefore": str(k1), "particleKineticEnergyUnderVelocityReversal": str(reversed_k),
    }


def _physics() -> dict:
    models = [
        _conversion_model((F(2), F(3)), (F(3, 5), F(4, 5)), _ZERO, F(5, 2), F(3, 2)),
        _conversion_model((F(3, 2), F(7, 3)), (F(-4, 5), F(3, 5)),
                          (F(2, 3), F(-5, 4)), F(7, 3), F(5, 4)),
    ]
    if models[0]["particleMomentumAtMaximumCompression"] != ["0", "0"]:
        raise ValueError("BSA330_NONZERO_FORCE_AT_ZERO_MOMENTUM_CONTROL_FAILED")
    # Exponents of mass, length and time. mv and mv² use different
    # powers of velocity, and a time derivative subtracts one from T.
    mass, velocity = (1, 0, 0), (0, 1, -1)
    momentum = _add(mass, velocity)
    force = _add(momentum, (0, 0, -1))
    energy = _add(mass, _scale(2, velocity))
    if len({momentum, force, energy}) != 3:
        raise ValueError("BSA330_DISTINCT_QUANTITY_DIMENSIONS_REQUIRED")
    return {
        "exactPairModels": models,
        "dimensionsMLT": {"force": list(force), "momentum": list(momentum), "energy": list(energy)},
        "derivedPlacements": {
            "item-rate-of-change": "target-force",
            "item-vector-no-transform": "target-momentum",
            "item-scalar-transforms": "target-energy",
        },
    }


def _locale_digest(value: object) -> str:
    if (not isinstance(value, dict) or set(value) != set(LANGS)
            or any(not isinstance(text, str) or not text.strip() for text in value.values())):
        raise ValueError("BSA330_FROZEN_TRILINGUAL_MECHANICS_SURFACE_CHANGED")
    return _digest(value)


def _check_surfaces(activity: dict, physics: dict) -> dict:
    interaction = activity["interaction"]
    digests = {key: _locale_digest(activity.get(key)) for key in ("prompt", _SURFACE)}
    for group in ("items", "targets"):
        labels = interaction[group]
        digests[group] = {row["id"]: _locale_digest(row.get("label")) for row in labels}
        if len(digests[group]) != len(labels):
            raise ValueError("BSA330_DUPLICATE_MECHANICS_ITEM_OR_TARGET")
    if digests != _LOCALES:
        raise ValueError("BSA330_FROZEN_TRILINGUAL_MECHANICS_SURFACE_CHANGED")
    placements = interaction["placements"]
    expected = physics["derivedPlacements"]
    actual = {row["itemId"]: row["targetId"] for row in placements}
    if activity.get("interactionMode") != "matching" or len(placements) != len(expected) or actual != expected:
        raise ValueError("BSA330_FROZEN_MATCHES_DISAGREE_WITH_MECHANICS")
    return digests


def independently_check_mechanics_models_witness(proof: dict) -> None:
    body = {key: value for key, value in proof.items() if key != "witnessSha256"}
    if (any(not isinstance(proof.get(key), str) or not SHA.fullmatch(proof[key])
            for key in ("taskId", "activitySha256", "surfaceSha256", "sourcePassageSha256",
                        "sourcePhysicsPremisesSha256"))
            or type(proof.get("sourcePageIndex")) is not int or not 1 <= proof["sourcePageIndex"] <= 3
            or proof.get("sourceSha256") != _SOURCE_SHA or proof.get("candidateSha256") != _CANDIDATE_SHA
            or proof.get("trilingualSurfaceSha256") != _LOCALES
            or proof["surfaceSha256"] != _LOCALES[_SURFACE]
            or _digest(proof.get("physics")) != _digest(_physics())
            or proof.get("academicTaskAccepted") is not False
            or proof.get("completeAcademicProofGatesStillOpen") != 90
            or type(proof.get("newProviderCalls")) is not int or proof["newProviderCalls"] != 0
            or proof.get("publicationAuthorized") is not False or proof.get("witnessSha256") != _digest(body)):
        raise ValueError("BSA330_UNTRUSTED_MECHANICS_MODELS_WITNESS")


def independently_prove_mechanics_models_explanation(*, source_pdf: Path, candidate_path: Path) -> dict:
    if any(path.is_symlink() or not path.is_file() for path in (source_pdf, candidate_path)):
        raise ValueError("BSA330_SOURCE_OR_CANDIDATE_BINDING_MISMATCH")
    raw = candidate_path.read_bytes()
    if sha256(raw).hexdigest() != _CANDIDATE_SHA or sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA:
        raise ValueError("BSA330_SOURCE_OR_CANDIDATE_BINDING_MISMATCH")
    package = json.loads(raw)
    activities = package["activities"]
    if len(activities) != _POSITION or activities[_POSITION - 1].get("id") != _ACTIVITY:
        raise ValueError("BSA330_FROZEN_EIGHTEENTH_ACTIVITY_CHANGED")
    activity = activities[_POSITION - 1]
    physics = _physics()
    surfaces = _check_surfaces(activity, physics)

    axioms = _source_axioms(source_pdf, _SOURCE_SHA)
    if any(axioms.get(premise, 0) < 1 for premise in _PREMISES):
        raise ValueError("BSA330_ORIGINAL_MECHANICS_PREMISES_MISSING")
    anchor, = _source_activity_anchors(pages=extract_pages(source_pdf), activities=[activity])
    if anchor.get("activityId") != _ACTIVITY or anchor.get("uniquePagePassageLocated") is not True:
        raise ValueError("BSA330_ORIGINAL_SOURCE_ANCHOR_MISSING")
    if sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA:
        raise ValueError("BSA330_SOURCE_DOCUMENT_CHANGED_DURING_PROOF")
    if sha256(candidate_path.read_bytes()).hexdigest() != _CANDIDATE_SHA:
        raise ValueError("BSA330_CANDIDATE_CHANGED_DURING_PROOF")

    queue = plan_full_semantic_proofs(package=package, source_sha256=_SOURCE_SHA)
    hits = [row for row in queue["tasks"] if row["activityId"] == _ACTIVITY
            and row["kind"] == _KIND and row["surfacePath"] == _SURFACE]
    if queue["taskCount"] != 429 or len(hits) != 1 or hits[0]["surfaceSha256"] != surfaces[_SURFACE]:
        raise ValueError("BSA330_CANONICAL_EXPLANATION_TASK_NOT_REDERIVED")
    task = hits[0]
    proof = {
        "taskId": task["taskId"], "activitySha256": task["activitySha256"], "surfaceSha256": task["surfaceSha256"],
        "sourceSha256": _SOURCE_SHA, "candidateSha256": _CANDIDATE_SHA,
        "sourcePageIndex": anchor["physicalPage"], "sourcePassageSha256": anchor["passageSha256"],
        "sourcePhysicsPremisesSha256": _digest({key: axioms[key] for key in _PREMISES}),
        "trilingualSurfaceSha256": surfaces, "physics": physics, "academicTaskAccepted": False,
        "completeAcademicProofGatesStillOpen": 90, "newProviderCalls": 0, "publicationAuthorized": False,
    }
    proof["witnessSha256"] = _digest(proof)
    independently_check_mechanics_models_witness(proof)
    return proof
