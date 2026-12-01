"""Source-bound proof of the complete Interactive 03 answer logic in EN/MS/ZH."""
from __future__ import annotations

from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import re

from app_generator.validation.full_semantic_proof_queue import plan_full_semantic_proofs
from app_generator.validation.section91_formal_physics import _CANDIDATE_SHA, _SOURCE_SHA, _digest
from app_generator.validation.section91_mechanics_models_explanation_proof import _physics as _conversion_physics
from app_generator.validation.section91_momentum_properties_prompt_meaning_proof import (
    _ACTIVITY,
    _KIND,
    _POSITION,
    independently_prove_momentum_properties_prompt_meaning,
)

_SURFACE = "answerLogic"
_LAW = r"p = m(?P<operator>\*|\+)v"
_DIMENSION = r"(?P<dimension>M?L/T²?)"
_UNIT = r"(?P<unit>(?:kg·)?m/s²?|N)"
_GRAMMARS = {
    "en": (
        rf"Linear momentum {_LAW} is fundamentally a (?P<kind>vector|scalar) pointing "
        rf"(?P<direction>in|opposite to) the direction of v, having dimensions {_DIMENSION} "
        rf"and unit {_UNIT}[.] Unlike kinetic energy, which (?P<conversion>converts|never converts) to "
        r"potential (?P<alternatives>or|and) internal energy, there "
        r"(?P<other_types>are no|are) alternative types of linear momentum[.]"
    ),
    "ms": (
        rf"Momentum linear {_LAW} secara asasnya ialah (?P<kind>vektor|skalar) yang menunjuk "
        rf"(?P<direction>ke arah|bertentangan dengan) v, mempunyai dimensi {_DIMENSION} "
        rf"dan unit {_UNIT}[.] Tidak seperti tenaga kinetik yang (?P<conversion>boleh|tidak boleh) bertukar "
        r"menjadi tenaga keupayaan (?P<alternatives>atau|dan) dalaman, "
        r"(?P<other_types>tiada|ada) jenis alternatif bagi momentum linear[.]"
    ),
    "zh": (
        rf"线动量 {_LAW} 在本质上是(?P<direction>指向|反向于) v 方向的(?P<kind>矢量|标量)，"
        rf"量纲为 {_DIMENSION}，单位为 {_UNIT}。与动能(?P<conversion>可|不可)转化为势能"
        r"(?P<alternatives>或|和)内能不同，线动量(?P<other_types>不存在|存在)其他替代的类型。"
    ),
}


def _interpret(surface: object) -> dict:
    if not isinstance(surface, dict) or surface.keys() != _GRAMMARS.keys():
        raise ValueError("BSA363_COMPLETE_MOMENTUM_PROPERTIES_ANSWER_LOGIC_LOCALES_REQUIRED")
    meanings = {}
    for locale, grammar in _GRAMMARS.items():
        sentence = surface[locale]
        match = re.fullmatch(grammar, sentence) if isinstance(sentence, str) else None
        if match is None:
            raise ValueError("BSA363_UNSUPPORTED_COMPLETE_MOMENTUM_PROPERTIES_ANSWER_LOGIC")
        meanings[locale] = {
            "operation": "product" if match["operator"] == "*" else "sum",
            "quantityKind": "vector" if match["kind"] in {"vector", "vektor", "矢量"} else "scalar",
            "alignedWithVelocity": match["direction"] in {"in", "ke arah", "指向"},
            "dimension": match["dimension"],
            "siUnit": match["unit"],
            "kineticEnergyCanConvert": match["conversion"] in {"converts", "boleh", "可"},
            "alternativeEnergyDestinations": match["alternatives"] in {"or", "atau", "或"},
            "otherTypesOfLinearMomentum": match["other_types"] in {"are", "ada", "存在"},
        }
    return meanings


def _derive_meaning(prompt_proof: dict, pairs: list[dict]) -> dict:
    vector = prompt_proof["exactModels"]
    m = Fraction(vector["mass"])
    vx, vy = map(Fraction, vector["velocity"])
    px, py = map(Fraction, vector["momentum"])
    if (m <= 0 or (px, py) != (m * vx, m * vy) or vx * px + vy * py <= 0
            or vector["reversedMomentum"] != [str(-px), str(-py)]
            or vector["dimensionExponentsMLT"] != [1, 1, -1]):
        raise ValueError("BSA363_MOMENTUM_PRODUCT_DIRECTION_AND_DIMENSIONS_NOT_DERIVED")

    # Follow the same incoming pair in two distinct interactions. At maximum
    # spring compression or after sticking, the bulk kinetic loss enters
    # spring potential energy or internal energy, respectively.
    if len(pairs) != 2 or {pair["totalMomentumBefore"] == ["0", "0"] for pair in pairs} != {False, True}:
        raise ValueError("BSA363_DISTINCT_REST_AND_DRIFT_CONTROLS_REQUIRED")
    for pair in pairs:
        before = pair["totalMomentumBefore"]
        kinetic_loss = Fraction(pair["kineticEnergyBefore"]) - Fraction(pair["kineticEnergyAtCommonVelocity"])
        if (before != pair["totalMomentumAtMaximumCompression"] or before != pair["totalMomentumAfterSticking"]
                or pair["particleMomentumAtZeroSpringForce"] == pair["particleMomentumAtMaximumCompression"]
                or kinetic_loss <= 0 or kinetic_loss != Fraction(pair["springPotentialEnergyGain"])
                or kinetic_loss != Fraction(pair["inelasticInternalEnergyGain"])):
            raise ValueError("BSA363_ENERGY_CONVERSION_AND_MOMENTUM_TRANSFER_NOT_DERIVED")
    # The one-kind and energy-conversion premises were checked against the
    # original PDF by the prompt producer. The models test their application.
    return {
        "operation": "product", "quantityKind": "vector", "alignedWithVelocity": True,
        "dimension": "ML/T", "siUnit": "kg·m/s", "kineticEnergyCanConvert": True,
        "alternativeEnergyDestinations": True,
        "otherTypesOfLinearMomentum": prompt_proof["statementTruth"]["alternativeMomentumForms"],
    }


def independently_prove_momentum_properties_answer_logic_meaning(*, source_pdf: Path, candidate_path: Path) -> dict:
    if candidate_path.is_symlink() or not candidate_path.is_file():
        raise ValueError("BSA363_SOURCE_BINDING_MISMATCH_EXACT_V20_REQUIRED")
    raw = candidate_path.read_bytes()
    if sha256(raw).hexdigest() != _CANDIDATE_SHA:
        raise ValueError("BSA363_SOURCE_BINDING_MISMATCH_EXACT_V20_REQUIRED")
    package = json.loads(raw)
    activity = package["activities"][_POSITION - 1]
    if activity["id"] != _ACTIVITY:
        raise ValueError("BSA363_FROZEN_TWELFTH_ACTIVITY_REQUIRED")
    surface = activity[_SURFACE]
    meanings = _interpret(surface)
    prompt_proof = independently_prove_momentum_properties_prompt_meaning(
        source_pdf=source_pdf, candidate_path=candidate_path,
    )
    pairs = _conversion_physics()["exactPairModels"]
    derived = _derive_meaning(prompt_proof, pairs)
    if any(meaning != derived for meaning in meanings.values()):
        raise ValueError("BSA363_ANSWER_LOGIC_MEANING_DISAGREES_WITH_SERWAY_PHYSICS")
    queue = plan_full_semantic_proofs(package=package, source_sha256=_SOURCE_SHA)
    hits = [task for task in queue["tasks"] if task["activityId"] == _ACTIVITY
            and task["kind"] == _KIND and task["surfacePath"] == _SURFACE]
    if (queue["taskCount"] != 429 or len(hits) != 1 or hits[0]["surfaceSha256"] != _digest(surface)
            or hits[0]["activitySha256"] != prompt_proof["activitySha256"]):
        raise ValueError("BSA363_CANONICAL_MOMENTUM_PROPERTIES_ANSWER_LOGIC_TASK_NOT_REDERIVED")
    if (sha256(candidate_path.read_bytes()).hexdigest() != _CANDIDATE_SHA
            or sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA):
        raise ValueError("BSA363_SOURCE_BINDING_MISMATCH_SOURCE_OR_CANDIDATE_CHANGED_DURING_PROOF")
    return {
        **hits[0], "sourceSha256": _SOURCE_SHA, "candidateSha256": _CANDIDATE_SHA,
        "sourcePageIndex": prompt_proof["sourcePageIndex"], "sourcePassageSha256": prompt_proof["sourcePassageSha256"],
        "sourcePhysicsPremisesSha256": prompt_proof["sourcePhysicsPremisesSha256"],
        "localeMeanings": meanings, "derivedMeaning": derived,
        "exactModels": {"momentum": prompt_proof["exactModels"], "conversion": pairs},
        "academicTaskAccepted": False, "completeAcademicProofGatesStillOpen": 90,
        "newProviderCalls": 0, "publicationAuthorized": False,
    }
