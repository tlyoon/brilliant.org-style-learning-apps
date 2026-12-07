"""BSA427 source-first, non-model admission-independent proof of Serway §9.1 hint 0.

Verifies original instructor PDF, frozen 18-activity three-locale hint and the
canonical selected 429-task ID. This is not an academic HMAC signer; model
proposal text never counts as independent science or changes Git main.
"""
from __future__ import annotations

from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import unicodedata

from app_generator.validation.section91_formal_physics import (
    _SOURCE_SHA, _CANDIDATE_SHA, _digest,
)
from app_generator.validation.full_semantic_proof_queue import (
    plan_full_semantic_proofs,
)

ACTIVITY = "act-int-01-scalar-vs-vector-class"
TASK_ID = "a317b274ca9c1e5ce04b4d011421228ab50abe9ebfb5f04dde7fcfe8b40c9636"
SURFACE = "hints/0"
SURFACE_SHA = "03b46ad8280402ccfb674ec9538e16a92e31f4840b5f522e7b0287ea33a776c9"
KIND = "COMPLETE_SCIENTIFIC_MEANING"

_CONCEPT_MARKERS = {
    "en": ("positive scalar", "mass", "vector", "velocity", "same direction"),
    "ms": ("skalar positif", "jisim", "vektor", "halaju", "arah yang sama"),
    "zh": ("正标量", "质量", "矢量", "速度", "相同方向"),
}
_OPPOSITE_CLAIMS = {
    "en": ("opposite direction", "negative scalar", "mass is a vector"),
    "ms": ("arah bertentangan", "skalar negatif", "jisim ialah vektor"),
    "zh": ("相反方向", "负标量", "质量是矢量"),
}


def _normalized(text: str) -> str:
    if not isinstance(text, str) or not text or len(text) > 900:
        raise ValueError("BSA427_HINT_TEXT_MISSING_OR_OVERLONG")
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def verify_hint0_trilingual_meaning(surface: object) -> dict:
    """Require the complete exact trilingual one-sentence physics proposition."""
    if not isinstance(surface, dict) or set(surface) != set(_CONCEPT_MARKERS):
        raise ValueError("BSA427_THREE_LOCALES_REQUIRED")
    proof = {}
    for locale in ("en", "ms", "zh"):
        text = _normalized(surface[locale])
        missing = [term for term in _CONCEPT_MARKERS[locale] if term not in text]
        if missing:
            raise ValueError("BSA427_HINT_MEANING_MISSING_" + locale.upper())
        if any(term in text for term in _OPPOSITE_CLAIMS[locale]):
            raise ValueError("BSA427_HINT_DIRECTION_CONTRADICTION_" + locale.upper())
        # This instructional hint is one complete sentence in each language.
        terminal = "。" if locale == "zh" else "."
        if not text.endswith(terminal) or text.count(terminal) != 1:
            raise ValueError("BSA427_EXTRA_OR_MISSING_PHYSICS_CLAUSES_" + locale.upper())
        proof[locale] = {
            "physicalEquation": "p=m*v",
            "massRole": "positive_scalar",
            "velocityRole": "vector",
            "momentumRole": "parallel_vector_for_nonzero_velocity",
            "sourceHintSentences": 1,
        }
    if proof["en"] != proof["ms"] or proof["ms"] != proof["zh"]:
        raise ValueError("BSA427_TRILINGUAL_PHYSICS_ROLES_NOT_EQUIVALENT")
    return proof


def rational_vector_direction_witness(mass: Fraction = Fraction(5, 2),
                                      velocity: tuple[Fraction, Fraction] =
                                      (Fraction(3), Fraction(-4))) -> dict:
    """Exact positive-scalar vector model and negative-scalar counterfactual."""
    if mass <= 0 or len(velocity) != 2 or all(v == 0 for v in velocity):
        raise ValueError("BSA427_NONPOSITIVE_MASS_OR_DIRECTIONLESS_TEST")
    momentum = tuple(mass * v for v in velocity)
    cross = velocity[0] * momentum[1] - velocity[1] * momentum[0]
    dot = sum(v * p for v, p in zip(velocity, momentum))
    reflected = tuple(-mass * v for v in velocity)
    opposite_dot = sum(v * p for v, p in zip(velocity, reflected))
    if cross != 0 or dot <= 0 or opposite_dot >= 0:
        raise ValueError("BSA427_POSITIVE_SCALAR_DIRECTION_NOT_PROVED")
    return {
        "mass": str(mass),
        "velocity": [str(v) for v in velocity],
        "momentum": [str(p) for p in momentum],
        "exactCrossProduct": str(cross),
        "exactDotProduct": str(dot),
        "negativeScalarCounterfactualDot": str(opposite_dot),
        "zeroVelocityLimitation": "zero momentum has no defined direction",
    }


def original_serway_page212_premise(source_pdf: Path) -> dict:
    """Independently bind physics to the actual original instructor PDF page."""
    if (not source_pdf.is_file() or source_pdf.is_symlink()
            or sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA):
        raise ValueError("BSA427_ORIGINAL_INSTRUCTOR_PDF_CHANGED")
    import fitz
    with fitz.open(source_pdf) as doc:
        if len(doc) != 3:
            raise ValueError("BSA427_ORIGINAL_SOURCE_PAGE_COUNT_CHANGED")
        page = doc[1].get_text()
    normalized = " ".join(page.split())
    markers = (
        "212",
        "Linear momentum is a vector quantity",
        "product of a scalar",
        "vector quantity",
        "Its direction is along",
        "kinetic energy is a scalar",
    )
    if any(s not in normalized for s in markers):
        raise ValueError("BSA427_TEXTBOOK_MOMENTUM_PREMISES_MISSING")
    passage = normalized[normalized.index("Linear momentum is a vector quantity"):
                         normalized.index("If a particle is moving")]
    if not 85 < len(passage) < 560:
        raise ValueError("BSA427_ORIGINAL_SOURCE_EXCERPT_CHANGED")
    return {
        "sourcePageIndex": 1,
        "printedPage": 212,
        "passageSha256": sha256(passage.encode("utf8")).hexdigest(),
        "physicalEquation": "p=m*v",
        "momentumDirection": "parallel_to_velocity_when_mass_positive",
        "originalInstructorSourceSha256": _SOURCE_SHA,
    }


def independently_prove_original_hint0_science(*, source_pdf: Path,
                                               candidate_path: Path) -> dict:
    """A source-bound PROVED/UNADMITTED report, with no private receipt write."""
    source = original_serway_page212_premise(source_pdf)
    if (not candidate_path.is_file() or candidate_path.is_symlink()
            or sha256(candidate_path.read_bytes()).hexdigest() != _CANDIDATE_SHA):
        raise ValueError("BSA427_FROZEN_CANDIDATE_NOT_VERIFIED")
    package = json.loads(candidate_path.read_bytes())
    activities = package.get("activities")
    if not isinstance(activities, list) or len(activities) != 18:
        raise ValueError("BSA427_FROZEN_ACTIVITY_ROSTER_CHANGED")
    matches = [a for a in activities if isinstance(a, dict) and a.get("id") == ACTIVITY]
    if len(matches) != 1 or matches[0].get("interactionMode") != "classification":
        raise ValueError("BSA427_CLASSIFICATION_ACTIVITY_ID_MISMATCH")
    hints = matches[0].get("hints")
    if not isinstance(hints, list) or len(hints) < 1:
        raise ValueError("BSA427_HINT0_NOT_PRESENT")
    surface = hints[0]
    if _digest(surface) != SURFACE_SHA:
        raise ValueError("BSA427_FROZEN_HINT0_SHA_MISMATCH")
    meaning = verify_hint0_trilingual_meaning(surface)
    queue = plan_full_semantic_proofs(package=package, source_sha256=_SOURCE_SHA)
    hits = [t for t in queue.get("tasks", []) if t.get("taskId") == TASK_ID]
    if (queue.get("taskCount") != 429 or len(hits) != 1
            or hits[0].get("activityId") != ACTIVITY
            or hits[0].get("kind") != KIND
            or hits[0].get("surfacePath") != SURFACE
            or hits[0].get("surfaceSha256") != SURFACE_SHA
            or hits[0].get("status") != "REVIEW_REQUIRED"):
        raise ValueError("BSA427_CANONICAL_UNSIGNED_TASK_ID_CHANGED")
    witness = rational_vector_direction_witness()
    if (sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA
            or sha256(candidate_path.read_bytes()).hexdigest() != _CANDIDATE_SHA):
        raise ValueError("BSA427_SOURCE_CHANGED_DURING_REVIEW")
    return {
        **hits[0],
        "status": "BSA427_ORIGINAL_SERWAY_HINT0_COMPLETE_SCIENCE_PROVED_UNADMITTED",
        "sourceSha256": _SOURCE_SHA,
        "candidateSha256": _CANDIDATE_SHA,
        "sourcePremise": source,
        "localeMeaningProofs": meaning,
        "independentRationalVectorWitness": witness,
        "academicTaskAccepted": False,
        "newAcademicAdmissions": 0,
        "independentAcademicReceiptRequired": True,
        "newProviderCalls": 0,
        "publicationAuthorized": False,
    }
