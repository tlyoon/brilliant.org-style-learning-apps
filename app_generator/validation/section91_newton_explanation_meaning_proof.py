"""Source-bound meaning proof for the complete MCQ03 explanation."""
from __future__ import annotations

from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path
import re

from app_generator.runtime.v3_selected_textbook_scientific_provenance import _source_activity_anchors
from app_generator.validation.full_semantic_proof_queue import LANGS, SHA, plan_full_semantic_proofs
from app_generator.validation.section91_formal_physics import _CANDIDATE_SHA, _SOURCE_SHA, _digest, _source_axioms
from app_generator.validation.section91_newton_explanation_proof import _ACTIVITY, _PROMPT, _locale_hashes
from app_generator.validation.source_passages import extract_pages

_POSITION = 3
_KIND = "TRILINGUAL_MEANING_EQUIVALENCE"
_SURFACE = "explanation"
_PREMISES = (
    "linear momentum is a vector",
    "defined to be the product of the mass and velocity",
    "time rate of change of the linear momentum",
)

# These grammars cover the entire frozen teaching explanation. The Chinese
# conclusion carries an explicit increase, so keep it distinct during parsing.
_GRAMMARS = {
    "en": (
        r"Newton formulated his second law of motion in terms of momentum: the resultant force acting on a "
        r"particle equals the time rate of change of its linear momentum, sum F = dp/dt\. "
        r"A nonzero net force means that momentum is actively changing\. "
        r"If the net force is constant and in the direction of motion, momentum changes at a steady rate "
        r"in that direction\."
    ),
    "ms": (
        r"Newton merumuskan hukum gerakan keduanya dalam sebutan momentum: daya padu yang bertindak ke atas "
        r"zarah adalah sama dengan kadar perubahan momentum linearnya terhadap masa, jumlah F = dp/dt\. "
        r"Daya padu bukan sifar bermakna momentum sedang berubah secara aktif\. "
        r"Jika daya padu adalah malar dan mengikut arah pergerakan, momentum berubah pada kadar yang tetap "
        r"dalam arah tersebut\."
    ),
    "zh": (
        r"牛顿用动量形式表述了他的第二运动定律：作用在粒子上的合力等于其线动量对时间的变化率，即合外力 = dp/dt。"
        r"非零合外力意味着动量正在发生变化。如果合外力恒定且与运动方向一致，动量将沿该方向以恒定速率持续(?P<increase>增加)。"
    ),
}


def _parse_explanations(surface: object) -> dict:
    if not isinstance(surface, dict) or set(surface) != set(LANGS):
        raise ValueError("BSA335_COMPLETE_NEWTON_EXPLANATION_LOCALES_REQUIRED")
    claims = {}
    for locale, grammar in _GRAMMARS.items():
        text = surface[locale]
        match = re.fullmatch(grammar, text) if isinstance(text, str) else None
        if match is None:
            raise ValueError("BSA335_UNSUPPORTED_COMPLETE_NEWTON_EXPLANATION_MEANING")
        claims[locale] = {
            "system": "singleParticle",
            "netForceEqualsLinearMomentumTimeDerivative": True,
            "nonzeroNetForceChangesMomentumVector": True,
            "steadyChangeAlongMotionCondition": "constantNetForceInDirectionOfMotion",
            "conclusion": "steadyIncreaseAlongMotion" if match.groupdict().get("increase") else "steadyChangeAlongMotion",
        }
    return claims


def _dot(left: tuple[F, F], right: tuple[F, F]) -> F:
    return sum((a * b for a, b in zip(left, right)), F(0))


def _model(mass: F, velocity: tuple[F, F], force: tuple[F, F], force_rate: tuple[F, F], dt: F) -> dict:
    # Integrate acceleration for an affine net force independently of the
    # momentum-rate claim, then differentiate p(t) = m v(t) component by component.
    initial_p = tuple(mass * v for v in velocity)
    final_v = tuple(v + f / mass * dt + s / mass * dt**2 / 2 for v, f, s in zip(velocity, force, force_rate))
    final_p = tuple(mass * v for v in final_v)
    rate_polynomial = tuple((mass * (f / mass), mass * (s / mass)) for f, s in zip(force, force_rate))
    initial_rate = tuple(constant for constant, _ in rate_polynomial)
    final_rate = tuple(constant + slope * dt for constant, slope in rate_polynomial)
    final_force = tuple(f + s * dt for f, s in zip(force, force_rate))
    delta_p = tuple(end - start for start, end in zip(initial_p, final_p))
    if (initial_rate != force or final_rate != final_force
            or delta_p != tuple((f + end) * dt / 2 for f, end in zip(force, final_force))):
        raise ValueError("BSA335_NEWTON_VECTOR_RATE_NOT_DERIVED")
    cross = initial_p[0] * force[1] - initial_p[1] * force[0]
    # d(|p|²)/dt = 2 p·F. Positive collinearity implies F = λp with λ > 0.
    # For constant F, p(t) = (1 + λt)p(0), so both the component along
    # motion and the magnitude grow at the same constant positive rate.
    dot = _dot(initial_p, force)
    aligned = cross == 0 and dot > 0
    constant = not any(force_rate)
    scale_rate = None
    if aligned and constant:
        scale_rate = dot / _dot(initial_p, initial_p)
        if final_p != tuple((1 + scale_rate * dt) * p for p in initial_p):
            raise ValueError("BSA335_ALIGNED_MOMENTUM_SCALING_NOT_DERIVED")
    return {
        "mass": str(mass), "elapsedTime": str(dt),
        "initialMomentum": list(map(str, initial_p)), "finalMomentum": list(map(str, final_p)),
        "initialMomentumRate": list(map(str, initial_rate)), "finalMomentumRate": list(map(str, final_rate)),
        "squaredMomentumMagnitudeInitialRate": str(2 * dot),
        "constantNetForce": constant,
        "initialForceAlongMotion": aligned,
        "constantAlignedMomentumScaleRate": str(scale_rate) if scale_rate is not None else None,
        "netMomentumChangeOverInterval": any(delta_p),
        "momentumMagnitudeIncreases": _dot(final_p, final_p) > _dot(initial_p, initial_p),
    }


def _derive_meaning(claims: dict) -> tuple[dict, dict]:
    zero = (F(0), F(0))
    mass, velocity, dt = F(3, 2), (F(2), F(3)), F(2, 3)
    models = {
        "alignedOblique": _model(mass, velocity, (F(4, 3), F(2)), zero, dt),
        "alignedReversedComponent": _model(F(5, 4), (F(-3), F(1)), (F(-6, 5), F(2, 5)), zero, F(7, 3)),
        "opposing": _model(mass, velocity, (F(-2), F(-3)), zero, dt),
        "perpendicularInitially": _model(mass, velocity, (F(-3), F(2)), zero, dt),
        "varyingAlongMotion": _model(mass, velocity, (F(2), F(3)), (F(4), F(6)), dt),
        "zeroForce": _model(mass, velocity, zero, zero, dt),
    }
    for name in ("alignedOblique", "alignedReversedComponent"):
        row = models[name]
        scale_rate = row["constantAlignedMomentumScaleRate"]
        if not (scale_rate is not None and F(scale_rate) > 0
                and row["netMomentumChangeOverInterval"] and row["momentumMagnitudeIncreases"]
                and F(row["squaredMomentumMagnitudeInitialRate"]) > 0):
            raise ValueError("BSA335_ALIGNED_FORCE_DOES_NOT_DERIVE_STEADY_INCREASE")
    opposing, perpendicular, varying, idle = (
        models[name] for name in ("opposing", "perpendicularInitially", "varyingAlongMotion", "zeroForce")
    )
    if (not opposing["netMomentumChangeOverInterval"] or opposing["momentumMagnitudeIncreases"]
            or not perpendicular["netMomentumChangeOverInterval"] or perpendicular["squaredMomentumMagnitudeInitialRate"] != "0"
            or not varying["initialForceAlongMotion"] or varying["initialMomentumRate"] == varying["finalMomentumRate"]
            or idle["netMomentumChangeOverInterval"]):
        raise ValueError("BSA335_NEWTON_MEANING_CONTROLS_NOT_DERIVED")

    conclusions = {meaning["conclusion"] for meaning in claims.values()}
    if conclusions != {"steadyChangeAlongMotion", "steadyIncreaseAlongMotion"}:
        raise ValueError("BSA335_NEWTON_CONCLUSIONS_NOT_EQUIVALENT_IN_CONTEXT")
    return {
        "netForceEqualsLinearMomentumTimeDerivative": True,
        "nonzeroNetForceChangesMomentumVector": True,
        "constantNetForceAlongMotionGivesSteadyMomentumMagnitudeIncrease": True,
        "increaseWithoutAlignedForceImplied": False,
    }, models


def independently_prove_newton_explanation_meaning(*, source_pdf: Path, candidate_path: Path) -> dict:
    if any(path.is_symlink() or not path.is_file() for path in (source_pdf, candidate_path)):
        raise ValueError("BSA335_EXACT_SERWAY_AND_V20_REQUIRED")
    raw = candidate_path.read_bytes()
    if sha256(raw).hexdigest() != _CANDIDATE_SHA or sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA:
        raise ValueError("BSA335_EXACT_SERWAY_AND_V20_REQUIRED")
    package = json.loads(raw)
    activities = package["activities"]
    if len(activities) != 18:
        raise ValueError("BSA335_FROZEN_THIRD_ACTIVITY_REQUIRED")
    activity = activities[_POSITION - 1]
    if activity["id"] != _ACTIVITY or activity["type"] != "mcq":
        raise ValueError("BSA335_FROZEN_THIRD_ACTIVITY_REQUIRED")
    prompt_hashes = _locale_hashes(activity.get("prompt"), _PROMPT)
    explanation = activity.get(_SURFACE)
    claims = _parse_explanations(explanation)

    axioms = _source_axioms(source_pdf, _SOURCE_SHA)
    if any(axioms.get(premise, 0) < 1 for premise in _PREMISES):
        raise ValueError("BSA335_ORIGINAL_NEWTON_VECTOR_PREMISES_REQUIRED")
    derived, models = _derive_meaning(claims)
    anchor, = _source_activity_anchors(pages=extract_pages(source_pdf), activities=[activity])
    if (anchor.get("activityId") != _ACTIVITY or anchor.get("uniquePagePassageLocated") is not True
            or type(anchor.get("physicalPage")) is not int or not 1 <= anchor["physicalPage"] <= 3
            or not SHA.fullmatch(str(anchor.get("passageSha256")))):
        raise ValueError("BSA335_ORIGINAL_NEWTON_EXPLANATION_ANCHOR_REQUIRED")
    if (sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA
            or sha256(candidate_path.read_bytes()).hexdigest() != _CANDIDATE_SHA):
        raise ValueError("BSA335_SOURCE_OR_CANDIDATE_CHANGED_DURING_PROOF")

    queue = plan_full_semantic_proofs(package=package, source_sha256=_SOURCE_SHA)
    hits = [task for task in queue["tasks"] if task["activityId"] == _ACTIVITY
            and task["kind"] == _KIND and task["surfacePath"] == _SURFACE]
    if queue["taskCount"] != 429 or len(hits) != 1 or hits[0]["surfaceSha256"] != _digest(explanation):
        raise ValueError("BSA335_CANONICAL_NEWTON_EXPLANATION_MEANING_TASK_NOT_REDERIVED")
    return {
        **hits[0], "sourceSha256": _SOURCE_SHA, "candidateSha256": _CANDIDATE_SHA,
        "sourcePageIndex": anchor["physicalPage"], "sourcePassageSha256": anchor["passageSha256"],
        "sourcePhysicsPremisesSha256": _digest({premise: axioms[premise] for premise in _PREMISES}),
        "promptLocaleSha256": prompt_hashes, "localeClaims": claims, "derivedMeaning": derived,
        "exactVectorModels": models, "academicTaskAccepted": False,
        "completeAcademicProofGatesStillOpen": 90, "newProviderCalls": 0, "publicationAuthorized": False,
    }
