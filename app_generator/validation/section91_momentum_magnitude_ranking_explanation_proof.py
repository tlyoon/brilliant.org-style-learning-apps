"""Source-bound science for the frozen Interactive 07 explanation."""
from __future__ import annotations

from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path

from app_generator.runtime.v3_selected_textbook_scientific_provenance import _source_activity_anchors
from app_generator.validation.full_semantic_proof_queue import SHA, plan_full_semantic_proofs
from app_generator.validation.section91_formal_physics import _CANDIDATE_SHA, _SOURCE_SHA, _digest, _source_axioms
from app_generator.validation.source_passages import extract_pages

_POSITION = 16
_ACTIVITY = "act-int-07-equal-ke-mass-momentum-rank"
_KIND = "COMPLETE_SCIENTIFIC_MEANING"
_SURFACE = "explanation"
_PROMPT = {
    "en": "066efa6128d5110a9f6efb9106bb55e5bc18e61bec76e1238b93cdbe4aa1b815",
    "ms": "86b1a377ed835908f1309df7e3252fbd8da8944b6f417f6869d2a49112ab8357",
    "zh": "1cb87bac68391c57d9f5e1144307183ffb4a315b9c1972b7f69bd23ad1389300",
}
_EXPLANATION = {
    "en": "a3f06b797ca57e5c518c081605e3be5dd53d874c52963ddcd9b8474364905ae0",
    "ms": "765572a23e6473cd50a3eb6179d006faf57b7732675710eca6e37925ec022973",
    "zh": "3d6932a8c7b3faee0f4e8b20a7bfe94e22a9e5bd53a3d880c1e1954bfac90c0c",
}
_ITEMS = {
    "item-heavy-glider": (F(1), {
        "en": "5b83a23f1b9bc42337c71575b6f1dee0d07f17910a13e1409bfa781b761ff531",
        "ms": "b77ec493ba2a23c5d3cacdee8d8fbf741e5ece4bacac2e520fcf547da64f50d5",
        "zh": "7d16a2e930f626fe0b7892120a5a1457629d6b28be4887d86c1164e4484d85bc",
    }),
    "item-medium-glider": (F(1, 2), {
        "en": "1f803b18e29e6b27ceeb2d2a3ef4a467c85146102a285db656a3329842c352fd",
        "ms": "d3de7394c4d13257f66700b39ed82cb2c7190b6b8709d324aa59fb10ce97e8df",
        "zh": "7eb39a53f4e0f605db0b4a9ead097fcff31986b41d48429d5bd0faeec3348202",
    }),
    "item-light-glider": (F(1, 10), {
        "en": "7e99eaac5d049e832cb578bdb192131ab234e2293e71d59d9d94eaed9fc69a70",
        "ms": "11ddc5c960964afcaa25178f1de2602b614de0f0583373eac43a047cd40e7261",
        "zh": "c9f954534c88240254dcc0754637ae156c137d3265415d5d9e0239ccfc327736",
    }),
}
_SOURCE_PREMISES = (
    "linear momentum is a vector",
    "defined to be the product of the mass and velocity",
    "kinetic energy can transform",
)


def _check_locales(surface: object, expected: dict[str, str]) -> None:
    if (not isinstance(surface, dict) or surface.keys() != expected.keys()
            or any(not isinstance(value, str) or sha256(value.encode("utf8")).hexdigest() != expected[locale]
                   for locale, value in surface.items())):
        raise ValueError("BSA328_FROZEN_TRILINGUAL_MAGNITUDE_RANKING_SURFACE_CHANGED")


def _model(reference_mass: F, kinetic_energy: F) -> dict:
    """Eliminate speed from K = m|v|²/2 and |p|² = m²|v|².

    With m and K positive, |v|² = 2K/m decreases with m and |p|² = 2mK
    increases with m. Squaring preserves both orders and loses only the
    direction, which does not enter this magnitude problem. Working in
    squares retains exact values when the physical speeds are irrational.
    """
    if not all(type(value) is F and value > 0 for value in (reference_mass, kinetic_energy)):
        raise ValueError("BSA328_POSITIVE_MASS_AND_COMMON_ENERGY_REQUIRED")
    masses = {item: reference_mass * ratio for item, (ratio, _) in _ITEMS.items()}
    speed_squared = {item: 2 * kinetic_energy / mass for item, mass in masses.items()}
    momentum_squared = {item: mass**2 * speed_squared[item] for item, mass in masses.items()}
    if any(momentum_squared[item] != 2 * mass * kinetic_energy
           or mass * speed_squared[item] / 2 != kinetic_energy for item, mass in masses.items()):
        raise ValueError("BSA328_EQUAL_ENERGY_MAGNITUDE_IDENTITY_NOT_DERIVED")
    momentum_order = sorted(momentum_squared, key=momentum_squared.__getitem__, reverse=True)
    speed_order = sorted(speed_squared, key=speed_squared.__getitem__, reverse=True)
    if (len(set(momentum_squared.values())) != len(masses)
            or len(set(speed_squared.values())) != len(masses)
            or momentum_order != list(reversed(speed_order))):
        raise ValueError("BSA328_STRICT_OPPOSITE_SPEED_AND_MAGNITUDE_ORDERS_NOT_DERIVED")
    return {
        "commonKineticEnergy": str(kinetic_energy),
        "massByItem": {item: str(mass) for item, mass in masses.items()},
        "speedSquaredByItem": {item: str(value) for item, value in speed_squared.items()},
        "momentumMagnitudeSquaredByItem": {item: str(value) for item, value in momentum_squared.items()},
        "speedOrder": speed_order, "momentumMagnitudeOrder": momentum_order,
    }


def _physics() -> dict:
    models = [_model(F(10), F(5)), _model(F(15, 2), F(7, 3))]
    order = models[0]["momentumMagnitudeOrder"]
    if models[1]["momentumMagnitudeOrder"] != order:
        raise ValueError("BSA328_MAGNITUDE_RANKING_NOT_STABLE_UNDER_MASS_ENERGY_SCALING")
    return {"identities": ["speedSquared=2*K/m", "momentumMagnitudeSquared=2*m*K"],
            "momentumMagnitudeOrder": order, "models": models}


def independently_check_momentum_magnitude_ranking_witness(proof: dict) -> None:
    body = {key: value for key, value in proof.items() if key != "witnessSha256"}
    if (any(not isinstance(proof.get(key), str) or not SHA.fullmatch(proof[key])
            for key in ("taskId", "activitySha256", "surfaceSha256", "sourcePassageSha256",
                        "sourcePhysicsPremisesSha256"))
            or type(proof.get("sourcePageIndex")) is not int or not 1 <= proof["sourcePageIndex"] <= 3
            or proof.get("sourceSha256") != _SOURCE_SHA or proof.get("candidateSha256") != _CANDIDATE_SHA
            or proof.get("promptLocaleSha256") != _PROMPT or proof.get("explanationLocaleSha256") != _EXPLANATION
            or proof.get("itemLabelLocaleSha256") != {item: hashes for item, (_, hashes) in _ITEMS.items()}
            or proof.get("physics") != _physics() or proof.get("academicTaskAccepted") is not False
            or proof.get("completeAcademicProofGatesStillOpen") != 90
            or type(proof.get("newProviderCalls")) is not int or proof["newProviderCalls"] != 0
            or proof.get("publicationAuthorized") is not False or proof.get("witnessSha256") != _digest(body)):
        raise ValueError("BSA328_UNTRUSTED_MOMENTUM_MAGNITUDE_RANKING_WITNESS")


def independently_prove_momentum_magnitude_ranking_explanation(*, source_pdf: Path, candidate_path: Path) -> dict:
    if any(path.is_symlink() or not path.is_file() for path in (source_pdf, candidate_path)):
        raise ValueError("BSA328_SOURCE_OR_CANDIDATE_BINDING_MISMATCH")
    raw = candidate_path.read_bytes()
    if sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA:
        raise ValueError("BSA328_SOURCE_BINDING_MISMATCH")
    if sha256(raw).hexdigest() != _CANDIDATE_SHA:
        raise ValueError("BSA328_FROZEN_CANDIDATE_SHA_MISMATCH")
    package = json.loads(raw)
    activities = package["activities"]
    if len(activities) != 18 or activities[_POSITION - 1].get("id") != _ACTIVITY:
        raise ValueError("BSA328_FROZEN_SIXTEENTH_ACTIVITY_CHANGED")
    activity = activities[_POSITION - 1]
    _check_locales(activity.get("prompt"), _PROMPT)
    _check_locales(activity.get(_SURFACE), _EXPLANATION)
    physics = _physics()
    interaction = activity.get("interaction", {})
    items = interaction.get("items", [])
    labels = {item["id"]: item.get("label") for item in items}
    if (activity.get("interactionMode") != "ordering" or len(items) != len(_ITEMS)
            or labels.keys() != _ITEMS.keys()
            or interaction.get("correctOrder") != physics["momentumMagnitudeOrder"]):
        raise ValueError("BSA328_FROZEN_INTERACTION_DISAGREES_WITH_MAGNITUDE_RANKING")
    for item, (_, hashes) in _ITEMS.items():
        _check_locales(labels[item], hashes)

    axioms = _source_axioms(source_pdf, _SOURCE_SHA)
    if any(axioms.get(premise, 0) < 1 for premise in _SOURCE_PREMISES):
        raise ValueError("BSA328_ORIGINAL_MOMENTUM_AND_ENERGY_PREMISES_MISSING")
    anchor, = _source_activity_anchors(pages=extract_pages(source_pdf), activities=[activity])
    if anchor.get("activityId") != _ACTIVITY or anchor.get("uniquePagePassageLocated") is not True:
        raise ValueError("BSA328_ORIGINAL_SOURCE_ANCHOR_MISSING")
    if sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA:
        raise ValueError("BSA328_SOURCE_DOCUMENT_CHANGED_DURING_PROOF")
    if sha256(candidate_path.read_bytes()).hexdigest() != _CANDIDATE_SHA:
        raise ValueError("BSA328_CANDIDATE_CHANGED_DURING_PROOF")

    queue = plan_full_semantic_proofs(package=package, source_sha256=_SOURCE_SHA)
    hits = [row for row in queue["tasks"] if row["activityId"] == _ACTIVITY
            and row["kind"] == _KIND and row["surfacePath"] == _SURFACE]
    if queue["taskCount"] != 429 or len(hits) != 1 or hits[0]["surfaceSha256"] != _digest(activity[_SURFACE]):
        raise ValueError("BSA328_CANONICAL_EXPLANATION_TASK_NOT_REDERIVED")
    task = hits[0]
    proof = {
        "taskId": task["taskId"], "activitySha256": task["activitySha256"], "surfaceSha256": task["surfaceSha256"],
        "sourceSha256": _SOURCE_SHA, "candidateSha256": _CANDIDATE_SHA,
        "sourcePageIndex": anchor["physicalPage"], "sourcePassageSha256": anchor["passageSha256"],
        "sourcePhysicsPremisesSha256": _digest({key: axioms[key] for key in _SOURCE_PREMISES}),
        "promptLocaleSha256": _PROMPT.copy(), "explanationLocaleSha256": _EXPLANATION.copy(),
        "itemLabelLocaleSha256": {item: hashes.copy() for item, (_, hashes) in _ITEMS.items()}, "physics": physics,
        "academicTaskAccepted": False, "completeAcademicProofGatesStillOpen": 90,
        "newProviderCalls": 0, "publicationAuthorized": False,
    }
    proof["witnessSha256"] = _digest(proof)
    independently_check_momentum_magnitude_ranking_witness(proof)
    return proof
