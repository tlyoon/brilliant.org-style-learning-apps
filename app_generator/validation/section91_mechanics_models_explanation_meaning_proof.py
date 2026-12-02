"""BSA381: independent English/Malay/Chinese Interactive 09 explanation meaning.

Source-bound A88 checks the *complete* meaning, rather than inferring
translation equivalence from immutable surface hashes or generic unit tests.
The pinned original Serway source, exact V20 candidate, A44 science and A87
prompt meaning are independently reopened. No PDF download/model/API call.
"""
from __future__ import annotations

import json
import re
from fractions import Fraction as F
from hashlib import sha256
from pathlib import Path

from app_generator.validation.full_semantic_proof_queue import plan_full_semantic_proofs
from app_generator.validation.section91_formal_physics import _CANDIDATE_SHA, _SOURCE_SHA, _digest
from app_generator.validation.section91_mechanics_models_explanation_proof import (
    _ACTIVITY, _POSITION, _physics,
    independently_prove_mechanics_models_explanation,
)
from app_generator.validation.section91_mechanics_models_prompt_meaning_proof import (
    independently_prove_mechanics_models_prompt_meaning,
)

_KIND = "TRILINGUAL_MEANING_EQUIVALENCE"
_SURFACE = "explanation"
_GRAMMARS = {
    "en": (
        r"Section (?P<section>9[.]1|9[.]2) introduces "
        r"(?P<law>Newton's second law|Newton's first law) in its "
        r"(?P<form>generalized|restricted) form, "
        r"(?P<equation>Sigma F = dp/dt|Sigma F = p), showing that "
        r"(?P<force>net force|balanced force) causes a "
        r"(?P<rate>time rate of change|fixed value) of "
        r"(?P<momentum>linear momentum|kinetic energy)[.] "
        r"The text also (?P<compare>contrasts|equates) momentum and kinetic energy: "
        r"(?P<energy>kinetic energy|linear momentum) is a (?P<scalar>scalar|vector) "
        r"that (?P<transform>transforms|does not transform) into "
        r"(?P<others>other types of energy|other types of momentum) "
        r"[(]such as (?P<potential>potential|momentum) or "
        r"(?P<internal>internal energy|momentum)[)], whereas "
        r"(?P<vector_quantity>linear momentum|kinetic energy) is a "
        r"(?P<vector>vector|scalar) with (?P<type>only one physical type|multiple physical types), "
        r"meaning it (?P<nontransform>never transforms|can transform) into "
        r"(?P<alternatives>alternative forms|other types of energy)[.]"
    ),
    "ms": (
        r"Seksyen (?P<section>9[.]1|9[.]2) memperkenalkan "
        r"(?P<law>hukum kedua Newton|hukum pertama Newton) dalam bentuk "
        r"(?P<form>teritlak|terhad), "
        r"(?P<equation>Sigma F = dp/dt|Sigma F = p), menunjukkan bahawa "
        r"(?P<force>daya padu|daya seimbang) menyebabkan "
        r"(?P<rate>kadar perubahan|nilai tetap) "
        r"(?P<momentum>momentum linear|tenaga kinetik) terhadap masa[.] "
        r"Teks ini juga (?P<compare>membezakan|menyamakan) momentum dan tenaga kinetik: "
        r"(?P<energy>tenaga kinetik|momentum linear) ialah (?P<scalar>skalar|vektor) "
        r"yang (?P<transform>bertukar|tidak bertukar) menjadi "
        r"(?P<others>jenis tenaga lain|jenis momentum lain) "
        r"[(]seperti (?P<potential>tenaga keupayaan|momentum) atau "
        r"(?P<internal>dalaman|momentum)[)], manakala "
        r"(?P<vector_quantity>momentum linear|tenaga kinetik) ialah "
        r"(?P<vector>vektor|skalar) dengan "
        r"(?P<type>hanya satu jenis fizikal|pelbagai jenis fizikal), "
        r"bermakna ia (?P<nontransform>tidak pernah bertukar|boleh bertukar) menjadi "
        r"(?P<alternatives>bentuk alternatif|tenaga keupayaan)[.]"
    ),
    "zh": (
        r"第 (?P<section>9[.]1|9[.]2) 节介绍了"
        r"(?P<form>广义|特殊)形式的"
        r"(?P<law>牛顿第二定律|牛顿第一定律) "
        r"(?P<equation>Sigma F = dp/dt|Sigma F = p)，表明"
        r"(?P<force>合外力|平衡力)引起"
        r"(?P<momentum>线动量|动能)"
        r"(?P<rate>对时间的变化率|的固定值)。"
        r"课文还(?P<compare>对比了|等同了)动量与动能："
        r"(?P<energy>动能|线动量)是能够"
        r"(?P<transform>转化为|不能转化为)"
        r"(?P<others>其他类型能量|其他类型动量)"
        r"（如(?P<potential>势能|动量)或(?P<internal>内能|动量)）的"
        r"(?P<scalar>标量|矢量)，而"
        r"(?P<vector_quantity>线动量|动能)是"
        r"(?P<type>仅有一种物理类型|有多种物理类型)的"
        r"(?P<vector>矢量|标量)，这意味着它"
        r"(?P<nontransform>绝不会转化为|也会转化为)"
        r"(?P<alternatives>其他替代形式|其他类型能量)。"
    ),
}

_EXPECTED = {
    "section91": True,
    "newtonSecondLaw": True,
    "generalizedMomentumLaw": True,
    "netForceChangesMomentumRate": True,
    "energyVsMomentumContrasted": True,
    "kineticEnergyScalar": True,
    "kineticEnergyConvertsToOtherEnergy": True,
    "potentialAndInternalEnergyExamples": True,
    "linearMomentumVector": True,
    "onePhysicalMomentumType": True,
    "momentumNotConvertedToOtherPhysicalForm": True,
}
_TERMS = {
    "en": {
        "section": "9.1", "law": "Newton's second law", "form": "generalized",
        "equation": "Sigma F = dp/dt", "force": "net force",
        "rate": "time rate of change", "momentum": "linear momentum",
        "compare": "contrasts", "energy": "kinetic energy", "scalar": "scalar",
        "transform": "transforms", "others": "other types of energy",
        "potential": "potential", "internal": "internal energy",
        "vector_quantity": "linear momentum", "vector": "vector",
        "type": "only one physical type", "nontransform": "never transforms",
        "alternatives": "alternative forms",
    },
    "ms": {
        "section": "9.1", "law": "hukum kedua Newton", "form": "teritlak",
        "equation": "Sigma F = dp/dt", "force": "daya padu",
        "rate": "kadar perubahan", "momentum": "momentum linear",
        "compare": "membezakan", "energy": "tenaga kinetik", "scalar": "skalar",
        "transform": "bertukar", "others": "jenis tenaga lain",
        "potential": "tenaga keupayaan", "internal": "dalaman",
        "vector_quantity": "momentum linear", "vector": "vektor",
        "type": "hanya satu jenis fizikal", "nontransform": "tidak pernah bertukar",
        "alternatives": "bentuk alternatif",
    },
    "zh": {
        "section": "9.1", "law": "牛顿第二定律", "form": "广义",
        "equation": "Sigma F = dp/dt", "force": "合外力",
        "rate": "对时间的变化率", "momentum": "线动量",
        "compare": "对比了", "energy": "动能", "scalar": "标量",
        "transform": "转化为", "others": "其他类型能量",
        "potential": "势能", "internal": "内能",
        "vector_quantity": "线动量", "vector": "矢量",
        "type": "仅有一种物理类型", "nontransform": "绝不会转化为",
        "alternatives": "其他替代形式",
    },
}


def interpret_complete_explanation(surface: object) -> dict[str, dict[str, bool]]:
    if not isinstance(surface, dict) or set(surface) != set(_GRAMMARS):
        raise ValueError("BSA381_COMPLETE_EN_MS_ZH_EXPLANATIONS_REQUIRED")
    meanings: dict[str, dict[str, bool]] = {}
    for lang, pattern in _GRAMMARS.items():
        raw = surface[lang]
        match = re.fullmatch(pattern, raw) if isinstance(raw, str) else None
        if match is None:
            raise ValueError("BSA381_UNSUPPORTED_OR_INCOMPLETE_EXPLANATION")
        fields = match.groupdict()
        expected = _TERMS[lang]
        meanings[lang] = {
            "section91": fields["section"] == expected["section"],
            "newtonSecondLaw": fields["law"] == expected["law"],
            "generalizedMomentumLaw": (
                fields["form"] == expected["form"]
                and fields["equation"] == expected["equation"]
            ),
            "netForceChangesMomentumRate": all(
                fields[k] == expected[k] for k in ("force", "rate", "momentum")
            ),
            "energyVsMomentumContrasted": fields["compare"] == expected["compare"],
            "kineticEnergyScalar": (
                fields["energy"] == expected["energy"]
                and fields["scalar"] == expected["scalar"]
            ),
            "kineticEnergyConvertsToOtherEnergy": (
                fields["transform"] == expected["transform"]
                and fields["others"] == expected["others"]
            ),
            "potentialAndInternalEnergyExamples": all(
                fields[k] == expected[k] for k in ("potential", "internal")
            ),
            "linearMomentumVector": (
                fields["vector_quantity"] == expected["vector_quantity"]
                and fields["vector"] == expected["vector"]
            ),
            "onePhysicalMomentumType": fields["type"] == expected["type"],
            "momentumNotConvertedToOtherPhysicalForm": (
                fields["nontransform"] == expected["nontransform"]
                and fields["alternatives"] == expected["alternatives"]
            ),
        }
    return meanings


def _independent_exact_physics() -> dict:
    """Rational momentum derivatives and energy conversion, not text matching."""
    cases = [
        (F(5, 4), (F(2), F(-3)), (F(-1, 2), F(2)), F(3, 2)),
        (F(7, 3), (F(-2), F(5, 2)), (F(4), F(-1)), F(1, 2)),
    ]
    witnesses = []
    for mass, intercept, acceleration, t in cases:
        velocity = tuple(a + b*t for a, b in zip(intercept, acceleration, strict=True))
        momentum = tuple(mass*v for v in velocity)
        force = tuple(mass*a for a in acceleration)
        dt = F(1, 6)
        p_plus = tuple(mass*(a+b*(t+dt)) for a, b in zip(intercept, acceleration, strict=True))
        p_minus = tuple(mass*(a+b*(t-dt)) for a, b in zip(intercept, acceleration, strict=True))
        derivative = tuple((b-a)/(2*dt) for a,b in zip(p_minus,p_plus,strict=True))
        kinetic = mass*sum(v*v for v in velocity)/2
        kinetic_reversed = mass*sum((-v)**2 for v in velocity)/2
        reverse_momentum = tuple(-p for p in momentum)
        if (min(mass,t,dt) <= 0 or force != derivative or force == (0,0)
                or momentum == (0,0) or kinetic <= 0
                or kinetic_reversed != kinetic or reverse_momentum == momentum):
            raise ValueError("BSA381_INDEPENDENT_NEWTONIAN_RATE_OR_SCALAR_ENERGY_NOT_DERIVED")
        witnesses.append({
            "mass":str(mass), "time":str(t), "momentum":list(map(str,momentum)),
            "forceFromRate":list(map(str,derivative)),
            "forceFromAcceleration":list(map(str,force)),
            "kineticEnergy":str(kinetic), "kineticEnergyReversed":str(kinetic_reversed),
            "reversedMomentum":list(map(str,reverse_momentum)),
        })
    science = _physics()
    dimensions = science["dimensionsMLT"]
    if (dimensions != {"force":[1,1,-2], "momentum":[1,1,-1], "energy":[1,2,-2]}
            or len(science["exactPairModels"])!=2
            or science["derivedPlacements"]!={"item-rate-of-change":"target-force",
                "item-vector-no-transform":"target-momentum",
                "item-scalar-transforms":"target-energy"}):
        raise ValueError("BSA381_FORCE_MOMENTUM_ENERGY_DERIVATION_CHANGED")
    conversions=[]
    for model in science["exactPairModels"]:
        before=F(model["kineticEnergyBefore"])
        after=F(model["kineticEnergyAtCommonVelocity"])
        spring=F(model["springPotentialEnergyGain"])
        internal=F(model["inelasticInternalEnergyGain"])
        if (spring<=0 or internal<=0 or before-after!=spring
            or before-after!=internal
            or model["totalMomentumBefore"] != model["totalMomentumAtMaximumCompression"]
            or model["totalMomentumBefore"] != model["totalMomentumAfterSticking"]
            or model["particleKineticEnergyBefore"] !=
               model["particleKineticEnergyUnderVelocityReversal"]):
            raise ValueError("BSA381_ENERGY_TRANSFORMS_WITH_MOMENTUM_CONSERVED_NOT_DERIVED")
        conversions.append({
            "kineticEnergyBefore":str(before),
            "kineticEnergyAfter":str(after),
            "springEnergyGain":str(spring),
            "internalEnergyGain":str(internal),
            "conservedVectorMomentum":model["totalMomentumBefore"],
        })
    return {
        "differentialNewtonModels": witnesses,
        "separateEnergyConversionModels": conversions,
        "dimensionsMLT": dimensions,
    }


def independently_prove_mechanics_models_explanation_meaning(
    *, source_pdf: Path, candidate_path: Path,
) -> dict:
    if (source_pdf.is_symlink() or candidate_path.is_symlink()
            or not source_pdf.is_file() or not candidate_path.is_file()
            or sha256(source_pdf.read_bytes()).hexdigest()!=_SOURCE_SHA
            or sha256(candidate_path.read_bytes()).hexdigest()!=_CANDIDATE_SHA):
        raise ValueError("BSA381_PINNED_ORIGINAL_SERWAY_AND_EXACT_V20_REQUIRED")
    package=json.loads(candidate_path.read_bytes())
    if len(package["activities"])!=_POSITION:
        raise ValueError("BSA381_FROZEN_EIGHTEENTH_ACTIVITY_REQUIRED")
    activity=package["activities"][_POSITION-1]
    if (activity.get("id")!=_ACTIVITY or activity.get("type")!="interactive"
            or activity.get("interactionMode")!="matching"):
        raise ValueError("BSA381_FROZEN_INTERACTIVE09_MATCHING_ACTIVITY_REQUIRED")
    surface=activity[_SURFACE]
    languages=interpret_complete_explanation(surface)
    prompt=independently_prove_mechanics_models_prompt_meaning(
        source_pdf=source_pdf,candidate_path=candidate_path)
    source_science=independently_prove_mechanics_models_explanation(
        source_pdf=source_pdf,candidate_path=candidate_path)
    models=_independent_exact_physics()
    if (any(result!=_EXPECTED for result in languages.values())
            or prompt["sourceScienceTaskId"]!=source_science["taskId"]
            or models["dimensionsMLT"]!=source_science["physics"]["dimensionsMLT"]
            or len(models["separateEnergyConversionModels"])!=
               len(source_science["physics"]["exactPairModels"])):
        raise ValueError("BSA381_EXPLANATION_MEANING_DISAGREES_WITH_SERWAY_AND_NEWTON")
    queue=plan_full_semantic_proofs(package=package,source_sha256=_SOURCE_SHA)
    hits=[t for t in queue["tasks"] if t["activityId"]==_ACTIVITY
          and t["kind"]==_KIND and t["surfacePath"]==_SURFACE]
    if (queue["taskCount"]!=429 or len(hits)!=1
            or hits[0]["surfaceSha256"]!=_digest(surface)
            or hits[0]["surfaceSha256"]!=source_science["surfaceSha256"]
            or hits[0]["activitySha256"]!=source_science["activitySha256"]
            or len({hits[0]["taskId"],prompt["taskId"],source_science["taskId"]})!=3):
        raise ValueError("BSA381_UNIQUE_SIGNED_A88_EXPLANATION_TASK_NOT_REDERIVED")
    if (sha256(source_pdf.read_bytes()).hexdigest()!=_SOURCE_SHA
            or sha256(candidate_path.read_bytes()).hexdigest()!=_CANDIDATE_SHA):
        raise ValueError("BSA381_SOURCE_OR_CANDIDATE_CHANGED_DURING_PROOF")
    return {
        "taskId":hits[0]["taskId"],"activitySha256":hits[0]["activitySha256"],
        "kind":_KIND,"surfacePath":_SURFACE,"surfaceSha256":hits[0]["surfaceSha256"],
        "sourceSha256":_SOURCE_SHA,"candidateSha256":_CANDIDATE_SHA,
        "sourceScienceTaskId":source_science["taskId"],
        "contextPromptMeaningTaskId":prompt["taskId"],
        "sourcePageIndex":source_science["sourcePageIndex"],
        "sourcePassageSha256":source_science["sourcePassageSha256"],
        "sourcePhysicsPremisesSha256":source_science["sourcePhysicsPremisesSha256"],
        "localeMeanings":languages,"derivedMeaning":_EXPECTED,
        "exactModels":models,"academicTaskAccepted":False,
        "completeAcademicProofGatesStillOpen":90,"newProviderCalls":0,
        "publicationAuthorized":False,
    }
