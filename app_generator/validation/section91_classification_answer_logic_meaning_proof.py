"""Independent interpretation of the complete Interactive 01 answer logic."""
from __future__ import annotations

from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import re

from app_generator.validation.full_semantic_proof_queue import plan_full_semantic_proofs
from app_generator.validation.section91_classification_prompt_meaning_proof import (
    _ACTIVITY,
    _KIND,
    _POSITION,
    independently_prove_classification_prompt_meaning,
)
from app_generator.validation.section91_formal_physics import _CANDIDATE_SHA, _SOURCE_SHA, _digest

_SURFACE = "answerLogic"
_GRAMMARS = {
    "en": (
        r"Linear momentum is defined as the (?P<operation>product|sum) of mass \((?P<mass>a scalar|a vector)\) "
        r"and velocity \((?P<velocity>a vector|a scalar)\), giving a (?P<momentum>vector|scalar) quantity "
        r"(?P<direction>aligned with|opposite to) velocity[.] Velocity is also a (?P<velocity_kind>vector|scalar)[.] "
        r"Mass and kinetic energy are purely (?P<scalar_pair>scalar|vector) quantities[.]"
    ),
    "ms": (
        r"Momentum linear ditakrifkan sebagai (?P<operation>hasil darab|hasil tambah) jisim "
        r"\((?P<mass>skalar|vektor)\) dan halaju \((?P<velocity>vektor|skalar)\), menghasilkan kuantiti "
        r"(?P<momentum>vektor|skalar) yang (?P<direction>searah dengan|bertentangan dengan) halaju[.] "
        r"Halaju juga merupakan (?P<velocity_kind>vektor|skalar)[.] "
        r"Jisim dan tenaga kinetik adalah kuantiti (?P<scalar_pair>skalar|vektor) semata-mata[.]"
    ),
    "zh": (
        r"线动量定义为质量（(?P<mass>标量|矢量)）与速度（(?P<velocity>矢量|标量)）的"
        r"(?P<operation>乘积|和)，产生与速度方向(?P<direction>相同|相反)的(?P<momentum>矢量|标量)。"
        r"速度也是(?P<velocity_kind>矢量|标量)。质量和动能则是纯(?P<scalar_pair>标量|矢量)。"
    ),
}
_TERMS = {
    "product": "product", "hasil darab": "product", "乘积": "product",
    "sum": "sum", "hasil tambah": "sum", "和": "sum",
    "scalar": "scalar", "a scalar": "scalar", "skalar": "scalar", "标量": "scalar",
    "vector": "vector", "a vector": "vector", "vektor": "vector", "矢量": "vector",
    "aligned with": "aligned", "searah dengan": "aligned", "相同": "aligned",
    "opposite to": "opposite", "bertentangan dengan": "opposite", "相反": "opposite",
}


def _interpret(surface: object) -> dict[str, dict[str, str]]:
    if not isinstance(surface, dict) or surface.keys() != _GRAMMARS.keys():
        raise ValueError("BSA356_COMPLETE_CLASSIFICATION_ANSWER_LOGIC_LOCALES_REQUIRED")
    meanings = {}
    for lang, grammar in _GRAMMARS.items():
        match = re.fullmatch(grammar, surface[lang]) if isinstance(surface[lang], str) else None
        if match is None:
            raise ValueError("BSA356_UNSUPPORTED_COMPLETE_CLASSIFICATION_ANSWER_LOGIC")
        meanings[lang] = {key: _TERMS[value] for key, value in match.groupdict().items()}
    return meanings


def _direction_witness(models: dict) -> dict:
    """Positive mass gives positive alignment for nonzero velocity in each frame."""
    witness = {}
    for model, states in models.items():
        dots = {}
        for name in ("initial", "quarterTurn", "reverse", "doubleSpeed", "rest"):
            state = states[name]
            mass = Fraction(state["item-m"])
            vx, vy = map(Fraction, state["item-v"])
            px, py = map(Fraction, state["item-p"])
            dot = vx * px + vy * py
            if (mass <= 0 or (px, py) != (mass * vx, mass * vy)
                    or vx * py - vy * px != 0
                    or (dot > 0) != (name != "rest")
                    or (name == "rest" and (vx, vy, px, py) != (0, 0, 0, 0))):
                raise ValueError("BSA356_CLASSIFICATION_MOMENTUM_ALIGNMENT_NOT_DERIVED")
            dots[name] = str(dot)
        witness[model] = dots
    return witness


def independently_prove_classification_answer_logic_meaning(*, source_pdf: Path, candidate_path: Path) -> dict:
    if candidate_path.is_symlink() or not candidate_path.is_file():
        raise ValueError("BSA356_SOURCE_BINDING_MISMATCH_EXACT_V20_REQUIRED")
    raw = candidate_path.read_bytes()
    if sha256(raw).hexdigest() != _CANDIDATE_SHA:
        raise ValueError("BSA356_SOURCE_BINDING_MISMATCH_EXACT_V20_REQUIRED")
    package = json.loads(raw)
    activity = package["activities"][_POSITION - 1]
    if activity.get("id") != _ACTIVITY:
        raise ValueError("BSA356_FROZEN_FIRST_INTERACTIVE_REQUIRED")

    surface = activity[_SURFACE]
    meanings = _interpret(surface)
    # The A68 model reopens the original source and derives the four placements
    # by exact rotation, reversal, speed scaling and rest.
    classification = independently_prove_classification_prompt_meaning(
        source_pdf=source_pdf, candidate_path=candidate_path)
    models = classification["exactModels"]
    alignment = _direction_witness(models)
    kinds = classification["derivedPlacements"]
    mass = kinds["item-m"].removeprefix("target-")
    energy = kinds["item-ke"].removeprefix("target-")
    velocity = kinds["item-v"].removeprefix("target-")
    momentum = kinds["item-p"].removeprefix("target-")
    derived = {
        "operation": "product", "mass": mass, "velocity": velocity, "momentum": momentum,
        "direction": "aligned", "velocity_kind": velocity, "scalar_pair": energy,
    }
    if mass != energy or any(meaning != derived for meaning in meanings.values()):
        raise ValueError("BSA356_ANSWER_LOGIC_MEANING_DISAGREES_WITH_CLASSIFICATION")

    queue = plan_full_semantic_proofs(package=package, source_sha256=_SOURCE_SHA)
    hits = [task for task in queue["tasks"] if task["activityId"] == _ACTIVITY
            and task["kind"] == _KIND and task["surfacePath"] == _SURFACE]
    if (queue["taskCount"] != 429 or len(hits) != 1 or hits[0]["surfaceSha256"] != _digest(surface)
            or hits[0]["activitySha256"] != classification["activitySha256"]):
        raise ValueError("BSA356_CANONICAL_CLASSIFICATION_ANSWER_LOGIC_TASK_NOT_REDERIVED")
    if (sha256(candidate_path.read_bytes()).hexdigest() != _CANDIDATE_SHA
            or sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA):
        raise ValueError("BSA356_SOURCE_BINDING_MISMATCH_SOURCE_OR_CANDIDATE_CHANGED_DURING_PROOF")
    return {
        **classification, **hits[0], "localeMeanings": meanings, "derivedMeaning": derived,
        "exactModels": {"classification": models, "alignmentDotProducts": alignment},
    }
