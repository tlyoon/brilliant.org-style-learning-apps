"""Original-source proof for the complete Interactive 04 explanation.

The identical-mass condition is essential: equal opposite speeds alone do not
cancel momentum. This witness is never an academic admission by itself.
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

_ACTIVITY = "act-int-04-energy-momentum-contrast-class"
_PROMPT = {"en":"796ea4312530c464866c14bef92595b8fd587731ac1a819fb8918e9c623efe3d", "ms":"93867a88a4de47e63aabf444f16d7d6faa6a8888ff563ba55c0e7b43f3db5dac", "zh":"73ab1ced6f3850dad84b8bd5bf1b138ef5d578485cf3c12027a1aec9906c6180"}
_EXPLANATION = {"en":"422fe5a7aa256e092443dc604944618fbcdbd289f4951a7f2fcedc59768eaa3b", "ms":"76b60d814282011513456aeac22428f180e74696ba85bf0cc0055bc752a8ef53", "zh":"9d0e8837d66945c8bea73dfea052f2f51bd751e319390d91ded3ee0dbd0d06bb"}
_PLACEMENTS = {"item-vector-direction":"target-momentum", "item-transforms":"target-energy", "item-cancels-opposite":"target-momentum", "item-scalar-nonnegative":"target-energy"}


def _locales(surface: dict, expected: dict) -> dict:
    if not isinstance(surface, dict) or set(surface) != {"en", "ms", "zh"} or any(
        not isinstance(v, str) or not v.strip() for v in surface.values()
    ):
        raise ValueError("BSA322_COMPLETE_TRILINGUAL_CONTRAST_REQUIRED")
    got = {lang: sha256(surface[lang].encode("utf8")).hexdigest() for lang in expected}
    if got != expected:
        raise ValueError("BSA322_FROZEN_CONTRAST_EXPLANATION_CHANGED")
    return got


def _model(mass1: F, mass2: F, speed: F) -> dict:
    if any(type(x) is not F for x in (mass1, mass2, speed)) or min(mass1, mass2, speed) <= 0:
        raise ValueError("BSA322_POSITIVE_EXACT_MASSES_AND_SPEED_REQUIRED")
    p1, p2 = mass1 * speed, -mass2 * speed
    k1, k2 = mass1 * speed**2 / 2, mass2 * speed**2 / 2
    net, energy = p1 + p2, k1 + k2
    if not (p1 > 0 > p2 and k1 > 0 and k2 > 0 and energy > 0
            and (net == 0) == (mass1 == mass2)):
        raise ValueError("BSA322_VECTOR_SCALAR_CONTRAST_NOT_DERIVED")
    return {"mass1": str(mass1), "mass2": str(mass2), "speed": str(speed),
            "momentum1": str(p1), "momentum2": str(p2), "netMomentum": str(net),
            "kineticEnergy1": str(k1), "kineticEnergy2": str(k2),
            "totalKineticEnergy": str(energy), "momentumCancels": net == 0}


def _models() -> list[dict]:
    return [_model(F(3, 2), F(3, 2), F(7, 3)),
            _model(F(5, 2), F(5, 2), F(4, 3)),
            _model(F(3, 2), F(5, 2), F(7, 3))]


def independently_check_contrast_explanation_witness(proof: dict) -> None:
    if (not isinstance(proof, dict) or not isinstance(proof.get("taskId"), str)
            or len(proof["taskId"]) != 64 or any(c not in "0123456789abcdef" for c in proof["taskId"])
            or proof.get("sourceSha256") != _SOURCE_SHA or proof.get("candidateSha256") != _CANDIDATE_SHA
            or proof.get("promptLocaleSha256") != _PROMPT or proof.get("explanationLocaleSha256") != _EXPLANATION
            or proof.get("models") != _models() or proof.get("placements") != _PLACEMENTS
            or type(proof.get("sourcePageIndex")) is not int or proof["sourcePageIndex"] < 1
            or any(not isinstance(proof.get(k), str) or len(proof[k]) != 64 for k in
                   ("surfaceSha256", "sourcePassageSha256", "sourcePhysicsPremisesSha256"))
            or proof.get("academicTaskAccepted") is not False
            or proof.get("completeAcademicProofGatesStillOpen") != 90
            or proof.get("newProviderCalls") != 0 or proof.get("publicationAuthorized") is not False
            or proof.get("witnessSha256") != _digest({k:v for k,v in proof.items() if k != "witnessSha256"})):
        raise ValueError("BSA322_UNTRUSTED_CONTRAST_EXPLANATION_WITNESS")
    for row in proof["models"]:
        try:
            fresh = _model(*(F(row[k]) for k in ("mass1", "mass2", "speed")))
        except (KeyError, ValueError, TypeError, ZeroDivisionError) as exc:
            raise ValueError("BSA322_INVALID_EXACT_MODEL") from exc
        if row != fresh:
            raise ValueError("BSA322_MODEL_TAMPERED")


def independently_prove_contrast_explanation(*, source_pdf: Path, candidate_path: Path) -> dict:
    candidate = candidate_path.read_bytes() if candidate_path.is_file() and not candidate_path.is_symlink() else b""
    if (source_pdf.is_symlink() or not source_pdf.is_file() or not candidate
            or sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA
            or sha256(candidate).hexdigest() != _CANDIDATE_SHA):
        raise ValueError("BSA322_AUTHENTIC_ONE_SERWAY_SOURCE_AND_CANDIDATE_REQUIRED")
    axioms = _source_axioms(source_pdf, _SOURCE_SHA)
    if (axioms.get("defined to be the product of the mass and velocity", 0) < 1
            or axioms.get("kinetic energy can transform", 0) < 1
            or axioms.get("only one type of linear momentum", 0) < 1):
        raise ValueError("BSA322_ORIGINAL_CONTRAST_PREMISES_MISSING")
    package = json.loads(candidate.decode("utf8"))
    activities = package.get("activities")
    if not isinstance(activities, list) or len(activities) != 18 or activities[12].get("id") != _ACTIVITY:
        raise ValueError("BSA322_FROZEN_THIRTEENTH_ACTIVITY_CHANGED")
    activity = activities[12]
    prompt = _locales(activity.get("prompt"), _PROMPT)
    explanation = _locales(activity.get("explanation"), _EXPLANATION)
    interaction = activity.get("interaction", {})
    if ({p.get("itemId"):p.get("targetId") for p in interaction.get("placements", [])} != _PLACEMENTS
            or len(interaction.get("placements", [])) != 4):
        raise ValueError("BSA322_FROZEN_CONTRAST_PLACEMENTS_CHANGED")
    pages = extract_pages(source_pdf)
    if sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA:
        raise ValueError("BSA322_SOURCE_CHANGED_DURING_EXTRACTION")
    if sha256(candidate_path.read_bytes()).hexdigest() != _CANDIDATE_SHA:
        raise ValueError("BSA322_CANDIDATE_CHANGED_DURING_PROOF")
    anchor = _source_activity_anchors(pages=pages, activities=activities)[12]
    if anchor.get("activityId") != _ACTIVITY or anchor.get("uniquePagePassageLocated") is not True:
        raise ValueError("BSA322_ORIGINAL_SOURCE_ANCHOR_MISSING")
    queue = plan_full_semantic_proofs(package=package, source_sha256=_SOURCE_SHA)
    hits = [t for t in queue["tasks"] if t["activityId"] == _ACTIVITY
            and t["kind"] == "COMPLETE_SCIENTIFIC_MEANING" and t["surfacePath"] == "explanation"]
    if queue["taskCount"] != 429 or len(hits) != 1 or hits[0]["surfaceSha256"] != _digest(activity["explanation"]):
        raise ValueError("BSA322_CANONICAL_EXPLANATION_TASK_NOT_REDERIVED")
    body = {"taskId":hits[0]["taskId"], "sourceSha256":_SOURCE_SHA, "candidateSha256":_CANDIDATE_SHA,
            "surfaceSha256":hits[0]["surfaceSha256"], "sourcePageIndex":anchor["physicalPage"],
            "sourcePassageSha256":anchor["passageSha256"], "sourcePhysicsPremisesSha256":_digest(sorted(axioms.items())),
            "promptLocaleSha256":prompt, "explanationLocaleSha256":explanation, "placements":dict(_PLACEMENTS),
            "models":_models(), "academicTaskAccepted":False, "completeAcademicProofGatesStillOpen":90,
            "newProviderCalls":0, "publicationAuthorized":False}
    proof = {**body, "witnessSha256":_digest(body)}
    independently_check_contrast_explanation_witness(proof)
    return proof
