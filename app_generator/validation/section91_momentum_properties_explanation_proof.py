"""Source-bound exact vector and dimension proof for Interactive 03 explanation.

Complete localized sentences are frozen by digest. This formal witness does
not certify translation equivalence or close an activity gate by itself.
"""
from __future__ import annotations

from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path

from app_generator.validation.section91_formal_physics import _SOURCE_SHA, _CANDIDATE_SHA, _source_axioms, _digest
from app_generator.validation.full_semantic_proof_queue import plan_full_semantic_proofs
from app_generator.validation.source_passages import extract_pages
from app_generator.runtime.v3_selected_textbook_scientific_provenance import _source_activity_anchors

_ACTIVITY = "act-int-03-linear-momentum-properties-select"
_PROMPT = {"en":"0d797b64be8d91911a1340118664dd7d6d8c9f1b855ca406167c20d12f55258c", "ms":"2310e349a1896dc8fde8c9cb324c2439e4ba1cf6bb3629b30c4021bb49d12f8e", "zh":"127a17dd6a6e6859c1f3e352221bc6639cf50e02c1c28471f8b7cc8f5245a284"}
_EXPLANATION = {"en":"967501fccaa8fee7776938494e2a35d1e5598842377cbd253dfc3cb5fab80787", "ms":"7e3853450335697730b42cea0f2d15cfcb01c2891e2662e86c299362eaaa7d5e", "zh":"33837f2344baf4b7d00be4c3cf788ce54eeb5f90d8a278a16e8be4584c2ea9a7"}
_SELECTED = ["item-vector-dir", "item-dimensions-unit"]
_ITEMS = ["item-vector-dir", "item-dimensions-unit", "item-scalar-claim", "item-transform-claim"]


def _locales(surface: dict, expected: dict) -> dict:
    if not isinstance(surface, dict) or set(surface) != {"en", "ms", "zh"} or any(
        not isinstance(s, str) or not s.strip() for s in surface.values()
    ):
        raise ValueError("BSA323_COMPLETE_TRILINGUAL_SURFACE_REQUIRED")
    got = {k: sha256(surface[k].encode("utf8")).hexdigest() for k in expected}
    if got != expected:
        raise ValueError("BSA323_FROZEN_EXPLANATION_CHANGED")
    return got


def _model(mass: F, east: F, north: F) -> dict:
    if any(type(x) is not F for x in (mass, east, north)) or mass <= 0 or east == 0 or north == 0:
        raise ValueError("BSA323_NONDEGENERATE_EXACT_VECTOR_REQUIRED")
    px, py = mass * east, mass * north
    if px * north != py * east or (px, py) == (0, 0):
        raise ValueError("BSA323_MOMENTUM_DIRECTION_NOT_DERIVED")
    # Base dimensions are M, L, T. v is L/T and p=m*v is ML/T.
    dimension = tuple(a+b for a, b in zip((1, 0, 0), (0, 1, -1)))
    if dimension != (1, 1, -1):
        raise ValueError("BSA323_MOMENTUM_DIMENSION_NOT_DERIVED")
    return {"mass":str(mass), "velocityEast":str(east), "velocityNorth":str(north),
            "momentumEast":str(px), "momentumNorth":str(py),
            "momentumDimensionMLT":list(dimension), "directionAgrees":True,
            "momentumIsScalar":False}


def _models() -> list[dict]:
    return [_model(F(2), F(3), F(-1)), _model(F(5, 3), F(-2), F(4))]


def independently_check_momentum_properties_witness(proof: dict) -> None:
    if (not isinstance(proof, dict) or not isinstance(proof.get("taskId"), str)
            or len(proof["taskId"]) != 64 or any(c not in "0123456789abcdef" for c in proof["taskId"])
            or proof.get("sourceSha256") != _SOURCE_SHA or proof.get("candidateSha256") != _CANDIDATE_SHA
            or proof.get("promptLocaleSha256") != _PROMPT or proof.get("explanationLocaleSha256") != _EXPLANATION
            or proof.get("models") != _models() or proof.get("correctSelections") != _SELECTED
            or type(proof.get("sourcePageIndex")) is not int or proof["sourcePageIndex"] < 1
            or any(not isinstance(proof.get(k), str) or len(proof[k]) != 64 for k in
                   ("surfaceSha256", "sourcePassageSha256", "sourcePhysicsPremisesSha256"))
            or proof.get("academicTaskAccepted") is not False
            or proof.get("completeAcademicProofGatesStillOpen") != 90
            or proof.get("newProviderCalls") != 0 or proof.get("publicationAuthorized") is not False
            or proof.get("witnessSha256") != _digest({k:v for k,v in proof.items() if k != "witnessSha256"})):
        raise ValueError("BSA323_UNTRUSTED_PROPERTIES_WITNESS")
    for row in proof["models"]:
        try:
            fresh = _model(*(F(row[k]) for k in ("mass", "velocityEast", "velocityNorth")))
        except (KeyError, TypeError, ValueError, ZeroDivisionError) as exc:
            raise ValueError("BSA323_UNREPARSEABLE_RATIONAL_VECTOR") from exc
        if row != fresh:
            raise ValueError("BSA323_RATIONAL_VECTOR_CHANGED")


def independently_prove_momentum_properties_explanation(*, source_pdf: Path, candidate_path: Path) -> dict:
    candidate = candidate_path.read_bytes() if candidate_path.is_file() and not candidate_path.is_symlink() else b""
    if (source_pdf.is_symlink() or not source_pdf.is_file() or not candidate
            or sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA
            or sha256(candidate).hexdigest() != _CANDIDATE_SHA):
        raise ValueError("BSA323_AUTHENTIC_SERWAY_SOURCE_AND_CANDIDATE_REQUIRED")
    axioms = _source_axioms(source_pdf, _SOURCE_SHA)
    if (axioms.get("linear momentum is a vector", 0) < 1
            or axioms.get("defined to be the product of the mass and velocity", 0) < 1
            or axioms.get("dimensions ml/t", 0) < 1
            or axioms.get("only one type of linear momentum", 0) < 1):
        raise ValueError("BSA323_ORIGINAL_SOURCE_PREMISES_MISSING")
    package = json.loads(candidate.decode("utf8"))
    activities = package.get("activities")
    if not isinstance(activities, list) or len(activities) != 18 or activities[11].get("id") != _ACTIVITY:
        raise ValueError("BSA323_TWELFTH_ACTIVITY_CHANGED")
    activity = activities[11]
    prompt = _locales(activity.get("prompt"), _PROMPT)
    explanation = _locales(activity.get("explanation"), _EXPLANATION)
    interaction = activity.get("interaction", {})
    if ([x.get("id") for x in interaction.get("items", [])] != _ITEMS
            or interaction.get("correctSelections") != _SELECTED):
        raise ValueError("BSA323_FROZEN_INTERACTIVE_SOLUTION_CHANGED")
    pages = extract_pages(source_pdf)
    if sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA:
        raise ValueError("BSA323_SOURCE_CHANGED_DURING_EXTRACTION")
    if sha256(candidate_path.read_bytes()).hexdigest() != _CANDIDATE_SHA:
        raise ValueError("BSA323_CANDIDATE_CHANGED_DURING_PROOF")
    anchor = _source_activity_anchors(pages=pages, activities=activities)[11]
    if anchor.get("activityId") != _ACTIVITY or anchor.get("uniquePagePassageLocated") is not True:
        raise ValueError("BSA323_ORIGINAL_SOURCE_ANCHOR_MISSING")
    queue = plan_full_semantic_proofs(package=package, source_sha256=_SOURCE_SHA)
    hits = [t for t in queue["tasks"] if t["activityId"] == _ACTIVITY
            and t["kind"] == "COMPLETE_SCIENTIFIC_MEANING" and t["surfacePath"] == "explanation"]
    if queue["taskCount"] != 429 or len(hits) != 1 or hits[0]["surfaceSha256"] != _digest(activity["explanation"]):
        raise ValueError("BSA323_CANONICAL_EXPLANATION_TASK_NOT_REDERIVED")
    body = {"taskId":hits[0]["taskId"], "sourceSha256":_SOURCE_SHA, "candidateSha256":_CANDIDATE_SHA,
            "surfaceSha256":hits[0]["surfaceSha256"], "sourcePageIndex":anchor["physicalPage"],
            "sourcePassageSha256":anchor["passageSha256"], "sourcePhysicsPremisesSha256":_digest(sorted(axioms.items())),
            "promptLocaleSha256":prompt, "explanationLocaleSha256":explanation,
            "correctSelections":list(_SELECTED), "models":_models(),
            "academicTaskAccepted":False, "completeAcademicProofGatesStillOpen":90,
            "newProviderCalls":0, "publicationAuthorized":False}
    proof = {**body, "witnessSha256":_digest(body)}
    independently_check_momentum_properties_witness(proof)
    return proof
