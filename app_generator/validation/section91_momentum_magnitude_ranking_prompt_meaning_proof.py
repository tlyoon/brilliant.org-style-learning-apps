"""Source-bound meaning of the Interactive 07 prompt and all three mass labels."""
from __future__ import annotations

from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import re

from app_generator.validation.full_semantic_proof_queue import plan_full_semantic_proofs
from app_generator.validation.section91_formal_physics import _CANDIDATE_SHA, _SOURCE_SHA, _digest
from app_generator.validation.section91_momentum_magnitude_ranking_explanation_proof import (
    _ACTIVITY,
    _POSITION,
    independently_prove_momentum_magnitude_ranking_explanation,
)

_KIND = "TRILINGUAL_MEANING_EQUIVALENCE"
_SURFACE = "prompt"
_SIGNED_RANKING_ANSWER_LOGIC_ISOLATION = "MALAY_SERUPA_DOES_NOT_ESTABLISH_EXACT_EQUAL_KINETIC_ENERGY"
_PROMPTS = {
    "en": (
        r"Three gliders move along a frictionless air track[.] Each glider has a (?P<masses>different|common) mass, "
        r"but all three possess (?P<equality>the exact same|a similar) (?P<sign>positive|nonnegative) kinetic energy K[.] "
        r"Rank the gliders in order of the (?P<quantity>magnitude|x-component) of their linear momentum, "
        r"from (?P<order>greatest to least|least to greatest)[.]"
    ),
    "ms": (
        r"Tiga peluncur bergerak di atas landasan udara tanpa geseran[.] Setiap peluncur mempunyai jisim yang "
        r"(?P<masses>berbeza|sama), tetapi ketiga-tiganya memiliki tenaga kinetik (?P<sign>positif|bukan negatif) "
        r"K yang (?P<equality>sama tepat|serupa)[.] Susun peluncur mengikut tertib (?P<quantity>magnitud|komponen x) "
        r"momentum linear, daripada (?P<order>paling besar kepada paling kecil|paling kecil kepada paling besar)[.]"
    ),
    "zh": (
        r"三个滑块在无摩擦气垫导轨上运动。每个滑块的质量(?P<masses>不同|相同)，但三者具有"
        r"(?P<equality>完全相同|相近)的(?P<sign>正|非负)动能 K。请将这些滑块按线动量"
        r"(?P<quantity>大小|的 x 分量)(?P<order>从大到小|从小到大)进行排序。"
    ),
}
_MASS = r"M(?:/(?P<divisor>[1-9][0-9]*))?"
_LABELS = {
    "en": (r"(?P<role>Heavy freight|Intermediate|Ultralight) glider "
           rf"\((?P<size>large|medium|small) mass {_MASS}, kinetic energy (?P<energy>K|J)\)"),
    "ms": (r"Peluncur (?P<role>muatan berat|perantaraan|ultraringan) "
           rf"\(jisim (?P<size>besar|sederhana|kecil) {_MASS}, tenaga kinetik (?P<energy>K|J)\)"),
    "zh": (r"(?P<role>重载|中等|超轻)滑块"
           rf"（(?P<size>大|中等|小)质量 {_MASS}，动能 (?P<energy>K|J)）"),
}
_ROLES = {
    "heavy": {"Heavy freight", "large", "muatan berat", "besar", "重载", "大"},
    "intermediate": {"Intermediate", "medium", "perantaraan", "sederhana", "中等"},
    "light": {"Ultralight", "small", "ultraringan", "kecil", "超轻", "小"},
}


def _interpret_prompt(prompt: object) -> dict:
    if not isinstance(prompt, dict) or prompt.keys() != _PROMPTS.keys():
        raise ValueError("BSA371_COMPLETE_MAGNITUDE_RANKING_PROMPT_LOCALES_REQUIRED")
    meanings = {}
    for locale, grammar in _PROMPTS.items():
        sentence = prompt[locale]
        match = re.fullmatch(grammar, sentence) if isinstance(sentence, str) else None
        if match is None:
            raise ValueError("BSA371_UNSUPPORTED_COMPLETE_MAGNITUDE_RANKING_PROMPT")
        meanings[locale] = {
            "gliderCount": 3, "frictionlessAirTrack": True, "commonEnergySymbol": "K",
            "distinctMasses": match["masses"] in {"different", "berbeza", "不同"},
            "exactlyEqualKineticEnergy": match["equality"] in {"the exact same", "sama tepat", "完全相同"},
            "strictlyPositiveKineticEnergy": match["sign"] in {"positive", "positif", "正"},
            "rankingQuantity": ("momentumMagnitude" if match["quantity"] in {"magnitude", "magnitud", "大小"}
                                else "signedMomentumComponent"),
            "descending": match["order"] in {"greatest to least", "paling besar kepada paling kecil", "从大到小"},
        }
    return meanings


def _interpret_items(items: list) -> dict:
    meanings = {locale: {} for locale in _LABELS}
    for item in items:
        labels = item["label"]
        if not isinstance(labels, dict) or labels.keys() != _LABELS.keys():
            raise ValueError("BSA371_COMPLETE_MAGNITUDE_RANKING_LABEL_LOCALES_REQUIRED")
        for locale, grammar in _LABELS.items():
            sentence = labels[locale]
            match = re.fullmatch(grammar, sentence) if isinstance(sentence, str) else None
            if match is None or item["id"] in meanings[locale]:
                raise ValueError("BSA371_UNSUPPORTED_COMPLETE_MAGNITUDE_RANKING_LABEL")
            role = next((role for role, terms in _ROLES.items()
                         if match["role"] in terms and match["size"] in terms), None)
            if role is None:
                raise ValueError("BSA371_GLIDER_NAME_AND_MASS_SIZE_DISAGREE")
            meanings[locale][item["id"]] = {
                "massRole": role, "massRatio": str(Fraction(1, int(match["divisor"] or "1"))),
                "energySymbol": match["energy"],
            }
    return meanings


def _derive_order(*, item_meanings: dict, physics: dict) -> tuple[list[str], dict]:
    labels = item_meanings["en"]
    if any(meaning != labels for meaning in item_meanings.values()):
        raise ValueError("BSA371_GLIDER_LABEL_MEANING_DISAGREES_ACROSS_LOCALES")
    ratios = {item: Fraction(label["massRatio"]) for item, label in labels.items()}
    order = sorted(ratios, key=ratios.__getitem__, reverse=True)
    if (len(set(ratios.values())) != 3 or len(ratios) != 3
            or [labels[item]["massRole"] for item in order] != ["heavy", "intermediate", "light"]
            or any(label["energySymbol"] != "K" for label in labels.values())):
        raise ValueError("BSA371_DISTINCT_ORDERED_MASSES_AT_COMMON_ENERGY_REQUIRED")

    if physics["momentumMagnitudeOrder"] != order or len(physics["models"]) != 2:
        raise ValueError("BSA371_TWO_EQUAL_ENERGY_MAGNITUDE_MODELS_REQUIRED")
    controls = []
    for model in physics["models"]:
        energy = Fraction(model["commonKineticEnergy"])
        reference_mass = Fraction(model["massByItem"][order[0]])
        if min(energy, reference_mass) <= 0:
            raise ValueError("BSA371_POSITIVE_ENERGY_AND_REFERENCE_MASS_REQUIRED")
        masses = {item: ratio * reference_mass for item, ratio in ratios.items()}
        speed_sq = {item: 2 * energy / mass for item, mass in masses.items()}
        magnitude_sq = {item: mass**2 * speed_sq[item] for item, mass in masses.items()}
        magnitude_order = sorted(magnitude_sq, key=magnitude_sq.__getitem__, reverse=True)
        speed_order = sorted(speed_sq, key=speed_sq.__getitem__, reverse=True)
        if (any(magnitude_sq[item] != 2 * mass * energy for item, mass in masses.items())
                or model["massByItem"] != {item: str(value) for item, value in masses.items()}
                or model["speedSquaredByItem"] != {item: str(value) for item, value in speed_sq.items()}
                or model["momentumMagnitudeSquaredByItem"] != {item: str(value) for item, value in magnitude_sq.items()}
                or model["speedOrder"] != speed_order or speed_order != order[::-1]
                or model["momentumMagnitudeOrder"] != magnitude_order or magnitude_order != order):
            raise ValueError("BSA371_EQUAL_ENERGY_MAGNITUDE_ORDER_NOT_DERIVED")
        # Sorting sign(p_x) * p_x**2 preserves signed order for either direction.
        signed_sq = {item: -value if item == order[0] else value for item, value in magnitude_sq.items()}
        signed_order = sorted(signed_sq, key=signed_sq.__getitem__, reverse=True)
        if signed_order != [*order[1:], order[0]]:
            raise ValueError("BSA371_DIRECTION_REVERSAL_CONTROL_NOT_DERIVED")
        controls.append({"heavyReversedSignedOrder": signed_order, "unaffectedMagnitudeOrder": order})

    # Similar energies do not suffice: for any epsilon > 0, the heavier mass
    # 1+epsilon at K=1 ranks below mass 1 at K=1+2*epsilon. Both may move forward.
    epsilon = Fraction(1, 1000)
    heavy, light = (1 + epsilon, Fraction(1)), (Fraction(1), 1 + 2 * epsilon)
    momentum_sq = tuple(2 * mass * energy for mass, energy in (heavy, light))
    if not (heavy[0] > light[0] and momentum_sq[0] < momentum_sq[1]):
        raise ValueError("BSA371_SIMILAR_ENERGY_COUNTERMODEL_NOT_DERIVED")
    return order, {"equalEnergyModels": physics, "directionControls": controls, "similarEnergyControl": {
        "masses": [str(heavy[0]), str(light[0])], "energies": [str(heavy[1]), str(light[1])],
        "momentumMagnitudesSquared": list(map(str, momentum_sq)),
    }}


def independently_prove_momentum_magnitude_ranking_prompt_meaning(*, source_pdf: Path, candidate_path: Path) -> dict:
    if candidate_path.is_symlink() or not candidate_path.is_file():
        raise ValueError("BSA371_SOURCE_BINDING_MISMATCH_EXACT_V20_REQUIRED")
    raw = candidate_path.read_bytes()
    if sha256(raw).hexdigest() != _CANDIDATE_SHA:
        raise ValueError("BSA371_SOURCE_BINDING_MISMATCH_EXACT_V20_REQUIRED")
    package = json.loads(raw)
    activities = package["activities"]
    if len(activities) != 18:
        raise ValueError("BSA371_FROZEN_SIXTEENTH_ACTIVITY_REQUIRED")
    activity = activities[_POSITION - 1]
    if (activity["id"], activity["type"], activity.get("interactionMode")) != (_ACTIVITY, "interactive", "ordering"):
        raise ValueError("BSA371_FROZEN_SIXTEENTH_ACTIVITY_REQUIRED")
    prompt = activity[_SURFACE]
    meanings = _interpret_prompt(prompt)
    interaction = activity["interaction"]
    item_meanings = _interpret_items(interaction["items"])
    source = independently_prove_momentum_magnitude_ranking_explanation(source_pdf=source_pdf, candidate_path=candidate_path)
    order, exact_models = _derive_order(item_meanings=item_meanings, physics=source["physics"])
    derived = {
        "gliderCount": len(order), "frictionlessAirTrack": True, "commonEnergySymbol": "K",
        "distinctMasses": True, "exactlyEqualKineticEnergy": True, "strictlyPositiveKineticEnergy": True,
        "rankingQuantity": "momentumMagnitude", "descending": True,
    }
    if any(meaning != derived for meaning in meanings.values()) or interaction.get("correctOrder") != order:
        raise ValueError("BSA371_PROMPT_MEANING_DISAGREES_WITH_SERWAY_MAGNITUDE_RANKING")

    queue = plan_full_semantic_proofs(package=package, source_sha256=_SOURCE_SHA)
    hits = [row for row in queue["tasks"] if row["activityId"] == _ACTIVITY
            and row["kind"] == _KIND and row["surfacePath"] == _SURFACE]
    if (queue["taskCount"] != 429 or len(hits) != 1 or hits[0]["surfaceSha256"] != _digest(prompt)
            or hits[0]["activitySha256"] != source["activitySha256"] or hits[0]["taskId"] == source["taskId"]):
        raise ValueError("BSA371_CANONICAL_MAGNITUDE_RANKING_PROMPT_TASK_NOT_REDERIVED")
    if (sha256(candidate_path.read_bytes()).hexdigest() != _CANDIDATE_SHA
            or sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA):
        raise ValueError("BSA371_SOURCE_BINDING_MISMATCH_SOURCE_OR_CANDIDATE_CHANGED_DURING_PROOF")

    proof = {
        **hits[0], "sourceSha256": _SOURCE_SHA, "candidateSha256": _CANDIDATE_SHA,
        "sourcePageIndex": source["sourcePageIndex"], "sourcePassageSha256": source["sourcePassageSha256"],
        "sourcePhysicsPremisesSha256": source["sourcePhysicsPremisesSha256"],
        "localeMeanings": meanings, "localeItemMeanings": item_meanings, "derivedMeaning": derived,
        "derivedOrder": order, "exactModels": exact_models,
        "academicTaskAccepted": False, "completeAcademicProofGatesStillOpen": 90,
        "newProviderCalls": 0, "publicationAuthorized": False,
    }
    return {**proof, "witnessSha256": _digest(proof)}
