"""Original Serway proof of the complete MCQ04 explanation in EN/MS/ZH."""
from __future__ import annotations

from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path
import re

from app_generator.runtime.v3_selected_textbook_scientific_provenance import _source_activity_anchors
from app_generator.validation.full_semantic_proof_queue import LANGS, SHA, plan_full_semantic_proofs
from app_generator.validation.section91_formal_physics import _CANDIDATE_SHA, _SOURCE_SHA, _digest, _source_axioms
from app_generator.validation.section91_glider_explanation_proof import _ACTIVITY
from app_generator.validation.source_passages import extract_pages

_POSITION = 4
_KIND = "TRILINGUAL_MEANING_EQUIVALENCE"
_SURFACE = "explanation"
_PREMISES = (
    "linear momentum is a vector", "defined to be the product of the mass and velocity",
    "kinetic energy can transform",
)

# The entire generated explanation must match. The alternatives keep the
# quantifier, sign and quantity of each claim explicit when comparing locales.
_GRAMMARS = {
    "en": (
        r"This fundamental comparison highlights the core physical distinction between linear momentum "
        r"and kinetic energy discussed in Section 9\.1\. Because momentum is a (?:(?P<vector>vector)|scalar) "
        r"quantity, directional cancellation (?:(?P<possible>can)|must) occur, resulting in a system with "
        r"(?:(?P<zero>zero)|nonzero) total linear momentum despite internal motion\. Kinetic energy, however, "
        r"is a (?:(?P<scalar>scalar)|vector) quantity that is strictly (?:(?P<nonnegative>non-negative)|negative) "
        r"for moving bodies; hence, the kinetic energies of individual moving parts always "
        r"(?:(?P<adds>sum to)|cancel to) a (?:(?P<positive>positive)|zero) total value\."
    ),
    "ms": (
        r"Perbandingan asas ini menonjolkan perbezaan fizikal utama antara momentum linear dan tenaga kinetik "
        r"seperti yang dibincangkan dalam Seksyen 9\.1\. Oleh kerana momentum ialah kuantiti "
        r"(?:(?P<vector>vektor)|skalar), pembatalan arah (?:(?P<possible>boleh)|mesti) berlaku, menghasilkan "
        r"sistem dengan jumlah momentum linear (?:(?P<zero>sifar)|bukan sifar) walaupun terdapat gerakan dalaman\. "
        r"Walau bagaimanapun, tenaga kinetik ialah kuantiti (?:(?P<scalar>skalar)|vektor) yang sentiasa "
        r"(?:(?P<nonnegative>bukan negatif)|negatif) untuk jasad yang bergerak; oleh itu, tenaga kinetik setiap "
        r"bahagian yang bergerak sentiasa (?:(?P<adds>dijumlahkan)|dibatalkan) menjadi nilai "
        r"(?:(?P<positive>positif)|sifar)\."
    ),
    "zh": (
        r"这一基本对比突出了第9\.1节中讨论的线动量与动能之间的核心物理区别。因为动量是(?:(?P<vector>矢量)|标量)，"
        r"存在方向抵消，即使系统内部各部分在运动，系统的总线动量也(?:(?P<possible>可能)|必定)为(?:(?P<zero>零)|非零)。"
        r"然而，动能是(?:(?P<scalar>标量)|矢量)，运动物体的动能恒为(?:(?P<nonnegative>非负值)|负值)；"
        r"因此，各个运动部件的动能(?:(?P<adds>相加)|相消)总会得到一个(?:(?P<positive>正)|零)的总和。"
    ),
}


def _parse_meanings(explanation: object) -> dict:
    if not isinstance(explanation, dict) or set(explanation) != set(LANGS):
        raise ValueError("BSA338_COMPLETE_GLIDER_EXPLANATION_LOCALES_REQUIRED")
    meanings = {}
    for locale, grammar in _GRAMMARS.items():
        sentence = explanation[locale]
        match = re.fullmatch(grammar, sentence) if isinstance(sentence, str) else None
        if match is None:
            raise ValueError("BSA338_UNSUPPORTED_COMPLETE_GLIDER_EXPLANATION_MEANING")
        meanings[locale] = {
            "linearMomentumIsVector": match["vector"] is not None,
            "directionalCancellationCanYieldZeroTotalMomentumDuringMotion": bool(match["possible"] and match["zero"]),
            "kineticEnergyIsScalar": match["scalar"] is not None,
            "movingBodyKineticEnergyIsNonnegative": match["nonnegative"] is not None,
            "movingPartsKineticEnergiesAddToPositiveTotal": bool(match["adds"] and match["positive"]),
        }
    return meanings


def _model(masses: tuple[F, F], velocities: tuple[tuple[F, F], tuple[F, F]]) -> dict:
    # Positive scalar mass preserves vector direction in p = mv. The squared
    # speed is invariant under axis changes and positive for every nonzero v.
    forward, backward = (tuple(m * v for v in velocity) for m, velocity in zip(masses, velocities))
    speed_squared = tuple(sum(v**2 for v in velocity) for velocity in velocities)
    energies = tuple(m * v2 / 2 for m, v2 in zip(masses, speed_squared))
    return {
        "masses": list(map(str, masses)), "velocities": [list(map(str, v)) for v in velocities],
        "momenta": [list(map(str, p)) for p in (forward, backward)],
        "totalMomentum": [str(a + b) for a, b in zip(forward, backward)],
        "kineticEnergies": list(map(str, energies)), "totalKineticEnergy": str(sum(energies)),
    }


def _derive_meaning() -> tuple[dict, dict]:
    m, v, rest = F(3, 2), (F(3, 5), F(4, 5)), (F(0), F(0))
    opposite = (-v[0], -v[1])
    w = (F(-12, 7), F(5, 7))
    models = {
        "opposedOblique": _model((m, m), (v, opposite)),
        "opposedDifferentHeading": _model((F(11, 4), F(11, 4)), (w, (-w[0], -w[1]))),
        "unequalMass": _model((m, F(5, 2)), (v, opposite)),
        "oneMoving": _model((m, m), (v, rest)),
        "bothStationary": _model((m, m), (rest, rest)),
    }
    for name in ("opposedOblique", "opposedDifferentHeading"):
        row = models[name]
        first, second = (tuple(map(F, p)) for p in row["momenta"])
        k1, k2 = map(F, row["kineticEnergies"])
        if (not any(first) or second != tuple(-p for p in first) or row["totalMomentum"] != ["0", "0"]
                or not k1 == k2 > 0 or F(row["totalKineticEnergy"]) != k1 + k2):
            raise ValueError("BSA338_GLIDER_DIRECTIONAL_CANCELLATION_NOT_DERIVED")

    unequal, moving, stationary = (models[name] for name in ("unequalMass", "oneMoving", "bothStationary"))
    if (unequal["totalMomentum"] == ["0", "0"] or F(unequal["totalKineticEnergy"]) <= 0
            or moving["kineticEnergies"][1] != "0" or F(moving["totalKineticEnergy"]) <= 0
            or stationary["totalMomentum"] != ["0", "0"] or stationary["totalKineticEnergy"] != "0"):
        raise ValueError("BSA338_GLIDER_MEANING_CONTROLS_NOT_DERIVED")
    # For equal masses and opposed v, m(v + (-v)) vanishes. Unequal masses
    # at the same opposed velocities leave (m1 - m2)v. Each m|v|^2/2 is a
    # nonnegative scalar, so one positive term suffices for a positive sum.
    return {
        "linearMomentumIsVector": True,
        "directionalCancellationCanYieldZeroTotalMomentumDuringMotion": True,
        "kineticEnergyIsScalar": True,
        "movingBodyKineticEnergyIsNonnegative": True,
        "movingPartsKineticEnergiesAddToPositiveTotal": True,
    }, models


def independently_prove_glider_explanation_meaning(*, source_pdf: Path, candidate_path: Path) -> dict:
    if any(path.is_symlink() or not path.is_file() for path in (source_pdf, candidate_path)):
        raise ValueError("BSA338_EXACT_SERWAY_AND_V20_REQUIRED")
    raw = candidate_path.read_bytes()
    if sha256(raw).hexdigest() != _CANDIDATE_SHA or sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA:
        raise ValueError("BSA338_EXACT_SERWAY_AND_V20_REQUIRED")
    package = json.loads(raw)
    activities = package["activities"]
    if len(activities) != 18:
        raise ValueError("BSA338_FROZEN_FOURTH_ACTIVITY_REQUIRED")
    activity = activities[_POSITION - 1]
    if activity["id"] != _ACTIVITY or activity["type"] != "mcq":
        raise ValueError("BSA338_FROZEN_FOURTH_ACTIVITY_REQUIRED")
    explanation = activity.get(_SURFACE)
    meanings = _parse_meanings(explanation)
    derived, models = _derive_meaning()
    if any(meaning != derived for meaning in meanings.values()):
        raise ValueError("BSA338_GLIDER_EXPLANATION_DISAGREES_WITH_MOMENTUM_AND_ENERGY")

    axioms = _source_axioms(source_pdf, _SOURCE_SHA)
    if any(axioms.get(premise, 0) < 1 for premise in _PREMISES):
        raise ValueError("BSA338_ORIGINAL_MOMENTUM_ENERGY_PREMISES_REQUIRED")
    anchor, = _source_activity_anchors(pages=extract_pages(source_pdf), activities=[activity])
    if (anchor.get("activityId") != _ACTIVITY or anchor.get("uniquePagePassageLocated") is not True
            or type(anchor.get("physicalPage")) is not int or not 1 <= anchor["physicalPage"] <= 3
            or not SHA.fullmatch(str(anchor.get("passageSha256")))):
        raise ValueError("BSA338_ORIGINAL_GLIDER_EXPLANATION_SOURCE_ANCHOR_REQUIRED")
    if (sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA
            or sha256(candidate_path.read_bytes()).hexdigest() != _CANDIDATE_SHA):
        raise ValueError("BSA338_SOURCE_OR_CANDIDATE_CHANGED_DURING_PROOF")

    queue = plan_full_semantic_proofs(package=package, source_sha256=_SOURCE_SHA)
    hits = [task for task in queue["tasks"] if task["activityId"] == _ACTIVITY
            and task["kind"] == _KIND and task["surfacePath"] == _SURFACE]
    if queue["taskCount"] != 429 or len(hits) != 1 or hits[0]["surfaceSha256"] != _digest(explanation):
        raise ValueError("BSA338_CANONICAL_GLIDER_EXPLANATION_MEANING_TASK_NOT_REDERIVED")
    return {
        **hits[0], "sourceSha256": _SOURCE_SHA, "candidateSha256": _CANDIDATE_SHA,
        "sourcePageIndex": anchor["physicalPage"], "sourcePassageSha256": anchor["passageSha256"],
        "sourcePhysicsPremisesSha256": _digest({premise: axioms[premise] for premise in _PREMISES}),
        "localeMeanings": meanings, "derivedMeaning": derived, "exactVectorModels": models,
        "academicTaskAccepted": False, "completeAcademicProofGatesStillOpen": 90,
        "newProviderCalls": 0, "publicationAuthorized": False,
    }
