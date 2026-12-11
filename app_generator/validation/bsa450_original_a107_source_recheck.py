"""BSA450: separately implemented source recheck for A107 review packet.

This module independently reopens the original instructor PDF and immutable
three-language candidate. It produces observations only. A distinct *actual*
reviewer must still authenticate and approve them via the BSA450 detached
authority verifier; code running twice is not a different reviewer.
"""
from __future__ import annotations

from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import unicodedata

SOURCE_SHA = "cdbea066436ace273b94aedc2eb1b22f94d0fd5b0b3f810d6bfc27469a5e7b50"
CANDIDATE_SHA = "454715ec1a3e23ce19099d4f1ed56babb1de3c8561473b9072c6e01ffbae9c38"
TASK_ID = "66847a8e6236deb38f974aa73bef327868559e39affa63daac770053478de881"
ACTIVITY_ID = "act-int-01-scalar-vs-vector-class"
PROMPT_SHA = "5d598b6ec7804b1d653f936298aa4c126af123ed4c834719e533314ed668c517"
EXACT_PROMPT = {
    "en": "Classify each given physical quantity according to whether it is a vector quantity (having both magnitude and spatial direction) or a scalar quantity (having magnitude only).",
    "ms": "Kelaskan setiap kuantiti fizik yang diberikan mengikut sama ada ia merupakan kuantiti vektor (mempunyai magnitud dan arah ruang) atau kuantiti skalar (mempunyai magnitud sahaja).",
    "zh": "将以下每个物理量分类为矢量（同时具有大小和空间方向）或标量（仅具有大小）。",
}
PLACEMENTS = {
    "item-p": "target-vector", "item-v": "target-vector",
    "item-m": "target-scalar", "item-ke": "target-scalar",
}


class SourceRecheckHold(ValueError):
    pass


def independent_vector_countermodel() -> dict:
    """A different exact rational witness than the BSA447 author rule."""
    mass = Fraction(2, 3)
    v = (Fraction(7), Fraction(-5))
    p = tuple(mass * x for x in v)
    kinetic = mass * sum(x*x for x in v) / 2
    rotated = (-v[1], v[0])
    rotated_p = tuple(mass * x for x in rotated)
    other_mass = Fraction(5, 3)
    unequal_opposite = tuple(p[i] - other_mass * v[i] for i in range(2))
    if (p != (Fraction(14, 3), Fraction(-10, 3))
            or rotated_p != (-p[1], p[0])
            or mass * sum(x*x for x in rotated) / 2 != kinetic
            or kinetic != Fraction(74, 3)
            or tuple(p[i] - mass * v[i] for i in range(2)) != (0, 0)
            or unequal_opposite == (0, 0)):
        raise SourceRecheckHold("BSA450_INDEPENDENT_RATIONAL_COUNTERMODEL_FAILED")
    return {
        "massIsPositiveScalar": True,
        "velocityIsVector": True,
        "momentumIsParallelVector": True,
        "kineticEnergyIsScalar": True,
        "rotationChangesVectorComponents": True,
        "rotationPreservesKineticEnergy": True,
        "equalMassOpposingMomentumCancels": True,
        "unequalMassOpposingMomentumDoesNotCancel": True,
        "kineticEnergy": str(kinetic),
        "unequalMassOpposingMomentum": [str(x) for x in unequal_opposite],
    }


def recheck_original_a107(*, source_pdf: Path, frozen_candidate: Path) -> dict:
    """Read source bytes, actual PDF page and actual frozen JSON; no signer."""
    for path, expected in ((source_pdf, SOURCE_SHA),
                           (frozen_candidate, CANDIDATE_SHA)):
        if (path.is_symlink() or not path.is_file()
                or sha256(path.read_bytes()).hexdigest() != expected):
            raise SourceRecheckHold("BSA450_ORIGINAL_PDF_OR_CANDIDATE_NOT_AUTHENTIC")
    try:
        import fitz
    except ImportError as exc:
        raise SourceRecheckHold("BSA450_PDF_REVIEW_LIBRARY_MISSING") from exc
    with fitz.open(source_pdf) as pdf:
        if len(pdf) != 3:
            raise SourceRecheckHold("BSA450_ORIGINAL_PDF_PAGE_COUNT_CHANGED")
        page = " ".join(pdf[1].get_text().split())
    markers = (
        "212", "Linear momentum is a vector quantity",
        "product of a scalar", "vector quantity",
        "Its direction is along", "kinetic energy is a scalar",
    )
    if not all(m in page for m in markers):
        raise SourceRecheckHold("BSA450_ORIGINAL_SOURCE_PHYSICS_NOT_FOUND")
    try:
        passage = page[page.index("Linear momentum is a vector quantity"):
                       page.index("If a particle is moving")]
    except ValueError as exc:
        raise SourceRecheckHold("BSA450_PDF_PASSAGE_BOUNDARY_CHANGED") from exc
    if not 85 < len(passage) < 560:
        raise SourceRecheckHold("BSA450_PDF_PASSAGE_INVALID_LENGTH")
    try:
        package = json.loads(frozen_candidate.read_bytes())
    except (ValueError, UnicodeError) as exc:
        raise SourceRecheckHold("BSA450_INVALID_FROZEN_CANDIDATE") from exc
    activities = package.get("activities") if isinstance(package, dict) else None
    if not isinstance(activities, list) or len(activities) != 18:
        raise SourceRecheckHold("BSA450_FROZEN_ACTIVITY_ROSTER_CHANGED")
    matches = [a for a in activities if isinstance(a, dict)
               and a.get("id") == ACTIVITY_ID]
    if len(matches) != 1 or matches[0].get("interactionMode") != "classification":
        raise SourceRecheckHold("BSA450_CANONICAL_ACTIVITY_CHANGED")
    activity = matches[0]
    prompt = activity.get("prompt")
    if (not isinstance(prompt, dict)
            or {k: unicodedata.normalize("NFC", v) if isinstance(v, str) else v
                for k, v in prompt.items()} != EXACT_PROMPT):
        raise SourceRecheckHold("BSA450_FROZEN_EN_MS_ZH_PROMPT_NOT_EXACT")
    from app_generator.validation.full_semantic_proof_queue import (
        _digest, plan_full_semantic_proofs,
    )
    if _digest(prompt) != PROMPT_SHA:
        raise SourceRecheckHold("BSA450_FROZEN_PROMPT_DIGEST_CHANGED")
    placements = activity.get("interaction", {}).get("placements")
    if (not isinstance(placements, list) or len(placements) != 4
            or any(not isinstance(x, dict) for x in placements)
            or {x.get("itemId"): x.get("targetId") for x in placements}
                != PLACEMENTS):
        raise SourceRecheckHold("BSA450_SCALAR_VECTOR_PLACEMENT_CHANGED")
    queue = plan_full_semantic_proofs(package=package, source_sha256=SOURCE_SHA)
    rows = [r for r in queue.get("tasks", []) if r.get("taskId") == TASK_ID]
    if (queue.get("taskCount") != 429 or len(rows) != 1
            or rows[0].get("activityId") != ACTIVITY_ID
            or rows[0].get("surfacePath") != "prompt"
            or rows[0].get("surfaceSha256") != PROMPT_SHA
            or rows[0].get("kind") != "COMPLETE_SCIENTIFIC_MEANING"):
        raise SourceRecheckHold("BSA450_CANONICAL_ACADEMIC_TASK_CHANGED")
    if (sha256(source_pdf.read_bytes()).hexdigest() != SOURCE_SHA
            or sha256(frozen_candidate.read_bytes()).hexdigest() != CANDIDATE_SHA):
        raise SourceRecheckHold("BSA450_SOURCE_CHANGED_WHILE_RECHECKING")
    return {
        "status": "BSA450_SECOND_SOURCE_PATH_RECHECKED_UNADMITTED",
        "canonicalTaskId": TASK_ID,
        "sourceSha256": SOURCE_SHA,
        "candidateSha256": CANDIDATE_SHA,
        "originalPdfPrintedPage": 212,
        "originalPdfPassageSha256": sha256(passage.encode("utf8")).hexdigest(),
        "promptSha256": PROMPT_SHA,
        "languagesExactlyMatched": ["en", "ms", "zh"],
        "placementProof": PLACEMENTS,
        "rationalPhysics": independent_vector_countermodel(),
        "authoritativeIndependentReviewerAttestationPresent": False,
        "academicTaskAccepted": False,
        "newAcademicAdmissions": 0,
        "publicationAuthorized": False,
    }
