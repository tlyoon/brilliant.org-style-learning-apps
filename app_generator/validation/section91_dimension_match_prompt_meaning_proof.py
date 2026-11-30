"""Source-bound interpretation of the full Interactive 02 matching prompt."""
from __future__ import annotations

from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path
import re

from app_generator.runtime.v3_selected_textbook_scientific_provenance import _source_activity_anchors
from app_generator.validation.full_semantic_proof_queue import SHA, plan_full_semantic_proofs
from app_generator.validation.section91_dimension_match_explanation_proof import _ACTIVITY
from app_generator.validation.section91_formal_physics import _CANDIDATE_SHA, _SOURCE_SHA, _digest, _source_axioms
from app_generator.validation.source_passages import extract_pages

_POSITION = 11
_KIND = "TRILINGUAL_MEANING_EQUIVALENCE"
_PREMISES = (
    "defined to be the product of the mass and velocity",
    "time rate of change of the linear momentum",
    "dimensions ml/t",
)
_PROMPTS = {
    "en": (
        r"(?P<action>Match|Compare) (?P<scope>each|some) physical quantity to its corresponding "
        r"physical definition (?P<conjunction>and|or) base SI dimensional representation[.]"
    ),
    "ms": (
        r"(?P<action>Padankan|Bandingkan) (?P<scope>setiap|beberapa) kuantiti fizik dengan "
        r"definisi fizikal (?P<conjunction>dan|atau) perwakilan dimensi SI asas yang sepadan[.]"
    ),
    "zh": (
        r"将(?P<scope>每个|部分)物理量与其对应的物理定义(?P<conjunction>及|或)"
        r"基本国际单位制（SI）量纲表示进行(?P<action>匹配|比较)。"
    ),
}
_ITEM_NAMES = {
    "item-linear-momentum": ("Linear momentum", "Momentum linear", "线动量"),
    "item-net-force": ("Net force", "Daya padu", "合外力"),
    "item-velocity": ("Velocity", "Halaju", "速度"),
}
_DEFINITIONS = {
    "massTimesVelocity": (
        "Product of mass and velocity", "Hasil darab jisim dan halaju", "质量与速度的乘积",
    ),
    "momentumRate": (
        "Time rate of change of linear momentum",
        "Kadar perubahan momentum linear terhadap masa", "线动量对时间的变化率",
    ),
    "positionRate": (
        "Time rate of change of position",
        "Kadar perubahan kedudukan terhadap masa", "位置对时间的变化率",
    ),
}
_UNIT = r"(?:(?P<newton>N) \()?(?P<kg>kg·)?m/s(?P<second_squared>²)?(?(newton)\))"
_DIMENSION = r"(?P<mass>M)?L/T(?P<time_squared>²)?"
_TARGETS = {
    "en": rf"{{definition}} with SI unit {_UNIT} and dimensions {_DIMENSION}",
    "ms": rf"{{definition}} dengan unit SI {_UNIT} dan dimensi {_DIMENSION}",
    "zh": rf"{{definition}}，SI单位为 {_UNIT}，量纲为 {_DIMENSION}",
}


def _interpret_prompt(prompt: object) -> dict:
    if not isinstance(prompt, dict) or prompt.keys() != _PROMPTS.keys():
        raise ValueError("BSA359_COMPLETE_DIMENSION_PROMPT_LOCALES_REQUIRED")
    meanings = {}
    for locale, grammar in _PROMPTS.items():
        match = re.fullmatch(grammar, prompt[locale]) if isinstance(prompt[locale], str) else None
        if match is None:
            raise ValueError("BSA359_UNSUPPORTED_COMPLETE_DIMENSION_PROMPT")
        meanings[locale] = {
            "match": match["action"] in {"Match", "Padankan", "匹配"},
            "eachQuantity": match["scope"] in {"each", "setiap", "每个"},
            "requiresBothDefinitionAndBaseSIDimensions": match["conjunction"] in {"and", "dan", "及"},
        }
    return meanings


def _interpret_target(label: str, locale: str, language_index: int) -> dict:
    definitions = {names[language_index]: key for key, names in _DEFINITIONS.items()}
    phrases = "|".join(map(re.escape, definitions))
    grammar = _TARGETS[locale].format(definition=rf"(?P<definition>{phrases})")
    match = re.fullmatch(grammar, label)
    if match is None:
        raise ValueError("BSA359_UNSUPPORTED_COMPLETE_DIMENSION_TARGET")
    return {
        "definition": definitions[match["definition"]],
        "dimensions": [int(bool(match["mass"])), 1, -1 - int(bool(match["time_squared"]))],
        "baseSIUnits": [int(bool(match["kg"])), 1, -1 - int(bool(match["second_squared"]))],
        "namedSIUnit": match["newton"],
    }


def _dimension_signatures() -> dict:
    # Dimension exponents in the order mass, length, time. A derivative
    # subtracts the time exponent vector and a product adds the exponents.
    mass, length, time = (1, 0, 0), (0, 1, 0), (0, 0, 1)
    velocity = [x - t for x, t in zip(length, time, strict=True)]
    momentum = [m + v for m, v in zip(mass, velocity, strict=True)]
    force = [p - t for p, t in zip(momentum, time, strict=True)]
    return {
        "item-linear-momentum": ("massTimesVelocity", momentum, None),
        "item-net-force": ("momentumRate", force, "N"),
        "item-velocity": ("positionRate", velocity, None),
    }


def _match_interaction(interaction: dict, signatures: dict) -> dict:
    items = interaction["items"]
    targets = interaction["targets"]
    placements = interaction["placements"]
    if (sorted(row["id"] for row in items) != sorted(signatures)
            or len(targets) != len(signatures) or len({row["id"] for row in targets}) != len(targets)
            or len(placements) != len(signatures)):
        raise ValueError("BSA359_DIMENSION_MATCH_ROSTER_CHANGED")
    expected = {
        item: {"definition": law, "dimensions": dimensions, "baseSIUnits": dimensions, "namedSIUnit": unit}
        for item, (law, dimensions, unit) in signatures.items()
    }
    derived = {}
    for index, locale in enumerate(_PROMPTS):
        if any(row["label"].keys() != _PROMPTS.keys()
               or row["label"][locale] != _ITEM_NAMES[row["id"]][index] for row in items):
            raise ValueError("BSA359_DIMENSION_MATCH_ITEM_MEANING_CHANGED")
        matches = {}
        for target in targets:
            if target["label"].keys() != _PROMPTS.keys():
                raise ValueError("BSA359_COMPLETE_DIMENSION_TARGET_LOCALES_REQUIRED")
            meaning = _interpret_target(target["label"][locale], locale, index)
            hits = [item for item, signature in expected.items() if meaning == signature]
            if len(hits) != 1 or hits[0] in matches:
                raise ValueError("BSA359_DIMENSION_TARGET_DISAGREES_WITH_DERIVATION")
            matches[hits[0]] = target["id"]
        derived[locale] = matches
    if any(matches != {row["itemId"]: row["targetId"] for row in placements} for matches in derived.values()):
        raise ValueError("BSA359_DIMENSION_MATCH_PLACEMENTS_DISAGREE")
    return derived


def _motion(*, mass: F, coefficients: tuple[F, ...], time: F) -> dict:
    # Differentiate the position polynomial, then multiply by constant mass.
    velocity = sum(power * term * time ** (power - 1) for power, term in enumerate(coefficients) if power >= 1)
    acceleration = sum(power * (power - 1) * term * time ** (power - 2)
                       for power, term in enumerate(coefficients) if power >= 2)
    return {"item-velocity": velocity, "item-linear-momentum": mass * velocity, "item-net-force": mass * acceleration}


def _exact_models(signatures: dict) -> list[dict]:
    models = []
    for mass, coefficients, time, scales in (
        (F(2), (F(1), F(3), F(5, 4), F(0)), F(1, 2), (F(2), F(3), F(5))),
        (F(5, 2), (F(-1), F(-2), F(0), F(2, 3)), F(3, 2), (F(1, 3), F(7, 2), F(4, 3))),
    ):
        base = _motion(mass=mass, coefficients=coefficients, time=time)
        initial = _motion(mass=mass, coefficients=coefficients, time=F(0))
        mass_scale, length_scale, time_scale = scales
        rescaled = _motion(
            mass=mass * mass_scale,
            coefficients=tuple(term * length_scale / time_scale**power for power, term in enumerate(coefficients)),
            time=time * time_scale,
        )
        if (not all(base.values()) or len(set(base.values())) != len(signatures)
                or base["item-net-force"] == base["item-linear-momentum"] / time):
            raise ValueError("BSA359_EXACT_MOTION_MODEL_DOES_NOT_DISTINGUISH_MATCHES")
        for item, (_, exponents, _) in signatures.items():
            m, l, t = exponents
            if rescaled[item] != base[item] * mass_scale**m * length_scale**l * time_scale**t:
                raise ValueError("BSA359_DIMENSIONAL_SCALING_NOT_DERIVED")
        models.append({
            "mass": str(mass), "positionCoefficients": list(map(str, coefficients)), "time": str(time),
            "baseScales": list(map(str, scales)), "initial": {key: str(value) for key, value in initial.items()},
            "evaluated": {key: str(value) for key, value in base.items()},
            "rescaled": {key: str(value) for key, value in rescaled.items()},
        })
    return models


def independently_prove_dimension_match_prompt_meaning(*, source_pdf: Path, candidate_path: Path) -> dict:
    if any(path.is_symlink() or not path.is_file() for path in (source_pdf, candidate_path)):
        raise ValueError("BSA359_SOURCE_BINDING_MISMATCH_EXACT_SERWAY_AND_V20_REQUIRED")
    raw = candidate_path.read_bytes()
    if sha256(raw).hexdigest() != _CANDIDATE_SHA or sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA:
        raise ValueError("BSA359_SOURCE_BINDING_MISMATCH_EXACT_SERWAY_AND_V20_REQUIRED")
    package = json.loads(raw)
    activities = package["activities"]
    if len(activities) != 18:
        raise ValueError("BSA359_FROZEN_ELEVENTH_ACTIVITY_REQUIRED")
    activity = activities[_POSITION - 1]
    if (activity["id"], activity["type"], activity.get("interactionMode")) != (_ACTIVITY, "interactive", "matching"):
        raise ValueError("BSA359_FROZEN_ELEVENTH_ACTIVITY_REQUIRED")
    prompt = activity["prompt"]
    meanings = _interpret_prompt(prompt)
    if any(not all(meaning.values()) for meaning in meanings.values()):
        raise ValueError("BSA359_PROMPT_MEANING_DISAGREES_WITH_MATCHING_TASK")

    axioms = _source_axioms(source_pdf, _SOURCE_SHA)
    if any(axioms.get(premise, 0) < 1 for premise in _PREMISES):
        raise ValueError("BSA359_ORIGINAL_DIMENSION_PREMISES_MISSING")
    signatures = _dimension_signatures()
    models = _exact_models(signatures)
    placements = _match_interaction(activity["interaction"], signatures)
    if sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA:
        raise ValueError("BSA359_SOURCE_CHANGED_BEFORE_EXTRACTION")
    pages = extract_pages(source_pdf)
    if sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA:
        raise ValueError("BSA359_SOURCE_CHANGED_DURING_EXTRACTION")
    anchor, = _source_activity_anchors(pages=pages, activities=[activity])
    page, passage_sha = anchor.get("physicalPage"), anchor.get("passageSha256")
    if (anchor.get("activityId") != _ACTIVITY or anchor.get("uniquePagePassageLocated") is not True
            or type(page) is not int or not 1 <= page <= len(pages)
            or not isinstance(passage_sha, str) or not SHA.fullmatch(passage_sha)):
        raise ValueError("BSA359_ORIGINAL_DIMENSION_SOURCE_ANCHOR_MISSING")

    queue = plan_full_semantic_proofs(package=package, source_sha256=_SOURCE_SHA)
    hits = [task for task in queue["tasks"] if task["activityId"] == _ACTIVITY
            and task["kind"] == _KIND and task["surfacePath"] == "prompt"]
    if queue["taskCount"] != 429 or len(hits) != 1 or hits[0]["surfaceSha256"] != _digest(prompt):
        raise ValueError("BSA359_CANONICAL_DIMENSION_PROMPT_TASK_NOT_REDERIVED")
    if (sha256(candidate_path.read_bytes()).hexdigest() != _CANDIDATE_SHA
            or sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA):
        raise ValueError("BSA359_SOURCE_BINDING_MISMATCH_SOURCE_OR_CANDIDATE_CHANGED_DURING_PROOF")
    return {
        **hits[0], "sourceSha256": _SOURCE_SHA, "candidateSha256": _CANDIDATE_SHA,
        "sourcePageIndex": page, "sourcePassageSha256": passage_sha,
        "sourcePhysicsPremisesSha256": _digest({premise: axioms[premise] for premise in _PREMISES}),
        "localeMeanings": meanings, "placementsByLocale": placements,
        "dimensionExponents": {item: data[1] for item, data in signatures.items()}, "exactModels": models,
        "academicTaskAccepted": False, "completeAcademicProofGatesStillOpen": 90,
        "newProviderCalls": 0, "publicationAuthorized": False,
    }
