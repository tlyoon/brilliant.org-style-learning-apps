"""Exact-source trilingual meaning proof for the full MCQ02 explanation."""
from __future__ import annotations

from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import re

from app_generator.runtime.v3_selected_textbook_scientific_provenance import _source_activity_anchors
from app_generator.validation.full_semantic_proof_queue import LANGS, SHA, plan_full_semantic_proofs
from app_generator.validation.section91_formal_physics import _CANDIDATE_SHA, _SOURCE_SHA, _digest, _source_axioms
from app_generator.validation.section91_si_explanation_proof import _ACTIVITY
from app_generator.validation.source_passages import extract_pages

_POSITION = 2
_KIND = "TRILINGUAL_MEANING_EQUIVALENCE"
_SURFACE = "explanation"
_MCQ01_EXPLANATION_ISOLATION = "MALAY_SIMILAR_OBJECTS_DO_NOT_ESTABLISH_EQUAL_MASS_FOR_CANCELLATION"
_PREMISES = ("defined to be the product of the mass and velocity", "dimensions ml/t", "linear momentum is a vector")

# Parse the full statements, retaining the association of each symbol, unit,
# dimension and vector claim with its referent in that locale.
_EQUATION = r"(?P<equation>[A-Za-z] = [A-Za-z] [A-Za-z])"
_MASS_DIM = r"(?P<mass_dimension>[MLT]+(?:/[MLT]+)?)"
_VELOCITY_DIM = r"(?P<velocity_dimension>[MLT]+(?:/[MLT]+)?)"
_MOMENTUM_DIM = r"(?P<momentum_dimension>[MLT]+(?:/[MLT]+)?)"
_MASS_UNIT = r"(?P<mass_unit>kg|m|s)"
_VELOCITY_UNIT = r"(?P<velocity_unit>[ms]/[ms])"
_MOMENTUM_UNIT = r"(?P<momentum_unit>kg · [ms]/[ms])"
_GRAMMARS = {
    "en": (
        rf"By definition, {_EQUATION}\. The mass m has dimension {_MASS_DIM} and SI unit {_MASS_UNIT}, "
        rf"while velocity v has dimension {_VELOCITY_DIM} and SI unit {_VELOCITY_UNIT}\. Consequently, "
        rf"linear momentum has dimensions {_MOMENTUM_DIM} and SI unit {_MOMENTUM_UNIT}\. Furthermore, "
        r"multiplying a vector by a scalar produces a (?P<result_type>vector|scalar), so linear momentum "
        r"possesses (?:(?P<magnitude_and_direction>both magnitude and direction)|magnitude alone|direction alone)\."
    ),
    "ms": (
        rf"Mengikut definisi, {_EQUATION}\. Jisim m mempunyai dimensi {_MASS_DIM} dan unit SI {_MASS_UNIT}, "
        rf"manakala halaju v mempunyai dimensi {_VELOCITY_DIM} dan unit SI {_VELOCITY_UNIT}\. Akibatnya, "
        rf"momentum linear mempunyai dimensi {_MOMENTUM_DIM} dan unit SI {_MOMENTUM_UNIT}\. Tambahan pula, "
        r"pendaraban vektor dengan skalar menghasilkan (?P<result_type>vektor|skalar), jadi momentum linear "
        r"memiliki (?:(?P<magnitude_and_direction>kedua-dua magnitud dan arah)|magnitud sahaja|arah sahaja)\."
    ),
    "zh": (
        rf"根据定义，{_EQUATION}。质量 m 的量纲为 {_MASS_DIM}，SI 单位为 {_MASS_UNIT}；"
        rf"速度 v 的量纲为 {_VELOCITY_DIM}，SI 单位为 {_VELOCITY_UNIT}。因此，"
        rf"线动量的量纲为 {_MOMENTUM_DIM}，SI 单位为 {_MOMENTUM_UNIT}。此外，"
        r"矢量乘以标量仍为(?P<result_type>矢量|标量)，因此线动量(?:(?P<magnitude_and_direction>同时具有大小和方向)|只有大小|只有方向)。"
    ),
}
_VECTOR_WORDS = {"vector", "vektor", "矢量"}


def _exponents(expression: str, basis: tuple[str, ...], *, unit: bool = False) -> list[int]:
    numerator, _, denominator = expression.partition("/")
    top = numerator.split(" · ") if unit else numerator
    bottom = denominator.split(" · ") if unit else denominator
    return [top.count(symbol) - bottom.count(symbol) for symbol in basis]


def _parse_meanings(explanation: object) -> dict:
    if not isinstance(explanation, dict) or set(explanation) != set(LANGS):
        raise ValueError("BSA332_COMPLETE_EXPLANATION_LOCALES_REQUIRED")
    meanings = {}
    for locale, grammar in _GRAMMARS.items():
        sentence = explanation[locale]
        match = re.fullmatch(grammar, sentence) if isinstance(sentence, str) else None
        if match is None:
            raise ValueError("BSA332_UNSUPPORTED_COMPLETE_SI_EXPLANATION_MEANING")
        clauses = match.groupdict()
        meanings[locale] = {
            "definition": clauses["equation"].split(),
            "dimensions": {role: _exponents(clauses[f"{role}_dimension"], ("M", "L", "T"))
                           for role in ("mass", "velocity", "momentum")},
            "siUnits": {role: _exponents(clauses[f"{role}_unit"], ("kg", "m", "s"), unit=True)
                        for role in ("mass", "velocity", "momentum")},
            "scalarTimesVectorIsVector": clauses["result_type"] in _VECTOR_WORDS,
            "hasMagnitudeAndDirection": clauses["magnitude_and_direction"] is not None,
        }
    return meanings


def _derive_meaning() -> tuple[dict, list[dict]]:
    # SI base units kg, m and s correspond to mass, length and time. In the
    # source law p = mv, multiplication adds mass and velocity exponents.
    mass = [1, 0, 0]
    velocity = [0, 1, -1]
    momentum = [a + b for a, b in zip(mass, velocity)]
    dimensions = {"mass": mass, "velocity": velocity, "momentum": momentum}

    # Scaling a velocity vector by positive mass scales its length and
    # preserves its heading. Reversing velocity leaves squared length fixed
    # and changes the vector. Changing mass at fixed velocity changes length.
    models = []
    for m, v in ((Fraction(2), (Fraction(3, 5), Fraction(4, 5))),
                 (Fraction(7, 3), (Fraction(-5, 7), Fraction(12, 7)))):
        p = tuple(m * component for component in v)
        reversed_p = tuple(m * -component for component in v)
        heavier_p = tuple((m + 1) * component for component in v)
        norm_sq = sum(component ** 2 for component in p)
        same_direction = p[0] * v[1] == p[1] * v[0] and sum(a * b for a, b in zip(p, v)) > 0
        if (not same_direction or norm_sq != m ** 2 * sum(component ** 2 for component in v)
                or p == reversed_p or norm_sq != sum(component ** 2 for component in reversed_p)
                or norm_sq >= sum(component ** 2 for component in heavier_p)):
            raise ValueError("BSA332_EXACT_SI_MEANING_NOT_DERIVED")
        models.append({"massKg": str(m), "velocity": list(map(str, v)), "momentum": list(map(str, p)),
                       "reversedMomentum": list(map(str, reversed_p)), "heavierMomentum": list(map(str, heavier_p)),
                       "momentumMagnitudeSquared": str(norm_sq)})
    return {"definition": ["p", "=", "m", "v"], "dimensions": dimensions, "siUnits": dimensions,
            "scalarTimesVectorIsVector": True, "hasMagnitudeAndDirection": True}, models


def independently_prove_si_explanation_meaning(*, source_pdf: Path, candidate_path: Path) -> dict:
    if any(path.is_symlink() or not path.is_file() for path in (source_pdf, candidate_path)):
        raise ValueError("BSA332_EXACT_SERWAY_AND_V20_REQUIRED")
    raw = candidate_path.read_bytes()
    if sha256(raw).hexdigest() != _CANDIDATE_SHA or sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA:
        raise ValueError("BSA332_EXACT_SERWAY_AND_V20_REQUIRED")
    package = json.loads(raw)
    activities = package["activities"]
    if len(activities) != 18:
        raise ValueError("BSA332_FROZEN_SECOND_ACTIVITY_REQUIRED")
    activity = activities[_POSITION - 1]
    if activity["id"] != _ACTIVITY or activity["type"] != "mcq":
        raise ValueError("BSA332_FROZEN_SECOND_ACTIVITY_REQUIRED")
    explanation = activity["explanation"]
    meanings = _parse_meanings(explanation)

    axioms = _source_axioms(source_pdf, _SOURCE_SHA)
    if any(axioms.get(premise, 0) < 1 for premise in _PREMISES):
        raise ValueError("BSA332_ORIGINAL_SI_PREMISES_REQUIRED")
    expected, models = _derive_meaning()
    if any(meaning != expected for meaning in meanings.values()):
        raise ValueError("BSA332_EXPLANATION_MEANING_DISAGREES_WITH_SOURCE_SI_LAW")
    anchor, = _source_activity_anchors(pages=extract_pages(source_pdf), activities=[activity])
    if (anchor.get("activityId") != _ACTIVITY or anchor.get("uniquePagePassageLocated") is not True
            or type(anchor.get("physicalPage")) is not int or not 1 <= anchor["physicalPage"] <= 3
            or not SHA.fullmatch(str(anchor.get("passageSha256")))):
        raise ValueError("BSA332_ORIGINAL_SI_SOURCE_ANCHOR_REQUIRED")
    if (sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA
            or sha256(candidate_path.read_bytes()).hexdigest() != _CANDIDATE_SHA):
        raise ValueError("BSA332_SOURCE_OR_CANDIDATE_CHANGED_DURING_PROOF")

    queue = plan_full_semantic_proofs(package=package, source_sha256=_SOURCE_SHA)
    hits = [task for task in queue["tasks"] if task["activityId"] == _ACTIVITY
            and task["kind"] == _KIND and task["surfacePath"] == _SURFACE]
    if queue["taskCount"] != 429 or len(hits) != 1 or hits[0]["surfaceSha256"] != _digest(explanation):
        raise ValueError("BSA332_CANONICAL_SI_EXPLANATION_MEANING_TASK_NOT_REDERIVED")
    return {
        **hits[0], "sourceSha256": _SOURCE_SHA, "candidateSha256": _CANDIDATE_SHA,
        "sourcePageIndex": anchor["physicalPage"], "sourcePassageSha256": anchor["passageSha256"],
        "sourcePhysicsPremisesSha256": _digest({premise: axioms[premise] for premise in _PREMISES}),
        "localeMeanings": meanings, "exactVectorModels": models, "academicTaskAccepted": False,
        "completeAcademicProofGatesStillOpen": 90, "newProviderCalls": 0, "publicationAuthorized": False,
    }
