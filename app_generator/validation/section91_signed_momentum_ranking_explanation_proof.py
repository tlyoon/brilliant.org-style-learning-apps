"""Exact science for the frozen Interactive 06 signed momentum ranking."""
from __future__ import annotations

from copy import deepcopy
from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path

from app_generator.runtime.v3_selected_textbook_scientific_provenance import _source_activity_anchors
from app_generator.validation.full_semantic_proof_queue import SHA, plan_full_semantic_proofs
from app_generator.validation.section91_formal_physics import _CANDIDATE_SHA, _SOURCE_SHA, _digest, _source_axioms
from app_generator.validation.source_passages import extract_pages

_POSITION = 15
_ACTIVITY = "act-int-06-equal-speed-momentum-rank"  # The frozen prompt specifies equal energy.
_KIND = "COMPLETE_SCIENTIFIC_MEANING"
_SURFACE = "explanation"
_PROMPT = {
    "en": "2ac137bd2c5febdf107a1d8c9824f85096ceef524c39f4c4f118fd9cb8a16f30",
    "ms": "1a6b6f170bc2c198f98c84d159fac579d17cf83ca54dae12c6da4b7e4152c7de",
    "zh": "bbe745a7e46c62f17b1d091c3cf9d8a937005f5d7ef0af95faa0c47a32f7e416",
}
_EXPLANATION = {
    "en": "d6bbe294a31dd1a41dd0e6c0a91548076b6de9c13f2a361a04017dafd8c604d3",
    "ms": "e7bf12f340beffc902bb6e0b10ebfa3d9e2417c7b6ef08ac002b803a324f1684",
    "zh": "cac3086ff0a508022d7a21644c3e7c816b291be5911bd1bab4a33f2e80386f2c",
}
_ITEM_LABELS = {
    "item-heavy-forward": {
        "en": "3b28bf7ff7c37cbb1935c749769664b44711e88027209a9a548f13322ace0e8a",
        "ms": "8ccacae2b77ca2fba36fb3e6c56784956b02340d2c828b232fae0fafa78a0eda",
        "zh": "4ea4558734b88dcf7df20aac082765862b6d9260e37119fb742ea3322edae5c9",
    },
    "item-light-forward": {
        "en": "e92dfb68fcec373c03d2531d800e4be6124a5f83abecd7fa00994395749bc758",
        "ms": "19ace581df1500462ee658f04ca05006c38fabe907e31f98ce96584f57a8df91",
        "zh": "f6a2a00ea82b859625de2a69389bb9c4fc2b250ba6b4c5258f07e9ea80d4db10",
    },
    "item-heavy-reverse": {
        "en": "8f99b860bf8b0e31fd992c5f2c88b0c5a77b9808dff7f747604298e5a88138a2",
        "ms": "ac4633e8ed32d6ade8e709baef363c598277e6f9d2c360da99fca7e5bf3b6adf",
        "zh": "aec29efcf7cd08086bfda9a75b2164afaa744d2b293b950fb7e001da27b4e26d",
    },
}
_DIRECTIONS = {"item-heavy-forward": 1, "item-light-forward": 1, "item-heavy-reverse": -1}
_SOURCE_PREMISES = (
    "linear momentum is a vector",
    "defined to be the product of the mass and velocity",
    "kinetic energy can transform",
)


def _check_locales(surface: object, expected: dict[str, str]) -> None:
    if (not isinstance(surface, dict) or surface.keys() != expected.keys()
            or any(not isinstance(value, str) or sha256(value.encode("utf8")).hexdigest() != expected[locale]
                   for locale, value in surface.items())):
        raise ValueError("BSA327_FROZEN_TRILINGUAL_RANKING_SURFACE_CHANGED")


def _descending(components: dict[str, F]) -> list[str]:
    return sorted(components, key=components.__getitem__, reverse=True)


def _signed_square(masses: dict[str, F], energy: F) -> dict[str, F]:
    """For p_x = mv_x and K = mv_x²/2, p_x |p_x| = sign(v_x) 2mK.

    The signed square is strictly increasing on the real line. A common
    positive 2K leaves only the signed masses to compare, even for momenta
    whose magnitudes are irrational. Any reverse mass yields a negative value.
    """
    heavy, light, reverse = (masses[item] for item in _DIRECTIONS)
    if (not all(type(value) is F and value > 0 for value in (heavy, light, reverse, energy))
            or heavy <= light):
        raise ValueError("BSA327_POSITIVE_ENERGY_AND_STRICT_MASS_ORDER_REQUIRED")
    return {item: sign * 2 * masses[item] * energy for item, sign in _DIRECTIONS.items()}


def _model(masses: tuple[F, F, F], velocities: tuple[F, F, F]) -> dict:
    mass_by_item = dict(zip(_DIRECTIONS, masses, strict=True))
    velocity_by_item = dict(zip(_DIRECTIONS, velocities, strict=True))
    if any(type(speed) is not F or speed * _DIRECTIONS[item] <= 0
           for item, speed in velocity_by_item.items()):
        raise ValueError("BSA327_NONZERO_SIGNED_VELOCITIES_REQUIRED")
    energies = {item: mass_by_item[item] * speed**2 / 2 for item, speed in velocity_by_item.items()}
    energy = next(iter(energies.values()))
    if any(value != energy for value in energies.values()):
        raise ValueError("BSA327_EQUAL_KINETIC_ENERGY_REQUIRED")
    components = {item: mass_by_item[item] * speed for item, speed in velocity_by_item.items()}
    signed_squares = _signed_square(mass_by_item, energy)
    signed_order = _descending(components)
    magnitude_order = _descending({item: abs(value) for item, value in components.items()})
    if (signed_squares != {item: value * abs(value) for item, value in components.items()}
            or signed_order != _descending(signed_squares)):
        raise ValueError("BSA327_SIGNED_COMPONENT_ORDER_NOT_DERIVED")
    return {
        "massByItem": {item: str(value) for item, value in mass_by_item.items()},
        "xVelocityByItem": {item: str(value) for item, value in velocity_by_item.items()},
        "commonKineticEnergy": str(energy),
        "xMomentumByItem": {item: str(value) for item, value in components.items()},
        "signedMomentumSquareByItem": {item: str(value) for item, value in signed_squares.items()},
        "signedOrder": signed_order, "magnitudeOrder": magnitude_order,
    }


def _physics() -> dict:
    models = [
        _model((F(8), F(2), F(32)), (F(1), F(2), F(-1, 2))),
        _model((F(25, 2), F(1, 2), F(2)), (F(2, 5), F(2), F(-1))),
    ]
    expected_order = _descending(_signed_square(dict(zip(_DIRECTIONS, (F(2), F(1), F(3)))), F(1)))
    if any(model["signedOrder"] != expected_order or model["magnitudeOrder"] == expected_order
           for model in models):
        raise ValueError("BSA327_MAGNITUDE_RANKING_COUNTERMODEL_NOT_DERIVED")
    return {"identity": "p_x*abs(p_x)=sign(v_x)*2*m*K", "signedOrder": expected_order, "models": models}


def independently_check_signed_momentum_ranking_witness(proof: dict) -> None:
    body = {key: value for key, value in proof.items() if key != "witnessSha256"}
    if (any(not isinstance(proof.get(key), str) or not SHA.fullmatch(proof[key])
            for key in ("taskId", "activitySha256", "surfaceSha256", "sourcePassageSha256",
                        "sourcePhysicsPremisesSha256"))
            or type(proof.get("sourcePageIndex")) is not int or not 1 <= proof["sourcePageIndex"] <= 3
            or proof.get("sourceSha256") != _SOURCE_SHA or proof.get("candidateSha256") != _CANDIDATE_SHA
            or proof.get("promptLocaleSha256") != _PROMPT or proof.get("explanationLocaleSha256") != _EXPLANATION
            or proof.get("itemLabelLocaleSha256") != _ITEM_LABELS or proof.get("physics") != _physics()
            or proof.get("academicTaskAccepted") is not False or proof.get("completeAcademicProofGatesStillOpen") != 90
            or type(proof.get("newProviderCalls")) is not int or proof["newProviderCalls"] != 0
            or proof.get("publicationAuthorized") is not False or proof.get("witnessSha256") != _digest(body)):
        raise ValueError("BSA327_UNTRUSTED_SIGNED_MOMENTUM_RANKING_WITNESS")


def independently_prove_signed_momentum_ranking_explanation(*, source_pdf: Path, candidate_path: Path) -> dict:
    if any(path.is_symlink() or not path.is_file() for path in (source_pdf, candidate_path)):
        raise ValueError("BSA327_SOURCE_OR_CANDIDATE_BINDING_MISMATCH")
    raw = candidate_path.read_bytes()
    if sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA:
        raise ValueError("BSA327_SOURCE_BINDING_MISMATCH")
    if sha256(raw).hexdigest() != _CANDIDATE_SHA:
        raise ValueError("BSA327_FROZEN_CANDIDATE_SHA_MISMATCH")
    package = json.loads(raw)
    activities = package.get("activities", [])
    if len(activities) != 18 or activities[_POSITION - 1].get("id") != _ACTIVITY:
        raise ValueError("BSA327_FROZEN_FIFTEENTH_ACTIVITY_CHANGED")
    activity = activities[_POSITION - 1]
    _check_locales(activity.get("prompt"), _PROMPT)
    _check_locales(activity.get(_SURFACE), _EXPLANATION)
    physics = _physics()
    interaction = activity.get("interaction", {})
    items = interaction.get("items", [])
    labels = {item["id"]: item.get("label") for item in items}
    if (activity.get("interactionMode") != "ordering" or len(items) != len(_ITEM_LABELS)
            or labels.keys() != _ITEM_LABELS.keys() or interaction.get("correctOrder") != physics["signedOrder"]):
        raise ValueError("BSA327_FROZEN_INTERACTION_DISAGREES_WITH_SIGNED_RANKING")
    for item, hashes in _ITEM_LABELS.items():
        _check_locales(labels[item], hashes)

    axioms = _source_axioms(source_pdf, _SOURCE_SHA)
    if any(axioms.get(premise, 0) < 1 for premise in _SOURCE_PREMISES):
        raise ValueError("BSA327_ORIGINAL_MOMENTUM_AND_ENERGY_PREMISES_MISSING")
    anchor, = _source_activity_anchors(pages=extract_pages(source_pdf), activities=[activity])
    if anchor.get("activityId") != _ACTIVITY or anchor.get("uniquePagePassageLocated") is not True:
        raise ValueError("BSA327_ORIGINAL_SOURCE_ANCHOR_MISSING")
    if sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA:
        raise ValueError("BSA327_SOURCE_DOCUMENT_CHANGED_DURING_PROOF")
    if sha256(candidate_path.read_bytes()).hexdigest() != _CANDIDATE_SHA:
        raise ValueError("BSA327_CANDIDATE_CHANGED_DURING_PROOF")

    queue = plan_full_semantic_proofs(package=package, source_sha256=_SOURCE_SHA)
    hits = [row for row in queue["tasks"] if row["activityId"] == _ACTIVITY
            and row["kind"] == _KIND and row["surfacePath"] == _SURFACE]
    if queue["taskCount"] != 429 or len(hits) != 1 or hits[0]["surfaceSha256"] != _digest(activity[_SURFACE]):
        raise ValueError("BSA327_CANONICAL_EXPLANATION_TASK_NOT_REDERIVED")
    task = hits[0]
    proof = {
        "taskId": task["taskId"], "activitySha256": task["activitySha256"], "surfaceSha256": task["surfaceSha256"],
        "sourceSha256": _SOURCE_SHA, "candidateSha256": _CANDIDATE_SHA,
        "sourcePageIndex": anchor["physicalPage"], "sourcePassageSha256": anchor["passageSha256"],
        "sourcePhysicsPremisesSha256": _digest({key: axioms[key] for key in _SOURCE_PREMISES}),
        "promptLocaleSha256": _PROMPT.copy(), "explanationLocaleSha256": _EXPLANATION.copy(),
        "itemLabelLocaleSha256": deepcopy(_ITEM_LABELS), "physics": physics,
        "academicTaskAccepted": False, "completeAcademicProofGatesStillOpen": 90,
        "newProviderCalls": 0, "publicationAuthorized": False,
    }
    proof["witnessSha256"] = _digest(proof)
    independently_check_signed_momentum_ranking_witness(proof)
    return proof
