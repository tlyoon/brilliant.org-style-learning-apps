"""BSA447: read-only original-Serway source proof for unsigned A107 prompt.

The scientific evidence is rederived from an authentic PDF and frozen trilingual
candidate, using exact rational countermodels. The independently reviewed
HMAC academic admission is deliberately a *separate* operation. This module
does not read model-generated code, touch credentials, or write a receipt.
"""
from __future__ import annotations

from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path
import unicodedata

from app_generator.validation.full_semantic_proof_queue import (
    _digest, plan_full_semantic_proofs,
)
from app_generator.validation.section91_formal_physics import (
    _SOURCE_SHA, _CANDIDATE_SHA,
)
from app_generator.validation.section91_classification_prompt_meaning_proof import (
    _parse_meanings,
    independently_prove_classification_prompt_meaning,
)
from app_generator.validation.section91_classification_hint0_complete_science_proof import (
    original_serway_page212_premise,
)

TASK_ID = "66847a8e6236deb38f974aa73bef327868559e39affa63daac770053478de881"
ACTIVITY = "act-int-01-scalar-vs-vector-class"
SURFACE = "prompt"
KIND = "COMPLETE_SCIENTIFIC_MEANING"
SURFACE_SHA = "5d598b6ec7804b1d653f936298aa4c126af123ed4c834719e533314ed668c517"
REQUIRED_ROSTER = {
    "item-p": "target-vector",
    "item-v": "target-vector",
    "item-m": "target-scalar",
    "item-ke": "target-scalar",
}

# Check actual semantic phrases in each language, not just their presence.
# Original source supplies vector/scalar physics; multilingual content comes
# from the immutable instructor-candidate revision.
CLAUSES = {
    "en": (
        "Classify each given physical quantity",
        "vector quantity (having both magnitude and spatial direction)",
        "scalar quantity (having magnitude only)",
    ),
    "ms": (
        "Kelaskan setiap kuantiti fizik yang diberikan",
        "kuantiti vektor (mempunyai magnitud dan arah ruang)",
        "kuantiti skalar (mempunyai magnitud sahaja)",
    ),
    "zh": (
        "将以下每个物理量分类为矢量",
        "矢量（同时具有大小和空间方向）",
        "标量（仅具有大小）",
    ),
}


def prove_trilingual_prompt(prompt: object) -> dict:
    """Prove EXACT classification instruction roles, reject swapped meanings."""
    if not isinstance(prompt, dict) or set(prompt) != set(CLAUSES):
        raise ValueError("BSA447_THREE_FROZEN_LOCALES_REQUIRED")
    for locale, phrases in CLAUSES.items():
        text = prompt[locale]
        if not isinstance(text, str) or len(text) > 1200:
            raise ValueError("BSA447_INVALID_OR_OVERSIZED_LOCALE")
        normalized = unicodedata.normalize("NFC", text)
        if any(phrase not in normalized for phrase in phrases):
            raise ValueError("BSA447_EXACT_LOCALE_CLAUSE_MISMATCH_" + locale.upper())
    meanings = _parse_meanings(prompt)
    expected = {"classify": True, "each": True,
                "vector_both": True, "scalar_only": True}
    if set(meanings) != set(CLAUSES) or any(
            meaning != expected for meaning in meanings.values()):
        raise ValueError("BSA447_TRILINGUAL_SEMANTICS_NOT_EQUIVALENT")
    return {"localeMeanings": meanings, "semanticClauses": expected}


def prove_scalar_vector_physics(
        mass: F = F(3, 2),
        velocity: tuple[F, F] = (F(3), F(4))) -> dict:
    """Independent rational rotation/reversal/scaling countermodels.

    A zero velocity is a zero *vector*, not a scalar; momentum equals zero
    vector for positive mass. Equal and opposite velocities cancel total
    momentum ONLY for equal mass, as Serway 9.1 expressly specifies.
    """
    if (not isinstance(mass, F) or mass <= 0 or len(velocity) != 2
            or any(not isinstance(v, F) for v in velocity)
            or not any(velocity)):
        raise ValueError("BSA447_POSITIVE_MASS_NONZERO_VECTOR_REQUIRED")
    vx, vy = velocity
    rot = (-vy, vx)
    neg = (-vx, -vy)
    momentum = (mass * vx, mass * vy)
    rotated_momentum = tuple(mass * v for v in rot)
    reversed_momentum = tuple(mass * v for v in neg)
    energy = mass * (vx * vx + vy * vy) / 2
    rotated_energy = mass * (rot[0] ** 2 + rot[1] ** 2) / 2
    reversed_energy = mass * (neg[0] ** 2 + neg[1] ** 2) / 2
    if (momentum == (F(0), F(0))
            or rotated_momentum != (-momentum[1], momentum[0])
            or reversed_momentum != (-momentum[0], -momentum[1])
            or not energy > 0 or energy != rotated_energy
            or energy != reversed_energy):
        raise ValueError("BSA447_ROTATION_OR_SCALAR_INVARIANCE_FAILURE")
    other_mass = 2 * mass
    unequal_opposing_momentum = (
        momentum[0] + other_mass * neg[0],
        momentum[1] + other_mass * neg[1],
    )
    equal_opposing_momentum = (
        momentum[0] + reversed_momentum[0],
        momentum[1] + reversed_momentum[1],
    )
    if (equal_opposing_momentum != (F(0), F(0))
            or unequal_opposing_momentum == (F(0), F(0))):
        raise ValueError("BSA447_EQUAL_MASS_QUALIFIER_NOT_PROVED")
    return {
        "momentumType": "vector",
        "velocityType": "vector",
        "kineticEnergyType": "scalar",
        "massType": "scalar",
        "vectorRotationCovariance": True,
        "scalarRotationInvariance": True,
        "scalarReversalInvariance": True,
        "equalMassCancellation": True,
        "unequalMassCounterexample": True,
        "zeroVelocity": "zero_vector_not_scalar",
        "kineticEnergyExact": str(energy),
        "unequalMassTotalMomentum": [str(v) for v in unequal_opposing_momentum],
    }


def independently_prove_a107_prompt(
        *, source_pdf: Path, candidate_path: Path) -> dict:
    """Derive unadmitted A107 evidence; no private-signing or generation."""
    if any(path.is_symlink() or not path.is_file()
           for path in (source_pdf, candidate_path)):
        raise ValueError("BSA447_UNVERIFIED_ORIGINAL_SOURCE_PATH")
    source_bytes = source_pdf.read_bytes()
    candidate_bytes = candidate_path.read_bytes()
    if (sha256(source_bytes).hexdigest() != _SOURCE_SHA
            or sha256(candidate_bytes).hexdigest() != _CANDIDATE_SHA):
        raise ValueError("BSA447_ORIGINAL_INSTRUCTOR_OR_CANDIDATE_CHANGED")
    package = json.loads(candidate_bytes)
    activities = package.get("activities")
    if not isinstance(activities, list) or len(activities) != 18:
        raise ValueError("BSA447_FROZEN_ACTIVITY_ROSTER_CHANGED")
    matches = [a for a in activities
               if isinstance(a, dict) and a.get("id") == ACTIVITY]
    if len(matches) != 1 or matches[0].get("interactionMode") != "classification":
        raise ValueError("BSA447_EXACT_INTERACTIVE_ACTIVITY_MISSING")
    activity = matches[0]
    prompt = activity.get(SURFACE)
    if _digest(prompt) != SURFACE_SHA:
        raise ValueError("BSA447_ORIGINAL_PROMPT_SURFACE_CHANGED")
    semantics = prove_trilingual_prompt(prompt)
    queue = plan_full_semantic_proofs(
        package=package, source_sha256=_SOURCE_SHA)
    hits = [task for task in queue.get("tasks", []) if task.get("taskId") == TASK_ID]
    if (queue.get("taskCount") != 429 or len(hits) != 1
            or hits[0].get("activityId") != ACTIVITY
            or hits[0].get("kind") != KIND
            or hits[0].get("surfacePath") != SURFACE
            or hits[0].get("surfaceSha256") != SURFACE_SHA
            or hits[0].get("status") != "REVIEW_REQUIRED"):
        raise ValueError("BSA447_A107_CANONICAL_SOURCE_TASK_CHANGED")
    passage = original_serway_page212_premise(source_pdf)
    predecessor = independently_prove_classification_prompt_meaning(
        source_pdf=source_pdf, candidate_path=candidate_path)
    # Reuse only the source/physics premises of the older, different academic
    # task. Its own task ID must not be relabeled as the new A107 task.
    if (predecessor.get("taskId") == TASK_ID
            or predecessor.get("surfaceSha256") != SURFACE_SHA
            or predecessor.get("surfacePath") != SURFACE
            or predecessor.get("activityId") != ACTIVITY
            or predecessor.get("status") != "REVIEW_REQUIRED"
            or predecessor.get("academicTaskAccepted") is not False
            or predecessor.get("derivedPlacements") != REQUIRED_ROSTER
            or predecessor.get("derivedMeaning") != semantics["semanticClauses"]
            or passage.get("sourcePageIndex") != 1):
        raise ValueError("BSA447_INDEPENDENT_PDF_AND_PHYSICS_PROOF_MISMATCH")
    rational = prove_scalar_vector_physics()
    interaction = activity.get("interaction")
    if not isinstance(interaction, dict):
        raise ValueError("BSA447_CLASSIFICATION_INTERACTION_MISSING")
    placements = interaction.get("placements")
    if (not isinstance(placements, list)
            or len(placements) != len(REQUIRED_ROSTER)
            or {p.get("itemId"): p.get("targetId") for p in placements
                if isinstance(p, dict)} != REQUIRED_ROSTER):
        raise ValueError("BSA447_FROZEN_CLASSIFICATION_PLACEMENT_FALSE")
    if (sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA
            or sha256(candidate_path.read_bytes()).hexdigest() != _CANDIDATE_SHA):
        raise ValueError("BSA447_SOURCE_MUTATED_DURING_PROOF")
    evidence = {
        "taskId": TASK_ID,
        "activityId": ACTIVITY,
        "kind": KIND,
        "surfacePath": SURFACE,
        "surfaceSha256": SURFACE_SHA,
        "sourceSha256": _SOURCE_SHA,
        "candidateSha256": _CANDIDATE_SHA,
        "originalPage": passage["printedPage"],
        "originalPassageSha256": passage["passageSha256"],
        "independentClassificationSourcePassageSha256":
            predecessor["sourcePassageSha256"],
        "trilingual": semantics,
        "placements": REQUIRED_ROSTER,
        "exactPhysicalCountermodels": rational,
    }
    return {
        "status": "BSA447_A107_SOURCE_SEMANTICS_PROVED_UNADMITTED",
        **evidence,
        "sourceEvidenceSha256": _digest(evidence),
        "academicTaskAccepted": False,
        "newAcademicAdmissions": 0,
        "independentTechnicalAndScientificReviewRequired": True,
        "academicHmacReceiptPresent": False,
        "publicationAuthorized": False,
    }

# A second COMPLETE_SCIENTIFIC_MEANING surface for the same independently
# verified classification family. It has its own canonical academic task.
FEEDBACK_TASK_ID = "943ab7694666feba881980a9565d4bb09f46a89eab9f7747f9122db6748f9675"
FEEDBACK_SURFACE_SHA = "49bdb3cdc94b0a7a2043d03775c8d45061b3d9259fb531be025289005585a453"
FEEDBACK_SURFACE = "feedback"
FEEDBACK_CLAUSES = {
    "en": (
        "Linear momentum and velocity are vectors possessing both magnitude and spatial direction",
        "Mass and kinetic energy are scalars that possess only magnitude",
    ),
    "ms": (
        "Momentum linear dan halaju ialah vektor yang mempunyai kedua-dua magnitud dan arah ruang",
        "Jisim dan tenaga kinetik ialah skalar yang hanya mempunyai magnitud",
    ),
    "zh": (
        "线动量和速度是同时具有大小和空间方向的矢量",
        "质量和动能则是仅具有大小的标量",
    ),
}


def prove_classification_feedback_locales(feedback: object) -> dict:
    """Complete positive role assertions for three locales, not keyword count."""
    if not isinstance(feedback, dict) or set(feedback) != set(FEEDBACK_CLAUSES):
        raise ValueError("BSA447_FEEDBACK_TRILINGUAL_ROSTER_INVALID")
    roles = {}
    for lang, phrases in FEEDBACK_CLAUSES.items():
        text = feedback[lang]
        if not isinstance(text, str) or len(text) > 1200:
            raise ValueError("BSA447_FEEDBACK_LOCALE_MISSING_OR_LONG")
        normalized = unicodedata.normalize("NFC", text)
        if (any(phrase not in normalized for phrase in phrases)
                or normalized.count(".") != (2 if lang != "zh" else 0)
                or (lang == "zh" and normalized.count("。") != 2)):
            raise ValueError("BSA447_FEEDBACK_FALSE_VECTOR_SCALAR_ROLE_" + lang.upper())
        roles[lang] = {
            "momentum": "vector", "velocity": "vector",
            "mass": "scalar", "kineticEnergy": "scalar",
        }
    if len({tuple(sorted(x.items())) for x in roles.values()}) != 1:
        raise ValueError("BSA447_FEEDBACK_TRILINGUAL_ROLE_DRIFT")
    return roles


def independently_prove_classification_feedback(
        *, source_pdf: Path, candidate_path: Path) -> dict:
    """Distinct source-bound feedback task; never relabel A107 prompt proof."""
    first = independently_prove_a107_prompt(
        source_pdf=source_pdf, candidate_path=candidate_path)
    package = json.loads(candidate_path.read_bytes())
    activity = next(a for a in package["activities"] if a["id"] == ACTIVITY)
    feedback = activity.get(FEEDBACK_SURFACE)
    if _digest(feedback) != FEEDBACK_SURFACE_SHA:
        raise ValueError("BSA447_FROZEN_FEEDBACK_CHANGED")
    roles = prove_classification_feedback_locales(feedback)
    queue = plan_full_semantic_proofs(
        package=package, source_sha256=_SOURCE_SHA)
    hits = [t for t in queue["tasks"] if t["taskId"] == FEEDBACK_TASK_ID]
    if (len(hits) != 1
            or hits[0]["activityId"] != ACTIVITY
            or hits[0]["kind"] != KIND
            or hits[0]["surfacePath"] != FEEDBACK_SURFACE
            or hits[0]["surfaceSha256"] != FEEDBACK_SURFACE_SHA
            or hits[0]["status"] != "REVIEW_REQUIRED"):
        raise ValueError("BSA447_CANONICAL_FEEDBACK_TASK_CHANGED")
    if (first["newAcademicAdmissions"] != 0
            or first["academicTaskAccepted"] is not False
            or sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA
            or sha256(candidate_path.read_bytes()).hexdigest() != _CANDIDATE_SHA):
        raise ValueError("BSA447_FEEDBACK_SOURCE_OR_PREDECESSOR_UNVERIFIED")
    evidence = {
        "taskId": FEEDBACK_TASK_ID,
        "activityId": ACTIVITY,
        "kind": KIND,
        "surfacePath": FEEDBACK_SURFACE,
        "surfaceSha256": FEEDBACK_SURFACE_SHA,
        "sourceSha256": _SOURCE_SHA,
        "candidateSha256": _CANDIDATE_SHA,
        "sourcePassageSha256": first["originalPassageSha256"],
        "trilingualRoles": roles,
        "exactPhysics": first["exactPhysicalCountermodels"],
        "sourceGroundedRelatedPromptTaskId": TASK_ID,
        "sourceGroundedRelatedPromptProofSha256": first["sourceEvidenceSha256"],
    }
    return {
        "status": "BSA447_CLASSIFICATION_FEEDBACK_SOURCE_PROVED_UNADMITTED",
        **evidence,
        "sourceEvidenceSha256": _digest(evidence),
        "academicTaskAccepted": False,
        "newAcademicAdmissions": 0,
        "independentTechnicalAndScientificReviewRequired": True,
        "academicHmacReceiptPresent": False,
        "publicationAuthorized": False,
    }
