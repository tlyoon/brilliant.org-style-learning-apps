"""Original Serway proof of the first interactive classification prompt."""
from __future__ import annotations

import json
import re
from fractions import Fraction as F
from hashlib import sha256
from pathlib import Path

from app_generator.runtime.v3_selected_textbook_scientific_provenance import (
    _source_activity_anchors,
)
from app_generator.validation.full_semantic_proof_queue import (
    SHA,
    plan_full_semantic_proofs,
)
from app_generator.validation.section91_formal_physics import (
    _CANDIDATE_SHA,
    _SOURCE_SHA,
    _digest,
    _source_axioms,
)
from app_generator.validation.source_passages import extract_pages

_POSITION = 10
_ACTIVITY = "act-int-01-scalar-vs-vector-class"
_KIND = "TRILINGUAL_MEANING_EQUIVALENCE"
_SURFACE = "prompt"
_GRAMMARS = {
    "en": (
        r"(?:(?P<classify>Classify)|Compare) (?:(?P<each>each)|some) given physical quantity according to whether "
        r"it is a vector quantity \((?:(?P<vector_both>having both magnitude and spatial direction)|having magnitude only)\) "
        r"or a scalar quantity \((?:(?P<scalar_only>having magnitude only)|having both magnitude and spatial direction)\)[.]"
    ),
    "ms": (
        r"(?:(?P<classify>Kelaskan)|Bandingkan) (?:(?P<each>setiap)|beberapa) kuantiti fizik yang diberikan mengikut "
        r"sama ada ia merupakan kuantiti vektor \((?:(?P<vector_both>mempunyai magnitud dan arah ruang)|mempunyai magnitud sahaja)\) "
        r"atau kuantiti skalar \((?:(?P<scalar_only>mempunyai magnitud sahaja)|mempunyai magnitud dan arah ruang)\)[.]"
    ),
    "zh": (
        r"将以下(?:(?P<each>每个)|部分)物理量(?:(?P<classify>分类为)|比较为)"
        r"矢量（(?:(?P<vector_both>同时具有大小和空间方向)|仅具有大小)）"
        r"或标量（(?:(?P<scalar_only>仅具有大小)|同时具有大小和空间方向)）。"
    ),
}


def _parse_meanings(prompt: object) -> dict[str, dict[str, bool]]:
    if not isinstance(prompt, dict) or prompt.keys() != _GRAMMARS.keys():
        raise ValueError("BSA354_COMPLETE_CLASSIFICATION_PROMPT_LOCALES_REQUIRED")
    meanings = {}
    for locale, grammar in _GRAMMARS.items():
        text = prompt[locale]
        match = re.fullmatch(grammar, text) if isinstance(text, str) else None
        if match is None:
            raise ValueError("BSA354_UNSUPPORTED_COMPLETE_CLASSIFICATION_PROMPT")
        meanings[locale] = {clause: value is not None for clause, value in match.groupdict().items()}
    return meanings


def _quarter_turn(vector: tuple[F, F]) -> tuple[F, F]:
    x, y = vector
    return -y, x


def _motion(mass: F, velocity: tuple[F, F]) -> dict:
    speed_squared = sum(component**2 for component in velocity)
    return {
        "item-v": velocity,
        "item-p": tuple(mass * component for component in velocity),
        "item-m": mass,
        "item-ke": mass * speed_squared / 2,
    }


def _classify(mass: F, velocity: tuple[F, F]) -> tuple[dict[str, str], dict]:
    """Check vector covariance and scalar invariance at the same mass and speed."""
    if mass <= 0 or not any(velocity):
        raise ValueError("BSA354_POSITIVE_MASS_AND_NONZERO_MOTION_REQUIRED")
    x, y = velocity
    states = {
        "initial": _motion(mass, velocity),
        "quarterTurn": _motion(mass, (-y, x)),
        "reverse": _motion(mass, (-x, -y)),
        "doubleSpeed": _motion(mass, (2 * x, 2 * y)),
        "rest": _motion(mass, (F(0), F(0))),
    }
    placement = {}
    # R(mv) = m R(v), and (Rv)·(Rv) = v·v for rotations R.
    # In the exact controls, both vectors change direction at the same
    # magnitude. Doubling speed separately changes their magnitude.
    # At rest they are zero vectors, whose direction is undefined.
    for item in ("item-v", "item-p"):
        vector = states["initial"][item]
        if (not any(vector) or states["quarterTurn"][item] != _quarter_turn(vector)
                or states["reverse"][item] != tuple(-component for component in vector)
                or states["doubleSpeed"][item] != tuple(2 * component for component in vector)
                or states["rest"][item] != (0, 0)):
            raise ValueError("BSA354_DIRECTIONAL_CLASSIFICATION_NOT_DERIVED")
        placement[item] = "target-vector"
    for item in ("item-m", "item-ke"):
        initial = states["initial"][item]
        if (not isinstance(initial, F) or initial <= 0
                or any(states[state][item] != initial for state in ("quarterTurn", "reverse"))):
            raise ValueError("BSA354_SCALAR_CLASSIFICATION_NOT_DERIVED")
        placement[item] = "target-scalar"
    initial = states["initial"]
    px, py = initial["item-p"]
    speed_squared = x**2 + y**2
    if (initial["item-v"] != velocity or x * py - y * px != 0
            or x * px + y * py != mass * speed_squared
            or 2 * initial["item-ke"] != mass * speed_squared):
        raise ValueError("BSA354_MOMENTUM_AND_ENERGY_DEFINITIONS_NOT_DERIVED")
    if (states["doubleSpeed"]["item-ke"] != 4 * initial["item-ke"]
            or states["rest"]["item-ke"] != 0
            or any(state["item-m"] != mass for state in states.values())):
        raise ValueError("BSA354_MASS_AND_ENERGY_SPEED_CONTROLS_FAILED")
    return placement, {
        name: {
            item: [str(part) for part in value] if isinstance(value, tuple) else str(value)
            for item, value in state.items()
        }
        for name, state in states.items()
    }


def independently_prove_classification_prompt_meaning(*, source_pdf: Path, candidate_path: Path) -> dict:
    if any(path.is_symlink() or not path.is_file() for path in (source_pdf, candidate_path)):
        raise ValueError("BSA354_SOURCE_BINDING_MISMATCH_EXACT_SERWAY_AND_V20_REQUIRED")
    raw = candidate_path.read_bytes()
    if sha256(raw).hexdigest() != _CANDIDATE_SHA or sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA:
        raise ValueError("BSA354_SOURCE_BINDING_MISMATCH_EXACT_SERWAY_AND_V20_REQUIRED")
    package = json.loads(raw)
    activities = package["activities"]
    if len(activities) != 18:
        raise ValueError("BSA354_FROZEN_FIRST_INTERACTIVE_REQUIRED")
    activity = activities[_POSITION - 1]
    if (activity.get("id") != _ACTIVITY or activity.get("type") != "interactive"
            or activity.get("interactionMode") != "classification"):
        raise ValueError("BSA354_FROZEN_FIRST_INTERACTIVE_REQUIRED")

    prompt = activity[_SURFACE]
    meanings = _parse_meanings(prompt)
    intended = dict.fromkeys(("classify", "each", "vector_both", "scalar_only"), True)
    if any(meaning != intended for meaning in meanings.values()):
        raise ValueError("BSA354_PROMPT_MEANING_DISAGREES_WITH_CLASSIFICATION")
    placements, oblique = _classify(F(3, 2), (F(3), F(4)))
    other_placements, reversed_axis = _classify(F(5, 3), (F(0), F(-7, 2)))
    interaction = activity["interaction"]
    if (other_placements != placements or sorted(row["id"] for row in interaction["items"]) != sorted(placements)
            or sorted(row["id"] for row in interaction["targets"]) != sorted(set(placements.values()))
            or len(interaction["placements"]) != len(placements)
            or {row["itemId"]: row["targetId"] for row in interaction["placements"]} != placements):
        raise ValueError("BSA354_CLASSIFICATION_ROSTER_OR_PLACEMENT_DISAGREES_WITH_PHYSICS")

    axioms = _source_axioms(source_pdf, _SOURCE_SHA)
    premises = (
        "linear momentum is a vector", "defined to be the product of the mass and velocity",
        "kinetic energy can transform",
    )
    if any(axioms.get(premise, 0) < 1 for premise in premises):
        raise ValueError("BSA354_ORIGINAL_CLASSIFICATION_PREMISES_MISSING")
    if sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA:
        raise ValueError("BSA354_SOURCE_CHANGED_BEFORE_EXTRACTION")
    pages = extract_pages(source_pdf)
    if sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA:
        raise ValueError("BSA354_SOURCE_CHANGED_DURING_EXTRACTION")
    anchor, = _source_activity_anchors(pages=pages, activities=[activity])
    page = anchor.get("physicalPage")
    passage_sha = anchor.get("passageSha256")
    if (anchor.get("activityId") != _ACTIVITY or anchor.get("uniquePagePassageLocated") is not True
            or type(page) is not int or not 1 <= page <= len(pages)
            or not isinstance(passage_sha, str) or not SHA.fullmatch(passage_sha)):
        raise ValueError("BSA354_ORIGINAL_CLASSIFICATION_SOURCE_ANCHOR_MISSING")

    queue = plan_full_semantic_proofs(package=package, source_sha256=_SOURCE_SHA)
    hits = [task for task in queue["tasks"] if task["activityId"] == _ACTIVITY
            and task["kind"] == _KIND and task["surfacePath"] == _SURFACE]
    if queue["taskCount"] != 429 or len(hits) != 1 or hits[0]["surfaceSha256"] != _digest(prompt):
        raise ValueError("BSA354_CANONICAL_CLASSIFICATION_PROMPT_MEANING_TASK_NOT_REDERIVED")
    if (sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA
            or sha256(candidate_path.read_bytes()).hexdigest() != _CANDIDATE_SHA):
        raise ValueError("BSA354_SOURCE_BINDING_MISMATCH_SOURCE_OR_CANDIDATE_CHANGED_DURING_PROOF")
    return {
        **hits[0], "sourceSha256": _SOURCE_SHA, "candidateSha256": _CANDIDATE_SHA,
        "sourcePageIndex": page, "sourcePassageSha256": passage_sha,
        "sourcePhysicsPremisesSha256": _digest({premise: axioms[premise] for premise in premises}),
        "localeMeanings": meanings, "derivedMeaning": intended, "derivedPlacements": placements,
        "exactModels": {"oblique": oblique, "axis": reversed_axis},
        "academicTaskAccepted": False, "completeAcademicProofGatesStillOpen": 90,
        "newProviderCalls": 0, "publicationAuthorized": False,
    }
