"""Original Serway proof of the Interactive 04 classification prompt."""
from __future__ import annotations

from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path
import re

from app_generator.runtime.v3_selected_textbook_scientific_provenance import _source_activity_anchors
from app_generator.validation.full_semantic_proof_queue import LANGS, SHA, plan_full_semantic_proofs
from app_generator.validation.section91_energy_momentum_contrast_explanation_proof import _ACTIVITY, _models
from app_generator.validation.section91_formal_physics import _CANDIDATE_SHA, _SOURCE_SHA, _digest, _source_axioms
from app_generator.validation.section91_mechanics_models_explanation_proof import _conversion_model, _particle
from app_generator.validation.source_passages import extract_pages

_POSITION = 13
_KIND = "TRILINGUAL_MEANING_EQUIVALENCE"
_SURFACE = "prompt"
_PREMISES = (
    "linear momentum is a vector",
    "defined to be the product of the mass and velocity",
    "kinetic energy can transform",
    "only one type of linear momentum",
)
_GRAMMARS = {
    "en": (r"(?P<action>Classify|Compare) (?P<scope>each|some) physical characteristic based on whether it "
           r"describes (?P<first>linear momentum|kinetic energy) or (?P<second>linear momentum|kinetic energy)[.]"),
    "ms": (r"(?P<action>Kelaskan|Bandingkan) (?P<scope>setiap|beberapa) ciri fizikal berdasarkan sama ada ia "
           r"menerangkan (?P<first>momentum linear|tenaga kinetik) atau (?P<second>momentum linear|tenaga kinetik)[.]"),
    "zh": (r"根据(?P<scope>每个|部分)物理特征是描述(?P<first>线动量|动能)还是(?P<second>线动量|动能)，"
           r"对它们进行(?P<action>分类|比较)。"),
}
_TARGET_LABELS = {
    "target-momentum": ("Linear Momentum", "Momentum Linear", "线动量"),
    "target-energy": ("Kinetic Energy", "Tenaga Kinetik", "动能"),
}
_STATEMENT_LABELS = {
    "velocityAlignedVector": (
        "Vector quantity pointing in the direction of the object's velocity.",
        "Kuantiti vektor yang menghala mengikut arah halaju objek.",
        "方向与物体速度方向一致的矢量。",
    ),
    "conversionDuringInteraction": (
        "Can transform into potential or thermal internal states during an interaction.",
        "Boleh berubah bentuk menjadi keadaan keupayaan atau haba dalaman semasa interaksi.",
        "在相互作用过程中可以转化为势能或热内能状态。",
    ),
    "possibleOppositeMotionCancellation": (
        "Can sum to zero for two objects moving at identical speeds in opposite directions.",
        "Boleh berjumlah sifar bagi dua objek yang bergerak pada laju serupa dalam arah bertentangan.",
        "对于以相同速率沿相反方向运动的两个物体，其总和可以为零。",
    ),
    "nonnegativeScalarSum": (
        "Strictly non-negative scalar quantity that cannot cancel out to zero when constituent objects are moving.",
        "Kuantiti skalar yang sentiasa bukan negatif dan tidak boleh saling membatal menjadi sifar apabila objek juzuk sedang bergerak.",
        "严格非负的标量，当构成系统的各物体在运动时其总和不可能抵消为零。",
    ),
}


def _prompt_meanings(prompt: dict) -> dict:
    if not isinstance(prompt, dict) or prompt.keys() != _GRAMMARS.keys():
        raise ValueError("BSA364_COMPLETE_CONTRAST_PROMPT_LOCALES_REQUIRED")
    meanings = {}
    for index, locale in enumerate(LANGS):
        text = prompt[locale]
        match = re.fullmatch(_GRAMMARS[locale], text) if isinstance(text, str) else None
        if match is None:
            raise ValueError("BSA364_UNSUPPORTED_COMPLETE_CONTRAST_PROMPT")
        categories = {labels[index].casefold(): target for target, labels in _TARGET_LABELS.items()}
        meanings[locale] = {
            "classify": match["action"] in {"Classify", "Kelaskan", "分类"},
            "eachPhysicalCharacteristic": match["scope"] in {"each", "setiap", "每个"},
            "categories": sorted({categories[match["first"]], categories[match["second"]]}),
        }
    expected = {"classify": True, "eachPhysicalCharacteristic": True, "categories": sorted(_TARGET_LABELS)}
    if any(meaning != expected for meaning in meanings.values()):
        raise ValueError("BSA364_CONTRAST_PROMPT_MEANING_DISAGREES_WITH_CLASSIFICATION")
    return meanings


def _derive_placements() -> tuple[dict[str, str], dict]:
    mass, velocity = F(5, 3), (F(3, 5), F(4, 5))
    x, y = velocity
    momentum, kinetic = _particle(mass, velocity)
    px, py = momentum
    rotated, rotated_kinetic = _particle(mass, (-y, x))
    resting, rest_kinetic = _particle(mass, (F(0), F(0)))
    # p = mv is covariant under a quarter turn. K = m(v·v)/2 is
    # invariant, positive for motion and zero at rest.
    if (momentum != (mass * x, mass * y) or x * py != y * px or x * px + y * py <= 0
            or rotated != (-py, px) or rotated == momentum or resting != (0, 0)
            or kinetic != mass * (x**2 + y**2) / 2 or kinetic <= 0
            or rotated_kinetic != kinetic or rest_kinetic != 0):
        raise ValueError("BSA364_DIRECTION_AND_SCALAR_ENERGY_NOT_DERIVED")

    opposed = _models()
    cancellations = []
    for pair in opposed:
        m1, m2, speed = (F(pair[key]) for key in ("mass1", "mass2", "speed"))
        total = F(pair["netMomentum"])
        energy = F(pair["totalKineticEnergy"])
        if (min(m1, m2, speed) <= 0 or total != (m1 - m2) * speed
                or energy != (m1 + m2) * speed**2 / 2 or energy <= 0
                or pair["momentumCancels"] is not (total == 0)):
            raise ValueError("BSA364_OPPOSITE_MOTION_CONTRAST_NOT_DERIVED")
        cancellations.append(total == 0)
    if set(cancellations) != {False, True}:
        raise ValueError("BSA364_EQUAL_AND_UNEQUAL_MASS_CONTROLS_REQUIRED")

    # Separate closed-pair contacts with a spring and with sticking. The
    # kinetic loss enters a different energy store in each contact.
    conversion = _conversion_model((F(2), F(3)), velocity, (F(2, 3), F(-5, 4)), F(5, 2), F(3, 2))
    loss = F(conversion["kineticEnergyBefore"]) - F(conversion["kineticEnergyAtCommonVelocity"])
    total_before = conversion["totalMomentumBefore"]
    if (loss <= 0 or loss != F(conversion["springPotentialEnergyGain"])
            or loss != F(conversion["inelasticInternalEnergyGain"])
            or total_before != conversion["totalMomentumAtMaximumCompression"]
            or total_before != conversion["totalMomentumAfterSticking"]):
        raise ValueError("BSA364_ENERGY_CONVERSION_AND_MOMENTUM_CONSERVATION_NOT_DERIVED")

    return {
        "velocityAlignedVector": "target-momentum",
        "conversionDuringInteraction": "target-energy",
        "possibleOppositeMotionCancellation": "target-momentum",
        "nonnegativeScalarSum": "target-energy",
    }, {
        "mass": str(mass), "velocity": list(map(str, velocity)), "momentum": list(map(str, momentum)),
        "rotatedMomentum": list(map(str, rotated)), "restMomentum": list(map(str, resting)),
        "kineticEnergy": str(kinetic), "rotatedKineticEnergy": str(rotated_kinetic),
        "restKineticEnergy": str(rest_kinetic), "opposedMotion": opposed, "conversion": conversion,
    }


def _interpret_classification(interaction: dict, by_statement: dict[str, str]) -> dict:
    items, targets, placements = (interaction[key] for key in ("items", "targets", "placements"))
    if (len(items) != len(by_statement) or len({item["id"] for item in items}) != len(by_statement)
            or len(targets) != len(_TARGET_LABELS) or {target["id"] for target in targets} != _TARGET_LABELS.keys()
            or any(row["label"].keys() != _GRAMMARS.keys() for row in [*items, *targets])):
        raise ValueError("BSA364_TRILINGUAL_CONTRAST_CLASSIFICATION_ROSTER_CHANGED")
    recorded = {row["itemId"]: row["targetId"] for row in placements}
    results = {}
    for index, locale in enumerate(LANGS):
        if any(target["label"][locale] != _TARGET_LABELS[target["id"]][index] for target in targets):
            raise ValueError("BSA364_CONTRAST_TARGET_MEANING_CHANGED")
        lexicon = {labels[index]: meaning for meaning, labels in _STATEMENT_LABELS.items()}
        statements = {item["id"]: lexicon.get(item["label"][locale]) for item in items}
        if (set(statements.values()) != by_statement.keys()
                or (results and statements != results[LANGS[0]]["statements"])):
            raise ValueError("BSA364_CONTRAST_STATEMENT_MEANING_DISAGREES_ACROSS_LOCALES")
        derived = {item_id: by_statement[meaning] for item_id, meaning in statements.items()}
        if len(placements) != len(derived) or recorded != derived:
            raise ValueError("BSA364_CONTRAST_PLACEMENTS_DISAGREE_WITH_SOURCE_PHYSICS")
        results[locale] = {"statements": statements, "derivedPlacements": derived}
    return results


def independently_prove_contrast_prompt_meaning(*, source_pdf: Path, candidate_path: Path) -> dict:
    if any(path.is_symlink() or not path.is_file() for path in (source_pdf, candidate_path)):
        raise ValueError("BSA364_SOURCE_BINDING_MISMATCH_EXACT_SERWAY_AND_V20_REQUIRED")
    raw = candidate_path.read_bytes()
    if sha256(raw).hexdigest() != _CANDIDATE_SHA or sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA:
        raise ValueError("BSA364_SOURCE_BINDING_MISMATCH_EXACT_SERWAY_AND_V20_REQUIRED")
    package = json.loads(raw)
    activities = package["activities"]
    if len(activities) != 18:
        raise ValueError("BSA364_FROZEN_THIRTEENTH_ACTIVITY_REQUIRED")
    activity = activities[_POSITION - 1]
    if (activity["id"], activity["type"], activity.get("interactionMode")) != (_ACTIVITY, "interactive", "classification"):
        raise ValueError("BSA364_FROZEN_THIRTEENTH_ACTIVITY_REQUIRED")
    prompt = activity[_SURFACE]
    meanings = _prompt_meanings(prompt)
    axioms = _source_axioms(source_pdf, _SOURCE_SHA)
    if any(axioms.get(premise, 0) < 1 for premise in _PREMISES):
        raise ValueError("BSA364_ORIGINAL_CONTRAST_PREMISES_MISSING")
    by_statement, models = _derive_placements()
    placements = _interpret_classification(activity["interaction"], by_statement)
    if sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA:
        raise ValueError("BSA364_SOURCE_CHANGED_BEFORE_EXTRACTION")
    pages = extract_pages(source_pdf)
    if sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA:
        raise ValueError("BSA364_SOURCE_CHANGED_DURING_EXTRACTION")
    anchor, = _source_activity_anchors(pages=pages, activities=[activity])
    page, passage_sha = anchor.get("physicalPage"), anchor.get("passageSha256")
    if (anchor.get("activityId") != _ACTIVITY or anchor.get("uniquePagePassageLocated") is not True
            or type(page) is not int or not 1 <= page <= len(pages)
            or not isinstance(passage_sha, str) or not SHA.fullmatch(passage_sha)):
        raise ValueError("BSA364_ORIGINAL_CONTRAST_ANCHOR_MISSING")

    queue = plan_full_semantic_proofs(package=package, source_sha256=_SOURCE_SHA)
    hits = [row for row in queue["tasks"] if row["activityId"] == _ACTIVITY
            and row["kind"] == _KIND and row["surfacePath"] == _SURFACE]
    if queue["taskCount"] != 429 or len(hits) != 1 or hits[0]["surfaceSha256"] != _digest(prompt):
        raise ValueError("BSA364_CANONICAL_CONTRAST_PROMPT_TASK_NOT_REDERIVED")
    if (sha256(candidate_path.read_bytes()).hexdigest() != _CANDIDATE_SHA
            or sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA):
        raise ValueError("BSA364_SOURCE_BINDING_MISMATCH_SOURCE_OR_CANDIDATE_CHANGED_DURING_PROOF")
    return {
        **hits[0], "sourceSha256": _SOURCE_SHA, "candidateSha256": _CANDIDATE_SHA,
        "sourcePageIndex": page, "sourcePassageSha256": passage_sha,
        "sourcePhysicsPremisesSha256": _digest(sorted(axioms.items())),
        "localeMeanings": meanings, "localePlacements": placements, "exactModels": models,
        "academicTaskAccepted": False, "completeAcademicProofGatesStillOpen": 90,
        "newProviderCalls": 0, "publicationAuthorized": False,
    }
