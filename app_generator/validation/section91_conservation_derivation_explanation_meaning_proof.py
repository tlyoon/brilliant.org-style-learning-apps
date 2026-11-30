"""Source-bound equivalence of the complete Interactive 05 explanation."""
from __future__ import annotations

from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import re

from app_generator.validation.full_semantic_proof_queue import plan_full_semantic_proofs
from app_generator.validation.section91_conservation_derivation_explanation_proof import (
    _ACTIVITY,
    _POSITION,
    independently_prove_conservation_derivation_explanation,
)
from app_generator.validation.section91_formal_physics import _CANDIDATE_SHA, _SOURCE_SHA, _digest

_KIND = "TRILINGUAL_MEANING_EQUIVALENCE"
_SURFACE = "explanation"
_GRAMMARS = {
    "en": (
        r"Conservation of (?P<quantity>linear momentum|kinetic energy) is derived directly from Newton's laws of motion[.] "
        r"Newton's (?P<cancellation_law>third|second) law guarantees that (?P<pair>internal|external) "
        r"action-reaction forces cancel when summed across the (?P<scope>isolated|open) system[.] "
        r"Expressing these forces through Newton's (?P<rate_law>second|third) law links them to the "
        r"(?P<rate>time rate of change of momentum|momentum divided by time)[.] "
        r"While each particle experiences a (?P<individual_force>non-zero|zero) force and "
        r"(?P<individual_momentum>changes|maintains) its individual momentum, the system as a whole "
        r"experiences (?P<system_force>zero|non-zero) (?P<force_scope>net external|net internal|net) force, "
        r"ensuring that the combined momentum (?P<conclusion>remains constant|is zero)[.]"
    ),
    "ms": (
        r"Pemuliharaan (?P<quantity>momentum linear|tenaga kinetik) diterbitkan secara langsung daripada hukum gerakan Newton[.] "
        r"Hukum (?P<cancellation_law>ketiga|kedua) Newton menjamin bahawa daya tindakan-tindak balas "
        r"(?P<pair>dalaman|luaran) saling membatal apabila dijumlahkan merentas sistem (?P<scope>terpencil|terbuka)[.] "
        r"Mengungkapkan daya ini melalui hukum (?P<rate_law>kedua|ketiga) Newton menghubungkannya dengan "
        r"(?P<rate>kadar perubahan momentum terhadap masa|momentum dibahagikan dengan masa)[.] "
        r"Walaupun setiap zarah mengalami daya (?P<individual_force>bukan sifar|sifar) dan "
        r"(?P<individual_momentum>mengubah|mengekalkan) momentum individunya, sistem secara keseluruhan "
        r"mengalami (?P<force_scope>daya bersih|daya luar bersih|daya dalaman bersih) (?P<system_force>sifar|bukan sifar), "
        r"memastikan bahawa momentum gabungan (?P<conclusion>kekal malar|adalah sifar)[.]"
    ),
    "zh": (
        r"(?P<quantity>线动量|动能)守恒是直接从牛顿运动定律推导出来的。"
        r"牛顿第(?P<cancellation_law>三|二)定律保证了在整个(?P<scope>孤立|开放)系统内求和时，"
        r"(?P<pair>内部|外部)的作用力与反作用力相互抵消。"
        r"通过牛顿第(?P<rate_law>二|三)定律表达这些力，将它们与(?P<rate>动量的时间变化率|动量除以时间)联系起来。"
        r"虽然每个粒子都受到(?P<individual_force>非零|零)的力并(?P<individual_momentum>改变|保持)各自的动量，"
        r"但系统整体受到的(?P<force_scope>合外力|合内力|合力)为(?P<system_force>零|非零)，"
        r"从而确保了总动量(?P<conclusion>保持恒定|为零)。"
    ),
}


def _interpret(surface: object, *, system_net_force_is_external: bool) -> dict:
    if not isinstance(surface, dict) or surface.keys() != _GRAMMARS.keys():
        raise ValueError("BSA368_COMPLETE_CONSERVATION_EXPLANATION_LOCALES_REQUIRED")
    meanings = {}
    for locale, grammar in _GRAMMARS.items():
        text = surface[locale]
        match = re.fullmatch(grammar, text) if isinstance(text, str) else None
        if match is None:
            raise ValueError("BSA368_UNSUPPORTED_COMPLETE_CONSERVATION_EXPLANATION")
        force_scope = match["force_scope"]
        external = force_scope in {"net external", "daya luar bersih", "合外力"}
        system_net = force_scope in {"net", "daya bersih", "合力"}
        covers_external = external or (system_net and system_net_force_is_external)
        meanings[locale] = {
            "linearMomentumConservationFromNewtonLaws": match["quantity"] in {"linear momentum", "momentum linear", "线动量"},
            "isolatedSystem": match["scope"] in {"isolated", "terpencil", "孤立"},
            "internalActionReactionCancellation": match["pair"] in {"internal", "dalaman", "内部"},
            "cancellationLaw": 3 if match["cancellation_law"] in {"third", "ketiga", "三"} else 2,
            "momentumRateLaw": 2 if match["rate_law"] in {"second", "kedua", "二"} else 3,
            "forceGivesTimeDerivative": match["rate"] in {
                "time rate of change of momentum", "kadar perubahan momentum terhadap masa", "动量的时间变化率",
            },
            "nonzeroIndividualForceDuringInteraction": match["individual_force"] in {"non-zero", "bukan sifar", "非零"},
            "individualMomentumChangesDuringInteraction": match["individual_momentum"] in {"changes", "mengubah", "改变"},
            "zeroNetExternalForceOnSystem": covers_external and match["system_force"] in {"zero", "sifar", "零"},
            "combinedMomentumIsConstant": match["conclusion"] in {"remains constant", "kekal malar", "保持恒定"},
        }
    return meanings


def _checked_impulse(model: dict) -> tuple[tuple[Fraction, ...], ...]:
    """Reconcile individual momentum exchange with the impulse on the full pair."""
    duration = Fraction(model["duration"])
    external_first, external_second = (tuple(map(Fraction, row)) for row in model["externalForces"])
    mutual = tuple(map(Fraction, model["mutualForceOnParticle1"]))
    first, second = (tuple(map(Fraction, row)) for row in model["particleMomentumChanges"])
    initial, final = (tuple(map(Fraction, model[key])) for key in ("systemMomentumBefore", "systemMomentumAfter"))
    expected_first = tuple((force + applied) * duration for force, applied in zip(mutual, external_first, strict=True))
    expected_second = tuple((applied - force) * duration for force, applied in zip(mutual, external_second, strict=True))
    system_change = tuple(end - start for start, end in zip(initial, final, strict=True))
    external_impulse = tuple((a + b) * duration for a, b in zip(external_first, external_second, strict=True))
    if duration <= 0 or (first, second) != (expected_first, expected_second) or system_change != external_impulse:
        raise ValueError("BSA368_PARTICLE_AND_SYSTEM_IMPULSE_DISAGREE")
    return first, second, initial, final


def _derive_meaning(physics: dict) -> dict:
    # The two rates refer to the same internal force with opposite signs and
    # independent external forces. Their sum gives the system's net force.
    rates = physics["generalVectorRate"]
    combined_rate = [a + b for a, b in zip(rates["particle1Rate"], rates["particle2Rate"], strict=True)]
    if (rates["particle1Rate"] != [1, 1, 0] or rates["particle2Rate"] != [-1, 0, 1]
            or combined_rate != [0, 1, 1] or combined_rate != rates["systemRate"]):
        raise ValueError("BSA368_SYSTEM_NET_FORCE_NOT_DERIVED")
    zero = (Fraction(0), Fraction(0))
    isolated = physics["isolatedModels"]
    if len(isolated) != 2:
        raise ValueError("BSA368_TWO_ISOLATED_INTERACTIONS_REQUIRED")
    for model in isolated:
        first, second, before, after = _checked_impulse(model)
        if model["externalForces"] != [["0", "0"], ["0", "0"]] or zero in (first, second, before) or before != after:
            raise ValueError("BSA368_ISOLATED_EXCHANGE_OR_CONSTANCY_NOT_DERIVED")
    coasting = _checked_impulse(physics["zeroInteractionControl"])
    forced = _checked_impulse(physics["externalForceCountermodel"])
    if coasting[:2] != (zero, zero) or coasting[2] != coasting[3] or forced[2] == forced[3]:
        raise ValueError("BSA368_INTERACTION_AND_EXTERNAL_FORCE_SCOPE_NOT_DERIVED")
    return {
        "linearMomentumConservationFromNewtonLaws": True,
        "isolatedSystem": True,
        "internalActionReactionCancellation": True,
        "cancellationLaw": 3,
        "momentumRateLaw": 2,
        "forceGivesTimeDerivative": True,
        "nonzeroIndividualForceDuringInteraction": True,
        "individualMomentumChangesDuringInteraction": True,
        "zeroNetExternalForceOnSystem": True,
        "combinedMomentumIsConstant": True,
    }


def independently_prove_conservation_derivation_explanation_meaning(
    *, source_pdf: Path, candidate_path: Path,
) -> dict:
    if candidate_path.is_symlink() or not candidate_path.is_file():
        raise ValueError("BSA368_SOURCE_BINDING_MISMATCH_EXACT_V20_REQUIRED")
    raw = candidate_path.read_bytes()
    if sha256(raw).hexdigest() != _CANDIDATE_SHA:
        raise ValueError("BSA368_SOURCE_BINDING_MISMATCH_EXACT_V20_REQUIRED")
    package = json.loads(raw)
    activities = package["activities"]
    if len(activities) != 18:
        raise ValueError("BSA368_FROZEN_FOURTEENTH_ACTIVITY_REQUIRED")
    activity = activities[_POSITION - 1]
    if (activity["id"], activity["type"], activity.get("interactionMode")) != (_ACTIVITY, "interactive", "ordering"):
        raise ValueError("BSA368_FROZEN_FOURTEENTH_ACTIVITY_REQUIRED")

    # Reopen the original source with the established A40 science producer.
    # Its science row and this equivalence row share the explanation surface.
    source = independently_prove_conservation_derivation_explanation(source_pdf=source_pdf, candidate_path=candidate_path)
    physics = source["physics"]
    derived = _derive_meaning(physics)
    surface = activity[_SURFACE]
    meanings = _interpret(surface, system_net_force_is_external=physics["generalVectorRate"]["systemRate"] == [0, 1, 1])
    if any(meaning != derived for meaning in meanings.values()):
        raise ValueError("BSA368_EXPLANATION_MEANING_DISAGREES_WITH_SERWAY_PHYSICS")

    queue = plan_full_semantic_proofs(package=package, source_sha256=_SOURCE_SHA)
    hits = [row for row in queue["tasks"] if row["activityId"] == _ACTIVITY
            and row["kind"] == _KIND and row["surfacePath"] == _SURFACE]
    if (queue["taskCount"] != 429 or len(hits) != 1 or hits[0]["surfaceSha256"] != _digest(surface)
            or hits[0]["surfaceSha256"] != source["surfaceSha256"]
            or hits[0]["activitySha256"] != source["activitySha256"] or hits[0]["taskId"] == source["taskId"]):
        raise ValueError("BSA368_CANONICAL_CONSERVATION_EXPLANATION_TASK_NOT_REDERIVED")
    if (sha256(candidate_path.read_bytes()).hexdigest() != _CANDIDATE_SHA
            or sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA):
        raise ValueError("BSA368_SOURCE_BINDING_MISMATCH_SOURCE_OR_CANDIDATE_CHANGED_DURING_PROOF")

    proof = {
        **hits[0], "sourceSha256": _SOURCE_SHA, "candidateSha256": _CANDIDATE_SHA,
        "sourcePageIndex": source["sourcePageIndex"], "sourcePassageSha256": source["sourcePassageSha256"],
        "sourcePhysicsPremisesSha256": source["sourcePhysicsPremisesSha256"],
        "localeMeanings": meanings, "derivedMeaning": derived, "exactModels": physics,
        "academicTaskAccepted": False, "completeAcademicProofGatesStillOpen": 90,
        "newProviderCalls": 0, "publicationAuthorized": False,
    }
    return {**proof, "witnessSha256": _digest(proof)}
