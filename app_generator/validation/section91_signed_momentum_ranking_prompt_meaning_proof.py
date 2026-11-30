"""Source-bound meaning of the full Interactive 06 ranking prompt and item labels."""
from __future__ import annotations

from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import re

from app_generator.validation.full_semantic_proof_queue import plan_full_semantic_proofs
from app_generator.validation.section91_formal_physics import _CANDIDATE_SHA, _SOURCE_SHA, _digest
from app_generator.validation.section91_signed_momentum_ranking_explanation_proof import (
    _ACTIVITY,
    _POSITION,
    _model,
    independently_prove_signed_momentum_ranking_explanation,
)

_KIND = "TRILINGUAL_MEANING_EQUIVALENCE"
_SURFACE = "prompt"
_PROMPTS = {
    "en": (
        r"(?P<count>Three|Two) gliders move along a (?P<track>frictionless|rough) straight track oriented along "
        r"the (?P<axis>x|y)-axis[.] All three gliders possess the exact same (?P<shared>kinetic energy|speed)[.] "
        r"Rank the gliders in order of their linear momentum (?P<quantity>component|magnitude) along the "
        r"(?P<direction>positive|negative) x-axis, from (?P<order>greatest \(most positive\) to least \(most negative\)|"
        r"least \(most negative\) to greatest \(most positive\))[.]"
    ),
    "ms": (
        r"(?P<count>Tiga|Dua) peluncur bergerak di atas landasan lurus (?P<track>tanpa geseran|kasar) yang "
        r"dijajarkan sepanjang paksi-(?P<axis>x|y)[.] Ketiga-tiga peluncur memiliki (?P<shared>tenaga kinetik|laju) "
        r"yang tepat sama[.] Susun peluncur mengikut urutan (?P<quantity>komponen|magnitud) momentum linear "
        r"sepanjang paksi-x (?P<direction>positif|negatif), daripada yang (?P<order>paling besar \(paling positif\) "
        r"kepada yang paling kecil \(paling negatif\)|paling kecil \(paling negatif\) kepada yang paling besar "
        r"\(paling positif\))[.]"
    ),
    "zh": (
        r"(?P<count>三|两)个滑块在沿 (?P<axis>x|y) 轴布置的(?P<track>无摩擦|粗糙)平直轨道上运动。"
        r"这三个滑块具有完全相同的(?P<shared>动能|速率)。请将这些滑块按其沿(?P<direction>正|负) x 轴方向的"
        r"线动量(?P<quantity>分量|大小)(?P<order>从大到小（从最正到最负）|从小到大（从最负到最正）)进行排序。"
    ),
}
_LABELS = {
    "en": r"(?P<mass>Massive|Light) glider moving in the (?P<direction>positive|negative) x-direction[.]",
    "ms": r"Peluncur berjisim (?P<mass>besar|kecil) yang bergerak ke arah paksi-x (?P<direction>positif|negatif)[.]",
    "zh": r"沿(?P<direction>正|负) x 方向运动的(?P<mass>重|轻)滑块。",
}
_POSITIVE = {"positive", "positif", "正"}


def _interpret_prompt(prompt: object) -> dict:
    if not isinstance(prompt, dict) or prompt.keys() != _PROMPTS.keys():
        raise ValueError("BSA370_COMPLETE_RANKING_PROMPT_LOCALES_REQUIRED")
    meanings = {}
    for locale, grammar in _PROMPTS.items():
        sentence = prompt[locale]
        match = re.fullmatch(grammar, sentence) if isinstance(sentence, str) else None
        if match is None:
            raise ValueError("BSA370_UNSUPPORTED_COMPLETE_RANKING_PROMPT")
        meanings[locale] = {
            "gliderCount": 3 if match["count"] in {"Three", "Tiga", "三"} else 2,
            "straightTrack": True,
            "frictionless": match["track"] in {"frictionless", "tanpa geseran", "无摩擦"},
            "trackAxis": match["axis"],
            "commonQuantity": "kineticEnergy" if match["shared"] in {"kinetic energy", "tenaga kinetik", "动能"} else "speed",
            "rankingQuantity": "signedLinearMomentumComponent" if match["quantity"] in {
                "component", "komponen", "分量",
            } else "linearMomentumMagnitude",
            "rankingAxisSign": 1 if match["direction"] in _POSITIVE else -1,
            "descending": match["order"].startswith(("greatest", "paling besar", "从大到小")),
        }
    return meanings


def _interpret_items(items: list) -> dict:
    meanings = {locale: {} for locale in _LABELS}
    for item in items:
        labels = item["label"]
        if not isinstance(labels, dict) or labels.keys() != _LABELS.keys():
            raise ValueError("BSA370_COMPLETE_GLIDER_LABEL_LOCALES_REQUIRED")
        for locale, grammar in _LABELS.items():
            text = labels[locale]
            match = re.fullmatch(grammar, text) if isinstance(text, str) else None
            if match is None or item["id"] in meanings[locale]:
                raise ValueError("BSA370_UNSUPPORTED_COMPLETE_GLIDER_LABEL")
            meanings[locale][item["id"]] = {
                "massRole": "heavy" if match["mass"] in {"Massive", "besar", "重"} else "light",
                "direction": 1 if match["direction"] in _POSITIVE else -1,
            }
    return meanings


def _derive_order(*, item_meanings: dict, physics: dict) -> tuple[list[str], list[dict]]:
    labels = item_meanings["en"]
    if any(meaning != labels for meaning in item_meanings.values()):
        raise ValueError("BSA370_GLIDER_LABEL_MEANING_DISAGREES_ACROSS_LOCALES")
    # For common K > 0, p_x |p_x| = sign(v_x) 2mK. The signed square preserves
    # order, so all forward gliders outrank the reverse one regardless of its mass.
    # The heavier forward glider then outranks the lighter forward glider.
    by_role = {(label["direction"], label["massRole"]): item for item, label in labels.items()}
    roles = ((1, "heavy"), (1, "light"), (-1, "heavy"))
    if len(labels) != len(roles) or set(by_role) != set(roles):
        raise ValueError("BSA370_SIGNED_GLIDER_RANKING_ROLES_CHANGED")
    order = [by_role[role] for role in roles]
    if physics["signedOrder"] != order or len(physics["models"]) != 2:
        raise ValueError("BSA370_TWO_EQUAL_ENERGY_SIGNED_MODELS_REQUIRED")

    controls = []
    for model in physics["models"]:
        masses = tuple(Fraction(model["massByItem"][item]) for item in order)
        velocities = tuple(Fraction(model["xVelocityByItem"][item]) for item in order)
        recomputed = _model(masses, velocities)
        components = {item: Fraction(recomputed["xMomentumByItem"][item]) for item in order}
        opposite_axis_order = sorted(components, key=lambda item: -components[item], reverse=True)
        if (model != recomputed or recomputed["signedOrder"] != order or opposite_axis_order != order[::-1]
                or recomputed["magnitudeOrder"] == order or not abs(velocities[0]) < abs(velocities[1])):
            raise ValueError("BSA370_EQUAL_ENERGY_SIGNED_ORDER_NOT_DERIVED")
        controls.append({"oppositeAxisOrder": opposite_axis_order, "magnitudeOrder": recomputed["magnitudeOrder"]})
    if controls[0]["magnitudeOrder"] == controls[1]["magnitudeOrder"]:
        raise ValueError("BSA370_REVERSE_GLIDER_MAGNITUDE_CONTROLS_REQUIRED")
    return order, controls


def independently_prove_signed_momentum_ranking_prompt_meaning(*, source_pdf: Path, candidate_path: Path) -> dict:
    if candidate_path.is_symlink() or not candidate_path.is_file():
        raise ValueError("BSA370_SOURCE_BINDING_MISMATCH_EXACT_V20_REQUIRED")
    raw = candidate_path.read_bytes()
    if sha256(raw).hexdigest() != _CANDIDATE_SHA:
        raise ValueError("BSA370_SOURCE_BINDING_MISMATCH_EXACT_V20_REQUIRED")
    package = json.loads(raw)
    activities = package["activities"]
    if len(activities) != 18:
        raise ValueError("BSA370_FROZEN_FIFTEENTH_ACTIVITY_REQUIRED")
    activity = activities[_POSITION - 1]
    if (activity["id"], activity["type"], activity.get("interactionMode")) != (_ACTIVITY, "interactive", "ordering"):
        raise ValueError("BSA370_FROZEN_FIFTEENTH_ACTIVITY_REQUIRED")
    prompt = activity[_SURFACE]
    meanings = _interpret_prompt(prompt)
    interaction = activity["interaction"]
    item_meanings = _interpret_items(interaction["items"])
    source = independently_prove_signed_momentum_ranking_explanation(source_pdf=source_pdf, candidate_path=candidate_path)
    physics = source["physics"]
    order, controls = _derive_order(item_meanings=item_meanings, physics=physics)
    derived = {
        "gliderCount": len(order), "straightTrack": True, "frictionless": True, "trackAxis": "x",
        "commonQuantity": "kineticEnergy", "rankingQuantity": "signedLinearMomentumComponent",
        "rankingAxisSign": 1, "descending": True,
    }
    if any(meaning != derived for meaning in meanings.values()) or interaction.get("correctOrder") != order:
        raise ValueError("BSA370_PROMPT_MEANING_DISAGREES_WITH_SERWAY_SIGNED_RANKING")

    queue = plan_full_semantic_proofs(package=package, source_sha256=_SOURCE_SHA)
    hits = [row for row in queue["tasks"] if row["activityId"] == _ACTIVITY
            and row["kind"] == _KIND and row["surfacePath"] == _SURFACE]
    if (queue["taskCount"] != 429 or len(hits) != 1 or hits[0]["surfaceSha256"] != _digest(prompt)
            or hits[0]["activitySha256"] != source["activitySha256"] or hits[0]["taskId"] == source["taskId"]):
        raise ValueError("BSA370_CANONICAL_RANKING_PROMPT_TASK_NOT_REDERIVED")
    if (sha256(candidate_path.read_bytes()).hexdigest() != _CANDIDATE_SHA
            or sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA):
        raise ValueError("BSA370_SOURCE_BINDING_MISMATCH_SOURCE_OR_CANDIDATE_CHANGED_DURING_PROOF")

    proof = {
        **hits[0], "sourceSha256": _SOURCE_SHA, "candidateSha256": _CANDIDATE_SHA,
        "sourcePageIndex": source["sourcePageIndex"], "sourcePassageSha256": source["sourcePassageSha256"],
        "sourcePhysicsPremisesSha256": source["sourcePhysicsPremisesSha256"],
        "localeMeanings": meanings, "localeItemMeanings": item_meanings, "derivedMeaning": derived,
        "derivedOrder": order, "exactModels": {"signedComponentRanking": physics, "controls": controls},
        "academicTaskAccepted": False, "completeAcademicProofGatesStillOpen": 90,
        "newProviderCalls": 0, "publicationAuthorized": False,
    }
    return {**proof, "witnessSha256": _digest(proof)}
