"""Source-bound meaning proof for the complete MCQ01 correct-answer label."""
from __future__ import annotations

from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path
import re

from app_generator.runtime.v3_selected_textbook_scientific_provenance import _source_activity_anchors
from app_generator.validation.full_semantic_proof_queue import LANGS, SHA, plan_full_semantic_proofs
from app_generator.validation.section91_formal_physics import _CANDIDATE_SHA, _SOURCE_SHA, _digest, _source_axioms
from app_generator.validation.source_passages import extract_pages

_ACTIVITY = "act-mcq-01-vector-nature"
_KIND = "TRILINGUAL_MEANING_EQUIVALENCE"
_SURFACE = "answerKey/options/0/label"
_PROMPT_ISOLATION = "MALAY_SIMILARITY_DOES_NOT_ESTABLISH_EQUAL_DRONE_MASS"
_PREMISES = ("linear momentum is a vector", "defined to be the product of the mass and velocity")

# Each grammar consumes the whole sentence. The subject is both drones and
# the velocity referent in the causal clause is each drone's own velocity.
# Alternatives distinguish changed propositions from unsupported wording.
_GRAMMARS = {
    "en": (
        r"They have (?:(?P<equal_magnitude>equal)|different) momentum magnitudes but "
        r"(?:(?P<opposite_direction>opposite)|the same) directions, "
        r"(?:(?P<causal>because)|although) linear momentum is a (?:(?P<vector>vector)|scalar) "
        r"that points (?:(?P<along_velocity>in the direction of)|opposite to|perpendicular to) velocity\."
    ),
    "ms": (
        r"Kedua-duanya mempunyai magnitud momentum yang (?:(?P<equal_magnitude>sama)|berbeza) tetapi "
        r"arah yang (?:(?P<opposite_direction>bertentangan)|sama), "
        r"(?:(?P<causal>kerana)|walaupun) momentum linear ialah kuantiti (?:(?P<vector>vektor)|skalar) "
        r"yang menghala (?:(?P<along_velocity>mengikut)|bertentangan dengan|berserenjang dengan) arah halaju\."
    ),
    "zh": (
        r"它们的动量大小(?:(?P<equal_magnitude>相等)|不等)但方向(?:(?P<opposite_direction>相反)|相同)，"
        r"(?:(?P<causal>因为)|虽然)线动量是(?:(?P<vector>矢量)|标量)，"
        r"其方向与速度方向(?:(?P<along_velocity>一致)|相反|垂直)。"
    ),
}


def _parse_meanings(labels: object) -> dict:
    if not isinstance(labels, dict) or set(labels) != set(LANGS):
        raise ValueError("BSA331_COMPLETE_OPTION_LOCALES_REQUIRED")
    meanings = {}
    for lang in LANGS:
        label = labels[lang]
        match = re.fullmatch(_GRAMMARS[lang], label) if isinstance(label, str) else None
        if match is None:
            raise ValueError("BSA331_UNSUPPORTED_COMPLETE_OPTION_MEANING")
        meanings[lang] = {clause: value is not None for clause, value in match.groupdict().items()}
    return meanings


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1]


def _cross(a, b):
    return a[0] * b[1] - a[1] * b[0]


def _model(masses, velocities) -> dict:
    # In the source law p = mv, positive scalar m preserves direction and
    # scales length by m. Compare squared lengths and test directions in 2D
    # so equality of length cannot stand in for equality of a vector.
    a, b = tuple(tuple(m * v for v in velocity) for m, velocity in zip(masses, velocities))
    return {
        "momentumVectors": [list(map(str, a)), list(map(str, b))],
        "equal_magnitude": _dot(a, a) == _dot(b, b),
        "opposite_direction": _cross(a, b) == 0 and _dot(a, b) < 0,
        "along_velocity": all(_cross(p, v) == 0 and _dot(p, v) > 0 for p, v in zip((a, b), velocities)),
    }


def _derive_meaning() -> tuple[dict, dict]:
    first = (F(3, 5), F(4, 5))
    second = (F(-5, 7), F(12, 7))
    reversal = tuple(-v for v in first)
    equal = _model((F(2), F(2)), (first, reversal))
    other_axis = _model((F(7, 3), F(7, 3)), (second, tuple(-v for v in second)))
    unequal_mass = _model((F(2), F(3)), (first, reversal))
    same_direction = _model((F(2), F(2)), (first, first))
    models = {"opposed": equal, "obliqueOpposed": other_axis, "unequalMass": unequal_mass, "sameDirection": same_direction}
    if ([(row["equal_magnitude"], row["opposite_direction"]) for row in models.values()]
            != [(True, True), (True, True), (False, True), (True, False)]
            or not all(row["along_velocity"] for row in models.values())):
        raise ValueError("BSA331_SOURCE_VECTOR_MEANING_NOT_DERIVED")
    meaning = {clause: equal[clause] for clause in ("equal_magnitude", "opposite_direction", "along_velocity")}
    meaning["vector"] = equal["momentumVectors"] != same_direction["momentumVectors"]
    # Holding the speeds fixed while changing mass or heading removes just
    # the corresponding conclusion. The vector law explains both in context.
    meaning["causal"] = meaning["vector"] and not (unequal_mass["equal_magnitude"] or same_direction["opposite_direction"])
    return meaning, models


def independently_prove_vector_option_meaning(*, source_pdf: Path, candidate_path: Path) -> dict:
    if any(path.is_symlink() or not path.is_file() for path in (source_pdf, candidate_path)):
        raise ValueError("BSA331_EXACT_SERWAY_AND_V20_REQUIRED")
    raw = candidate_path.read_bytes()
    if sha256(raw).hexdigest() != _CANDIDATE_SHA or sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA:
        raise ValueError("BSA331_EXACT_SERWAY_AND_V20_REQUIRED")
    package = json.loads(raw)
    activities = package["activities"]
    activity = activities[0]
    key = activity["answerKey"]
    option = key["options"][0]
    if (len(activities) != 18 or activity["id"] != _ACTIVITY or activity["type"] != "mcq"
            or key["correct"] != "opt-a" or option["id"] != "opt-a"):
        raise ValueError("BSA331_FROZEN_CORRECT_OPTION_REQUIRED")
    labels = option["label"]
    meanings = _parse_meanings(labels)
    expected, models = _derive_meaning()
    if any(meaning != expected for meaning in meanings.values()):
        raise ValueError("BSA331_OPTION_MEANING_DISAGREES_WITH_SOURCE_VECTOR_LAW")

    axioms = _source_axioms(source_pdf, _SOURCE_SHA)
    if any(axioms.get(premise, 0) < 1 for premise in _PREMISES):
        raise ValueError("BSA331_ORIGINAL_VECTOR_PREMISES_REQUIRED")
    anchor, = _source_activity_anchors(pages=extract_pages(source_pdf), activities=[activity])
    if (anchor.get("activityId") != _ACTIVITY or anchor.get("uniquePagePassageLocated") is not True
            or type(anchor.get("physicalPage")) is not int or not 1 <= anchor["physicalPage"] <= 3
            or not SHA.fullmatch(str(anchor.get("passageSha256")))):
        raise ValueError("BSA331_ORIGINAL_OPTION_SOURCE_ANCHOR_REQUIRED")
    if (sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA
            or sha256(candidate_path.read_bytes()).hexdigest() != _CANDIDATE_SHA):
        raise ValueError("BSA331_SOURCE_OR_CANDIDATE_CHANGED_DURING_PROOF")

    queue = plan_full_semantic_proofs(package=package, source_sha256=_SOURCE_SHA)
    hits = [task for task in queue["tasks"] if task["activityId"] == _ACTIVITY
            and task["kind"] == _KIND and task["surfacePath"] == _SURFACE]
    if queue["taskCount"] != 429 or len(hits) != 1 or hits[0]["surfaceSha256"] != _digest(labels):
        raise ValueError("BSA331_CANONICAL_OPTION_MEANING_TASK_NOT_REDERIVED")
    return {
        **hits[0], "sourceSha256": _SOURCE_SHA, "candidateSha256": _CANDIDATE_SHA,
        "sourcePageIndex": anchor["physicalPage"], "sourcePassageSha256": anchor["passageSha256"],
        "sourcePhysicsPremisesSha256": _digest({premise: axioms[premise] for premise in _PREMISES}),
        "localeMeanings": meanings, "exactVectorModels": models, "academicTaskAccepted": False,
        "completeAcademicProofGatesStillOpen": 90, "newProviderCalls": 0, "publicationAuthorized": False,
    }
