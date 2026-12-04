"""Exact source-bound science for the Interactive 05 conservation explanation."""
from __future__ import annotations

from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path

from app_generator.runtime.v3_selected_textbook_scientific_provenance import (
    _source_activity_anchors,
)
from app_generator.validation.full_semantic_proof_queue import SHA, plan_full_semantic_proofs
from app_generator.validation.section91_formal_physics import (
    _CANDIDATE_SHA, _SOURCE_SHA, _digest, _source_axioms,
)
from app_generator.validation.source_passages import extract_pages

_ACTIVITY = "act-int-05-newton-second-law-steps-order"
_POSITION = 14
_PROMPT = {
    "en": "9dd823f66e5b8ccb30f862972c884cb65993fc2328e1f5bba12f14db98deed1d",
    "ms": "1e94b508b0505437ca40d3bfa244ed7e14638befb91356111f075d50d34d20bf",
    "zh": "c10ce32e8f66228a429c8b08cb1ad9c892330b4eaddb0865c236130ac6e21713",
}
_EXPLANATION = {
    "en": "4a4c1ebd420d5a0cdd2a757149d8a5468189533a4b427c03141f4a4673823c0d",
    "ms": "866068e6633ce1bb3d8d671c858b7a4f9916cd48657419cea0bd7cb433cb0ff2",
    "zh": "b3b19ca69d64b670b87ec84b454aecacc7702dbcfe86a9f445fb776121e081bb",
}
_ORDER = ["step-third-law", "step-second-law", "step-sum-derivative", "step-system-constancy"]
_PREMISES = {
    "third law": 1,
    "isolated system": 3,
    "time rate of change of the linear momentum": 1,
    "defined to be the product of the mass and velocity": 1,
}
_KIND = "COMPLETE_SCIENTIFIC_MEANING"
_SURFACE = "explanation"


def _locales(surface: object, expected: dict[str, str]) -> dict[str, str]:
    if (not isinstance(surface, dict) or surface.keys() != expected.keys()
            or any(not isinstance(value, str) or not value.strip() for value in surface.values())):
        raise ValueError("BSA324_COMPLETE_TRILINGUAL_SURFACE_REQUIRED")
    actual = {locale: sha256(value.encode("utf8")).hexdigest() for locale, value in surface.items()}
    if actual != expected:
        raise ValueError("BSA324_FROZEN_EXPLANATION_OR_PROMPT_CHANGED")
    return actual


def _derive_rate() -> dict:
    # Coefficients of the independent vectors (force on particle 1 from 2,
    # external force on 1, external force on 2), valid at each instant.
    rate1 = (1, 1, 0)
    rate2 = (-rate1[0], 0, 1)  # Third law reverses only the mutual force.
    total_rate = [first + second for first, second in zip(rate1, rate2)]
    if total_rate != [0, 1, 1]:
        raise ValueError("BSA324_TOTAL_RATE_MUST_EQUAL_NET_EXTERNAL_FORCE")
    return {"particle1Rate": list(rate1), "particle2Rate": list(rate2), "systemRate": total_rate}


def _add(left: tuple, right: tuple) -> tuple:
    return tuple(a + b for a, b in zip(left, right))


def _evolve(masses: tuple, velocities: tuple, mutual: tuple, external: tuple, duration: F) -> dict:
    """Integrate constant forces and recompute momentum from new velocities."""
    if (any(type(value) is not F or value <= 0 for value in (*masses, duration))
            or any(len(vector) != 2 or any(type(x) is not F for x in vector)
                   for vector in (*velocities, mutual, *external))):
        raise ValueError("BSA324_POSITIVE_EXACT_MASSES_TIME_AND_VECTOR_INPUTS_REQUIRED")
    forces = (_add(mutual, external[0]), _add(tuple(-x for x in mutual), external[1]))
    before = tuple(tuple(mass * x for x in v) for mass, v in zip(masses, velocities))
    after = tuple(
        tuple(mass * (speed + force / mass * duration) for speed, force in zip(v, net))
        for mass, v, net in zip(masses, velocities, forces)
    )
    delta = tuple(tuple(b - a for a, b in zip(start, end)) for start, end in zip(before, after))
    if (any(tuple(change / duration for change in row) != net for row, net in zip(delta, forces))
            or _add(*delta) != tuple(force * duration for force in _add(*external))):
        raise ValueError("BSA324_MOMENTUM_RATE_OR_SYSTEM_IMPULSE_NOT_DERIVED")
    return {
        "masses": list(map(str, masses)), "duration": str(duration),
        "initialVelocities": [list(map(str, v)) for v in velocities],
        "mutualForceOnParticle1": list(map(str, mutual)),
        "externalForces": [list(map(str, v)) for v in external],
        "particleMomentumChanges": [list(map(str, v)) for v in delta],
        "systemMomentumBefore": list(map(str, _add(*before))),
        "systemMomentumAfter": list(map(str, _add(*after))),
    }


def _physics() -> dict:
    zero = (F(0), F(0))
    isolated = (zero, zero)
    first = ((F(2), F(5)), ((F(1), F(2)), (F(-3), F(4))), (F(3), F(-2)))
    second = ((F(3, 2), F(7, 3)), ((F(-2), F(1, 3)), (F(1), F(-2))), (F(-1, 2), F(5, 3)))
    models = [_evolve(*first, isolated, F(1, 2)), _evolve(*second, isolated, F(3, 4))]
    no_interaction = _evolve(first[0], first[1], zero, isolated, F(1, 2))
    external = _evolve(*first, (zero, (F(2), F(-1))), F(1, 2))
    zero_change = ["0", "0"]
    if (any(m["systemMomentumBefore"] != m["systemMomentumAfter"]
            or zero_change in m["particleMomentumChanges"] for m in models)
            or no_interaction["particleMomentumChanges"] != [zero_change, zero_change]
            or external["systemMomentumBefore"] == external["systemMomentumAfter"]):
        raise ValueError("BSA324_ISOLATION_OR_NONZERO_INTERACTION_CONDITION_FAILED")
    return {"generalVectorRate": _derive_rate(), "isolatedModels": models,
            "zeroInteractionControl": no_interaction, "externalForceCountermodel": external}


def independently_check_conservation_derivation_witness(proof: dict) -> None:
    body = {key: value for key, value in proof.items() if key != "witnessSha256"}
    if (any(not isinstance(proof.get(key), str) or not SHA.fullmatch(proof[key])
            for key in ("taskId", "activitySha256", "surfaceSha256", "sourcePassageSha256",
                        "sourcePhysicsPremisesSha256"))
            or type(proof.get("sourcePageIndex")) is not int or not 1 <= proof["sourcePageIndex"] <= 3
            or proof.get("sourceSha256") != _SOURCE_SHA or proof.get("candidateSha256") != _CANDIDATE_SHA
            or proof.get("promptLocaleSha256") != _PROMPT or proof.get("explanationLocaleSha256") != _EXPLANATION
            or _digest(proof.get("physics")) != _digest(_physics())
            or proof.get("academicTaskAccepted") is not False
            or proof.get("completeAcademicProofGatesStillOpen") != 90
            or type(proof.get("newProviderCalls")) is not int or proof["newProviderCalls"] != 0
            or proof.get("publicationAuthorized") is not False
            or proof.get("witnessSha256") != _digest(body)):
        raise ValueError("BSA324_UNTRUSTED_CONSERVATION_DERIVATION_WITNESS")


def independently_prove_conservation_derivation_explanation(*, source_pdf: Path, candidate_path: Path) -> dict:
    if any(path.is_symlink() or not path.is_file() for path in (source_pdf, candidate_path)):
        raise ValueError("BSA324_SOURCE_BINDING_MISMATCH")
    raw = candidate_path.read_bytes()
    if sha256(raw).hexdigest() != _CANDIDATE_SHA or sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA:
        raise ValueError("BSA324_SOURCE_BINDING_MISMATCH")
    package = json.loads(raw)
    activities = package.get("activities", [])
    if len(activities) != 18 or activities[_POSITION - 1].get("id") != _ACTIVITY:
        raise ValueError("BSA324_FROZEN_FOURTEENTH_ACTIVITY_CHANGED")
    activity = activities[_POSITION - 1]
    prompt = _locales(activity.get("prompt"), _PROMPT)
    explanation = _locales(activity.get(_SURFACE), _EXPLANATION)
    if activity.get("interaction", {}).get("correctOrder") != _ORDER:
        raise ValueError("BSA324_FROZEN_DERIVATION_ORDER_CHANGED")

    axioms = _source_axioms(source_pdf, _SOURCE_SHA)
    if any(axioms.get(premise, 0) < expected for premise, expected in _PREMISES.items()):
        raise ValueError("BSA324_ORIGINAL_NEWTON_CONSERVATION_PREMISES_MISSING")
    pages = extract_pages(source_pdf)
    anchor, = _source_activity_anchors(pages=pages, activities=[activity])
    if anchor.get("activityId") != _ACTIVITY or anchor.get("uniquePagePassageLocated") is not True:
        raise ValueError("BSA324_ORIGINAL_SOURCE_ANCHOR_MISSING")
    if sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA:
        raise ValueError("BSA324_SOURCE_DOCUMENT_CHANGED_DURING_PROOF")
    if sha256(candidate_path.read_bytes()).hexdigest() != _CANDIDATE_SHA:
        raise ValueError("BSA324_CANDIDATE_CHANGED_DURING_PROOF")

    queue = plan_full_semantic_proofs(package=package, source_sha256=_SOURCE_SHA)
    hits = [task for task in queue["tasks"] if task["activityId"] == _ACTIVITY
            and task["kind"] == _KIND and task["surfacePath"] == _SURFACE]
    if queue["taskCount"] != 429 or len(hits) != 1 or hits[0]["surfaceSha256"] != _digest(activity[_SURFACE]):
        raise ValueError("BSA324_CANONICAL_EXPLANATION_TASK_NOT_REDERIVED")
    task = hits[0]
    proof = {
        "taskId": task["taskId"], "activitySha256": task["activitySha256"], "surfaceSha256": task["surfaceSha256"],
        "sourceSha256": _SOURCE_SHA, "candidateSha256": _CANDIDATE_SHA,
        "sourcePageIndex": anchor["physicalPage"], "sourcePassageSha256": anchor["passageSha256"],
        "sourcePhysicsPremisesSha256": _digest({key: axioms[key] for key in _PREMISES}),
        "promptLocaleSha256": prompt, "explanationLocaleSha256": explanation, "physics": _physics(),
        "academicTaskAccepted": False, "completeAcademicProofGatesStillOpen": 90,
        "newProviderCalls": 0, "publicationAuthorized": False,
    }
    proof["witnessSha256"] = _digest(proof)
    independently_check_conservation_derivation_witness(proof)
    return proof
