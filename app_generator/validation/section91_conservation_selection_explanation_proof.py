"""Source-bound science for the complete Interactive 08 explanation."""
from __future__ import annotations

from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path
import re

from app_generator.runtime.v3_selected_textbook_scientific_provenance import _source_activity_anchors
from app_generator.validation.full_semantic_proof_queue import SHA, plan_full_semantic_proofs
from app_generator.validation.section91_conservation_derivation_explanation_proof import _derive_rate
from app_generator.validation.section91_formal_physics import (
    _CANDIDATE_SHA, _SOURCE_SHA, _digest, _source_axioms,
)
from app_generator.validation.source_passages import _normalized, extract_pages

_POSITION = 17
_ACTIVITY = "act-int-08-conservation-validity-select"
_KIND = "COMPLETE_SCIENTIFIC_MEANING"
_SURFACE = "explanation"
_PROMPT = {
    "en": "2cc7902c0e5e160e3e0aa7b91d764210d84c82a7087ecf09dd046fec6b7c452b",
    "ms": "196cd170642591e64e20e7acdf19aafcab032df2f1b9b6c9c736ac32b2b4ec35",
    "zh": "acbbc2524ecaece23ab961fed1afef3b72e14d420420ff28c45d152eb7ed7383",
}
_EXPLANATION = {
    "en": "f6da2858f1cafd422a4df9682eb5dce0f08aecfe815201100b9b936366baa44f",
    "ms": "e7aba043c39e4bd2c4793f96389ee1a4a80c6922b4b773f42c19fdbfbe1abc6b",
    "zh": "299264b4bd75b806320bb00e2853ba165b33bf84fbb05ef9bc010b06cc368f64",
}
_ITEM_LABELS = {
    "item-action-reaction-sum": {
        "en": "f0ddcb09fb36d85cf3e8a83e70d503e845119e07b0189eaf27f290762fddb9db",
        "ms": "1868e4c5470185b8e69cacfe4175cb7d1d6d23705f07b760646ae82f64bf00e7",
        "zh": "88a7788e8623ad24e573f567fc0804a0de18186812c86c51d7c9928ca34d7c27",
    },
    "item-total-rate-zero": {
        "en": "808f28f187fe92fe72155503777cb347f10fde547ea9c77ef144ef9620cb70be",
        "ms": "74d198d9ba198d509b8af8361bdf2ed0dc980d115551a56de67de66f88220cdc",
        "zh": "b64d3301702352a29e62cd557c34c7f8939dfbb06e8831bb9e21753b95a35ad9",
    },
    "item-individual-conserved": {
        "en": "18d5231be786320a86ece385854d245cc6f9297e9023b72b4ec7ba8c7c4c9af9",
        "ms": "4b017560f3ad8f85be1b4f32face40599232cd126c1a0a46938ba7e267e70cc0",
        "zh": "efee4b975fe8257e593a10235940084c2b7d248735521a2ce6dee08cedd3ea99",
    },
    "item-force-is-momentum": {
        "en": "091adb132ff3f64e7612a03d4dd23bd18deb135314af094b8c5fffbbb876fa9c",
        "ms": "382f326e683253dc7efafa32edb232a270ea81483c2b31ea04e2faf8026f4744",
        "zh": "5ebe5ac5c87a0476056ba07da4cd3fe2e63e515837fd1da16d99d4fd89b83dff",
    },
}
_PREMISES = {
    "third law": 1,
    "isolated system": 3,
    "time rate of change of the linear momentum": 1,
    "dimensions ml/t": 1,
}
_PITFALL = re.compile(r"\bpitfall\s+prevention\s+9\s*\.\s*1\b(?!\s*\.\s*\d)", re.I)


def _locale_hashes(surface: object, expected: dict[str, str]) -> dict[str, str]:
    if not isinstance(surface, dict) or any(not isinstance(text, str) for text in surface.values()):
        raise ValueError("BSA329_FROZEN_TRILINGUAL_CONSERVATION_SURFACE_CHANGED")
    actual = {locale: sha256(text.encode("utf8")).hexdigest() for locale, text in surface.items()}
    if actual != expected:
        raise ValueError("BSA329_FROZEN_TRILINGUAL_CONSERVATION_SURFACE_CHANGED")
    return actual


def _pitfall_location(pages: tuple[str, ...]) -> tuple[int, str]:
    """Bind the named source note using its column in the private layout text."""
    matches = []
    for page_number, page in enumerate(pages, 1):
        lines = page.splitlines()
        for offset, line in enumerate(lines):
            heading = _PITFALL.search(line)
            if heading:
                column = heading.start()
                # The PDF text extractor preserves sidebar alignment. Ignore
                # body text to its left and words separated by a column gap.
                parts = [re.split(r" {4,}", row[column:].lstrip(), maxsplit=1)[0]
                         for row in lines[offset:offset + 18]]
                matches.append((page_number, _normalized(" ".join(parts))))
    if len(matches) != 1:
        raise ValueError("BSA329_ORIGINAL_PITFALL_9_1_NOT_UNIQUELY_LOCATED")
    page_number, context = matches[0]
    if not all(re.search(pattern, context) for pattern in (
        r"\bmomentum\b", r"\bsystem\b", r"\bparticles?\b", r"\bisolated\b",
    )):
        raise ValueError("BSA329_ORIGINAL_PITFALL_9_1_SYSTEM_PARTICLE_CONTEXT_MISSING")
    return page_number, sha256(context.encode("utf8")).hexdigest()


def _model(start: tuple[F, F], force: F, slope: F, time: F, external: F = F(0)) -> dict:
    """Evaluate axial momentum polynomials during a finite contact interval.

    With contact force f(t) = force + slope*t, the two contact impulses
    have opposite signs. A constant external force acts only on puck 1.
    """
    if time <= 0 or slope == 0 or force * (force + slope * time) <= 0:
        raise ValueError("BSA329_NONZERO_CONTACT_THROUGHOUT_POSITIVE_INTERVAL_REQUIRED")
    # Polynomial coefficients in ascending powers of t.
    polynomials = ((start[0], force + external, slope / 2),
                   (start[1], -force, -slope / 2))
    momentum = tuple(a + b * time + c * time**2 for a, b, c in polynomials)
    rates = tuple(b + 2 * c * time for _, b, c in polynomials)
    contact = force + slope * time
    if rates != (contact + external, -contact) or sum(rates) != external:
        raise ValueError("BSA329_NEWTON_LAWS_DO_NOT_DERIVE_COMPONENT_RATES")
    if sum(momentum) - sum(start) != external * time:
        raise ValueError("BSA329_SYSTEM_MOMENTUM_CHANGE_DOES_NOT_EQUAL_EXTERNAL_IMPULSE")
    return {
        "contactForceOnPuck1AtStart": str(force), "contactForceSlope": str(slope),
        "elapsedTime": str(time), "externalForceOnPuck1": str(external),
        "puckMomentumBefore": list(map(str, start)), "puckMomentumAtTime": list(map(str, momentum)),
        "puckMomentumRatesAtTime": list(map(str, rates)),
        "meanPuck1MomentumRate": str((momentum[0] - start[0]) / time),
        "totalMomentumBefore": str(sum(start)), "totalMomentumAtTime": str(sum(momentum)),
    }


def _physics() -> dict:
    rates = _derive_rate()
    rate1, rate2 = rates["particle1Rate"], rates["particle2Rate"]
    system_rate = rates["systemRate"]
    models = [
        _model((F(0), F(7, 3)), F(2), F(3), F(1, 2)),
        _model((F(-5, 6), F(-1, 4)), F(-3, 2), F(-1, 3), F(2, 5)),
    ]
    external = _model((F(0), F(7, 3)), F(2), F(3), F(1, 2), F(5, 3))
    # Exponents of M, L, T. Taking a time derivative subtracts one from T.
    mass, velocity = (1, 0, 0), (0, 1, -1)
    momentum_dimensions = tuple(m + v for m, v in zip(mass, velocity))
    force_dimensions = (*momentum_dimensions[:2], momentum_dimensions[2] - 1)
    if (any(model["totalMomentumBefore"] != model["totalMomentumAtTime"]
            or model["puckMomentumBefore"] == model["puckMomentumAtTime"]
            or model["meanPuck1MomentumRate"] == model["puckMomentumRatesAtTime"][0]
            for model in models)
            or external["totalMomentumBefore"] == external["totalMomentumAtTime"]):
        raise ValueError("BSA329_ISOLATED_PAIR_OR_EXTERNAL_FORCE_MODEL_FAILED")
    statements = {
        "item-action-reaction-sum": rate1[0] == -rate2[0] and rate1[0] != 0,
        "item-total-rate-zero": system_rate[0] == 0 and system_rate[1:] == [1, 1],
        "item-individual-conserved": all(model["puckMomentumBefore"][0] == model["puckMomentumAtTime"][0]
                                        for model in models),
        "item-force-is-momentum": force_dimensions == momentum_dimensions,
    }
    return {
        "vectorRateCoefficients": rates, "isolatedModels": models, "externalForceControl": external,
        "momentumDimensionsMLT": list(momentum_dimensions), "forceDimensionsMLT": list(force_dimensions),
        "derivedSelectionValidity": statements,
    }


def independently_check_conservation_selection_witness(proof: dict) -> None:
    body = {key: value for key, value in proof.items() if key != "witnessSha256"}
    if (any(not isinstance(proof.get(key), str) or not SHA.fullmatch(proof[key])
            for key in ("taskId", "activitySha256", "surfaceSha256", "sourcePassageSha256",
                        "sourcePhysicsPremisesSha256", "pitfallContextSha256"))
            or any(type(proof.get(key)) is not int or not 1 <= proof[key] <= 3
                   for key in ("sourcePageIndex", "pitfallPageIndex"))
            or proof.get("sourceSha256") != _SOURCE_SHA or proof.get("candidateSha256") != _CANDIDATE_SHA
            or proof.get("localeSha256") != {"prompt": _PROMPT, "explanation": _EXPLANATION, "labels": _ITEM_LABELS}
            or _digest(proof.get("physics")) != _digest(_physics())
            or proof.get("academicTaskAccepted") is not False
            or proof.get("completeAcademicProofGatesStillOpen") != 90
            or type(proof.get("newProviderCalls")) is not int or proof["newProviderCalls"] != 0
            or proof.get("publicationAuthorized") is not False or proof.get("witnessSha256") != _digest(body)):
        raise ValueError("BSA329_UNTRUSTED_CONSERVATION_SELECTION_WITNESS")


def independently_prove_conservation_selection_explanation(*, source_pdf: Path, candidate_path: Path) -> dict:
    if any(path.is_symlink() or not path.is_file() for path in (source_pdf, candidate_path)):
        raise ValueError("BSA329_SOURCE_OR_CANDIDATE_BINDING_MISMATCH")
    raw = candidate_path.read_bytes()
    if sha256(raw).hexdigest() != _CANDIDATE_SHA or sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA:
        raise ValueError("BSA329_SOURCE_OR_CANDIDATE_BINDING_MISMATCH")
    package = json.loads(raw)
    activities = package["activities"]
    if len(activities) != 18 or activities[_POSITION - 1].get("id") != _ACTIVITY:
        raise ValueError("BSA329_FROZEN_SEVENTEENTH_ACTIVITY_CHANGED")
    activity = activities[_POSITION - 1]
    prompt = _locale_hashes(activity.get("prompt"), _PROMPT)
    explanation = _locale_hashes(activity.get(_SURFACE), _EXPLANATION)
    physics = _physics()
    interaction = activity["interaction"]
    items = interaction["items"]
    labels = {item["id"]: item.get("label") for item in items}
    selected = interaction.get("correctSelections")
    valid = {item for item, truth in physics["derivedSelectionValidity"].items() if truth}
    if (activity.get("interactionMode") != "selection" or len(labels) != len(items)
            or labels.keys() != _ITEM_LABELS.keys() or not isinstance(selected, list)
            or len(selected) != len(valid) or any(not isinstance(item, str) for item in selected)
            or set(selected) != valid):
        raise ValueError("BSA329_FROZEN_INTERACTION_DISAGREES_WITH_CONSERVATION_SELECTION")
    label_hashes = {item: _locale_hashes(label, _ITEM_LABELS[item]) for item, label in labels.items()}

    axioms = _source_axioms(source_pdf, _SOURCE_SHA)
    if any(axioms.get(premise, 0) < count for premise, count in _PREMISES.items()):
        raise ValueError("BSA329_ORIGINAL_CONSERVATION_PREMISES_MISSING")
    pages = extract_pages(source_pdf)
    pitfall_page, pitfall_hash = _pitfall_location(pages)
    anchor, = _source_activity_anchors(pages=pages, activities=[activity])
    if anchor.get("activityId") != _ACTIVITY or anchor.get("uniquePagePassageLocated") is not True:
        raise ValueError("BSA329_ORIGINAL_SOURCE_ANCHOR_MISSING")
    if sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA:
        raise ValueError("BSA329_SOURCE_DOCUMENT_CHANGED_DURING_PROOF")
    if sha256(candidate_path.read_bytes()).hexdigest() != _CANDIDATE_SHA:
        raise ValueError("BSA329_CANDIDATE_CHANGED_DURING_PROOF")

    queue = plan_full_semantic_proofs(package=package, source_sha256=_SOURCE_SHA)
    hits = [row for row in queue["tasks"] if row["activityId"] == _ACTIVITY
            and row["kind"] == _KIND and row["surfacePath"] == _SURFACE]
    if queue["taskCount"] != 429 or len(hits) != 1 or hits[0]["surfaceSha256"] != _digest(activity[_SURFACE]):
        raise ValueError("BSA329_CANONICAL_EXPLANATION_TASK_NOT_REDERIVED")
    task = hits[0]
    proof = {
        "taskId": task["taskId"], "activitySha256": task["activitySha256"], "surfaceSha256": task["surfaceSha256"],
        "sourceSha256": _SOURCE_SHA, "candidateSha256": _CANDIDATE_SHA,
        "sourcePageIndex": anchor["physicalPage"], "sourcePassageSha256": anchor["passageSha256"],
        "sourcePhysicsPremisesSha256": _digest({key: axioms[key] for key in _PREMISES}),
        "pitfallPageIndex": pitfall_page, "pitfallContextSha256": pitfall_hash,
        "localeSha256": {"prompt": prompt, "explanation": explanation, "labels": label_hashes},
        "physics": physics, "academicTaskAccepted": False, "completeAcademicProofGatesStillOpen": 90,
        "newProviderCalls": 0, "publicationAuthorized": False,
    }
    proof["witnessSha256"] = _digest(proof)
    independently_check_conservation_selection_witness(proof)
    return proof
