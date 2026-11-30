"""Source-bound interpretation of the complete Interactive 03 selection prompt."""
from __future__ import annotations

from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path
import re

from app_generator.runtime.v3_selected_textbook_scientific_provenance import _source_activity_anchors
from app_generator.validation.full_semantic_proof_queue import LANGS, SHA, plan_full_semantic_proofs
from app_generator.validation.section91_formal_physics import _CANDIDATE_SHA, _SOURCE_SHA, _digest, _source_axioms
from app_generator.validation.section91_momentum_properties_explanation_proof import _ACTIVITY, _ITEMS
from app_generator.validation.source_passages import extract_pages

_POSITION = 12
_KIND = "TRILINGUAL_MEANING_EQUIVALENCE"
_PREMISES = (
    "defined to be the product of the mass and velocity",
    "linear momentum is a vector",
    "dimensions ml/t",
    "isolated system",
    "kinetic energy can transform",
    "only one type of linear momentum",
)
_PROMPTS = {
    "en": (r"(?P<action>Select|Reject) (?P<scope>all|one) statements that "
           r"(?P<accuracy>accurately|inaccurately) describe the fundamental physical properties "
           r"(?P<coverage>and|or) definitions of linear momentum[.]"),
    "ms": (r"(?P<action>Pilih|Tolak) (?P<scope>semua|satu) pernyataan yang menghuraikan dengan "
           r"(?P<accuracy>tepat|tidak tepat) sifat fizikal (?P<coverage>dan|atau) "
           r"definisi asas bagi momentum linear[.]"),
    "zh": (r"(?P<action>选择|排除)(?P<scope>所有|一条)(?P<accuracy>准确|不准确)描述"
           r"线动量基本物理性质(?P<coverage>和|或)定义的陈述。"),
}
# The recognized complete labels identify propositions. The source and exact
# models below determine their truth independently of the answer key.
_STATEMENTS = {
    "velocityAlignedVector": (
        "Linear momentum is a vector quantity whose direction is identical to the velocity vector of the particle.",
        "Momentum linear ialah kuantiti vektor yang arahnya adalah serupa dengan vektor halaju zarah tersebut.",
        "线动量是矢量，其方向与质点的速度矢量完全相同。",
    ),
    "momentumDimensionsAndSIUnit": (
        "The dimensions of linear momentum are ML/T, and its SI unit is kilogram-meter per second (kg·m/s).",
        "Dimensi bagi momentum linear ialah ML/T, dan unit SI baginya ialah kilogram-meter sesaat (kg·m/s).",
        "线动量的量纲为 ML/T，其国际单位为千克·米/秒（kg·m/s）。",
    ),
    "headingIndependentScalar": (
        "Linear momentum is a scalar quantity because it is simply the amount of motion an object possesses regardless of heading.",
        "Momentum linear ialah kuantiti skalar kerana ia hanyalah jumlah gerakan yang dimiliki oleh objek tanpa mengira arah pergerakan.",
        "线动量是标量，因为它仅仅是物体所具有的运动量，与运动方向无关。",
    ),
    "alternativeMomentumForms": (
        "Linear momentum frequently converts into other forms of momentum, such as potential momentum or thermal momentum.",
        "Momentum linear kerap bertukar menjadi bentuk momentum lain, seperti momentum keupayaan atau momentum terma.",
        "线动量经常转化为其他形式的动量，例如势动量或热动量。",
    ),
}


def _interpret_prompt(prompt: dict) -> dict:
    if not isinstance(prompt, dict) or prompt.keys() != _PROMPTS.keys():
        raise ValueError("BSA362_COMPLETE_MOMENTUM_PROPERTIES_PROMPT_LOCALES_REQUIRED")
    meanings = {}
    for locale, grammar in _PROMPTS.items():
        text = prompt[locale]
        match = re.fullmatch(grammar, text) if isinstance(text, str) else None
        if match is None:
            raise ValueError("BSA362_UNSUPPORTED_COMPLETE_MOMENTUM_PROPERTIES_PROMPT")
        meanings[locale] = {
            "select": match["action"] in {"Select", "Pilih", "选择"},
            "allStatements": match["scope"] in {"all", "semua", "所有"},
            "accurateStatements": match["accuracy"] in {"accurately", "tepat", "准确"},
            "coversPropertiesAndDefinitions": match["coverage"] in {"and", "dan", "和"},
            "quantity": "linearMomentum",
        }
    if any(not all(meaning.values()) for meaning in meanings.values()):
        raise ValueError("BSA362_PROMPT_MEANING_DISAGREES_WITH_SELECT_ALL_TRUE_STATEMENTS")
    return meanings


def _momentum(mass: F, velocity: tuple[F, F]) -> tuple[F, F]:
    x, y = velocity
    return mass * x, mass * y


def _exact_models() -> dict:
    mass, duration = F(5, 2), F(4, 3)
    displacement = (F(2), F(-3))
    vx, vy = velocity = tuple(component / duration for component in displacement)
    px, py = momentum = _momentum(mass, velocity)
    reversed_momentum = _momentum(mass, (-vx, -vy))
    rotated_momentum = _momentum(mass, (-vy, vx))
    at_rest = _momentum(mass, (F(0), F(0)))
    if (px * vy != py * vx or px * vx + py * vy <= 0 or at_rest != (0, 0)
            or reversed_momentum != (-px, -py) or rotated_momentum != (-py, px)
            or len({momentum, reversed_momentum, rotated_momentum}) != 3
            or sum(p**2 for p in rotated_momentum) != px**2 + py**2):
        raise ValueError("BSA362_VECTOR_DIRECTION_AND_MAGNITUDE_NOT_DERIVED")

    # p = m (displacement / time). Scale each SI base dimension separately.
    scaled_momenta = tuple(
        _momentum(mass * mass_scale, tuple(component * length_scale / (duration * time_scale)
                                           for component in displacement))
        for mass_scale, length_scale, time_scale in ((2, 1, 1), (1, 2, 1), (1, 1, 2))
    )
    exponents = [next((n for n in (-1, 0, 1) if scaled == (px * F(2)**n, py * F(2)**n)), None)
                 for scaled in scaled_momenta]
    if exponents != [1, 1, -1]:
        raise ValueError("BSA362_MOMENTUM_SI_SCALING_NOT_DERIVED")

    # Isolated perfectly inelastic collision with a stationary target. The
    # loss of bulk kinetic energy does not create another momentum quantity.
    target_mass = F(7, 3)
    combined = mass + target_mass
    common_velocity = tuple(p / combined for p in momentum)
    projectile_after = _momentum(mass, common_velocity)
    target_after = _momentum(target_mass, common_velocity)
    total_after = tuple(a + b for a, b in zip(projectile_after, target_after, strict=True))
    speed_squared = vx**2 + vy**2
    loss = mass * speed_squared / 2 - combined * sum(v**2 for v in common_velocity) / 2
    reduced_mass = mass * target_mass / combined
    if (total_after != momentum or projectile_after == momentum or target_after == at_rest
            or loss <= 0 or loss != reduced_mass * speed_squared / 2):
        raise ValueError("BSA362_COLLISION_TRANSFER_AND_ENERGY_LOSS_NOT_DERIVED")
    return {
        "mass": str(mass), "velocity": list(map(str, velocity)), "momentum": list(map(str, momentum)),
        "reversedMomentum": list(map(str, reversed_momentum)), "rotatedMomentum": list(map(str, rotated_momentum)),
        "restMomentum": list(map(str, at_rest)), "dimensionExponentsMLT": exponents,
        "collisionTargetMass": str(target_mass), "collisionProjectileMomentum": list(map(str, projectile_after)),
        "collisionTargetMomentum": list(map(str, target_after)), "kineticEnergyLoss": str(loss),
    }


def _interpret_selections(interaction: dict, truth: dict) -> dict:
    items = interaction["items"]
    if [item["id"] for item in items] != _ITEMS or any(item["label"].keys() != _PROMPTS.keys() for item in items):
        raise ValueError("BSA362_TRILINGUAL_SELECTION_ROSTER_CHANGED")
    results = {}
    for index, locale in enumerate(LANGS):
        lexicon = {labels[index]: proposition for proposition, labels in _STATEMENTS.items()}
        meanings = {item["id"]: lexicon.get(item["label"][locale]) for item in items}
        if set(meanings.values()) != truth.keys() or (results and meanings != results[LANGS[0]]["statements"]):
            raise ValueError("BSA362_SELECTION_STATEMENT_MEANING_DISAGREES_ACROSS_LOCALES")
        selected = [item_id for item_id, proposition in meanings.items() if truth[proposition]]
        if selected != interaction["correctSelections"]:
            raise ValueError("BSA362_SELECTION_KEY_DISAGREES_WITH_SOURCE_PHYSICS")
        results[locale] = {"statements": meanings, "derivedSelections": selected}
    return results


def independently_prove_momentum_properties_prompt_meaning(*, source_pdf: Path, candidate_path: Path) -> dict:
    if any(path.is_symlink() or not path.is_file() for path in (source_pdf, candidate_path)):
        raise ValueError("BSA362_SOURCE_BINDING_MISMATCH_EXACT_SERWAY_AND_V20_REQUIRED")
    raw = candidate_path.read_bytes()
    if sha256(raw).hexdigest() != _CANDIDATE_SHA or sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA:
        raise ValueError("BSA362_SOURCE_BINDING_MISMATCH_EXACT_SERWAY_AND_V20_REQUIRED")
    package = json.loads(raw)
    activities = package["activities"]
    if len(activities) != 18:
        raise ValueError("BSA362_FROZEN_TWELFTH_ACTIVITY_REQUIRED")
    activity = activities[_POSITION - 1]
    if (activity["id"], activity["type"], activity.get("interactionMode")) != (_ACTIVITY, "interactive", "selection"):
        raise ValueError("BSA362_FROZEN_TWELFTH_ACTIVITY_REQUIRED")
    prompt = activity["prompt"]
    meanings = _interpret_prompt(prompt)
    axioms = _source_axioms(source_pdf, _SOURCE_SHA)
    if any(axioms.get(premise, 0) < 1 for premise in _PREMISES):
        raise ValueError("BSA362_ORIGINAL_MOMENTUM_PROPERTIES_PREMISES_MISSING")
    models = _exact_models()
    # For positive mass, scalar multiplication preserves the direction of
    # every nonzero velocity. At rest both vectors vanish. The original
    # one-kind premise rules out the proposed alternative momentum forms.
    truth = {
        "velocityAlignedVector": True,
        "momentumDimensionsAndSIUnit": models["dimensionExponentsMLT"] == [1, 1, -1],
        "headingIndependentScalar": models["momentum"] == models["reversedMomentum"],
        "alternativeMomentumForms": False,
    }
    selections = _interpret_selections(activity["interaction"], truth)
    if sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA:
        raise ValueError("BSA362_SOURCE_CHANGED_BEFORE_EXTRACTION")
    pages = extract_pages(source_pdf)
    if sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA:
        raise ValueError("BSA362_SOURCE_CHANGED_DURING_EXTRACTION")
    anchor, = _source_activity_anchors(pages=pages, activities=[activity])
    page, passage_sha = anchor.get("physicalPage"), anchor.get("passageSha256")
    if (anchor.get("activityId") != _ACTIVITY or anchor.get("uniquePagePassageLocated") is not True
            or type(page) is not int or not 1 <= page <= len(pages)
            or not isinstance(passage_sha, str) or not SHA.fullmatch(passage_sha)):
        raise ValueError("BSA362_ORIGINAL_MOMENTUM_PROPERTIES_ANCHOR_MISSING")

    queue = plan_full_semantic_proofs(package=package, source_sha256=_SOURCE_SHA)
    hits = [row for row in queue["tasks"] if row["activityId"] == _ACTIVITY
            and row["kind"] == _KIND and row["surfacePath"] == "prompt"]
    if queue["taskCount"] != 429 or len(hits) != 1 or hits[0]["surfaceSha256"] != _digest(prompt):
        raise ValueError("BSA362_CANONICAL_MOMENTUM_PROPERTIES_PROMPT_TASK_NOT_REDERIVED")
    if (sha256(candidate_path.read_bytes()).hexdigest() != _CANDIDATE_SHA
            or sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA):
        raise ValueError("BSA362_SOURCE_BINDING_MISMATCH_SOURCE_OR_CANDIDATE_CHANGED_DURING_PROOF")
    return {
        **hits[0], "sourceSha256": _SOURCE_SHA, "candidateSha256": _CANDIDATE_SHA,
        "sourcePageIndex": page, "sourcePassageSha256": passage_sha,
        "sourcePhysicsPremisesSha256": _digest(sorted(axioms.items())),
        "localeMeanings": meanings, "localeSelections": selections, "statementTruth": truth, "exactModels": models,
        "academicTaskAccepted": False, "completeAcademicProofGatesStillOpen": 90,
        "newProviderCalls": 0, "publicationAuthorized": False,
    }
