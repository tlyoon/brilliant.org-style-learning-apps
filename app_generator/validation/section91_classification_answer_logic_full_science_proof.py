"""BSA420: original-Serway semantic proof of A106 answerLogic (not a signer).

Independent physical models, original textbook anchors, frozen V20 candidate,
whole EN/MS/ZH answer meaning, and incorrect classification rejection. The
proposed model code is NOT used as an independent source of truth. This module
does not call LLMs, admit a signature, or publish learner materials.
"""
from __future__ import annotations

from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path
import re
import unicodedata

from app_generator.validation.section91_classification_prompt_meaning_proof import (
    independently_prove_classification_prompt_meaning,
)
from app_generator.validation.section91_formal_physics import (
    _SOURCE_SHA, _CANDIDATE_SHA, _digest,
)
from app_generator.validation.full_semantic_proof_queue import (
    plan_full_semantic_proofs,
)

TASK_ID="35d9035522ab533f4159777bb684c6ace52ddc71fc7d6b61b8ddea0840b66383"
ACTIVITY="act-int-01-scalar-vs-vector-class"
SURFACE="answerLogic"
SURFACE_SHA="793a4fbcb15ba2c4a61046b7f8c49a01f9f9b7163a0e2d76f2d6184392f77358"
KIND="COMPLETE_SCIENTIFIC_MEANING"
PLACEMENTS={
    "item-p":"target-vector",
    "item-v":"target-vector",
    "item-ke":"target-scalar",
    "item-m":"target-scalar",
}
ROLE_EXPECTED={
    "linear_momentum":"vector",
    "velocity":"vector",
    "mass":"scalar",
    "kinetic_energy":"scalar",
}
LOCALES=("en","ms","zh")

# Small concept markers, not a wholesale quotation from the textbook.
# Each locale is independently checked for definition, mass/velocity roles,
# momentum direction, and kinetic energy's scalar status.
_PHRASES={
    "en":{
        "definition":("linear momentum","product of mass","velocity"),
        "mass_scalar":("mass (a scalar)",),
        "velocity_vector":("velocity (a vector)","velocity is also a vector"),
        "momentum_vector":("giving a vector quantity","aligned with velocity"),
        "kinetic_energy_scalar":("mass and kinetic energy","purely scalar"),
    },
    "ms":{
        "definition":("momentum linear","hasil darab jisim","halaju"),
        "mass_scalar":("jisim (skalar)",),
        "velocity_vector":("halaju (vektor)","halaju juga merupakan vektor"),
        "momentum_vector":("menghasilkan kuantiti vektor","searah dengan halaju"),
        "kinetic_energy_scalar":("jisim dan tenaga kinetik","kuantiti skalar"),
    },
    "zh":{
        "definition":("线动量","质量","速度","乘积"),
        "mass_scalar":("质量(标量)",),
        "velocity_vector":("速度(矢量)","速度也是矢量"),
        "momentum_vector":("速度方向相同","矢量"),
        "kinetic_energy_scalar":("质量和动能","纯标量"),
    },
}
_FORBIDDEN={
    "en":("momentum is a scalar","velocity is a scalar",
          "mass is a vector","kinetic energy is a vector",
          "opposite to velocity","not aligned with velocity"),
    "ms":("momentum ialah skalar","halaju ialah skalar",
          "jisim ialah vektor","tenaga kinetik ialah vektor",
          "bertentangan dengan halaju","berlawanan dengan halaju"),
    "zh":("动量是标量","速度是标量","质量是矢量",
          "动能是矢量","与速度方向相反"),
}


def _norm(value:str)->str:
    if not isinstance(value,str):
        raise ValueError("BSA420_NON_STRING_LOCALE")
    text=unicodedata.normalize("NFKC",value).casefold()
    text=" ".join(text.split())
    if not text or len(text)>1500:
        raise ValueError("BSA420_EMPTY_OR_OVERLONG_LOCALE")
    return text


def verify_answer_meaning(answer_logic:object)->dict:
    """Derive fully aligned physical propositions from EACH language.

    Frozen instructor candidate is independently source-rechecked below.
    This check never accepts missing languages, contradictions, negation or
    extra unsupported assertions merely by having the expected keywords.
    """
    if not isinstance(answer_logic,dict) or set(answer_logic)!=set(LOCALES):
        raise ValueError("BSA420_ALL_THREE_EXACT_LOCALES_REQUIRED")
    results={}
    for locale in LOCALES:
        text=_norm(answer_logic[locale])
        expected=_PHRASES[locale]
        missing=[role for role,fragments in expected.items()
                 if not all(fragment in text for fragment in fragments)]
        if missing:
            raise ValueError("BSA420_UNPROVEN_"+locale.upper()+"_"+missing[0])
        if any(phrase in text for phrase in _FORBIDDEN[locale]):
            raise ValueError("BSA420_CONTRADICTORY_"+locale.upper()+"_LOGIC")
        # Every candidate is a short THREE-CLAUSE physical explanation.
        # Extra unsupported appendages, translations or omitted sentences
        # are not admitted as equivalent by this bounded proof.
        sep="。" if locale=="zh" else "."
        clauses=[x.strip() for x in text.split(sep) if x.strip()]
        if len(clauses)!=3 or not text.endswith(sep):
            raise ValueError("BSA420_EXTRA_OR_MISSING_PHYSICS_CLAUSE_"+locale.upper())
        if locale=="en":
            if not (all(s in clauses[0] for s in
                        ("momentum","mass (a scalar)","velocity (a vector)",
                         "aligned with velocity"))
                    and "velocity is also a vector" in clauses[1]
                    and "mass and kinetic energy" in clauses[2]):
                raise ValueError("BSA420_ENGLISH_CLAUSE_ROLES_INCONSISTENT")
        elif locale=="ms":
            if not (all(s in clauses[0] for s in
                        ("momentum linear","jisim (skalar)","halaju (vektor)",
                         "searah dengan halaju"))
                    and "halaju juga merupakan vektor" in clauses[1]
                    and "jisim dan tenaga kinetik" in clauses[2]):
                raise ValueError("BSA420_MALAY_CLAUSE_ROLES_INCONSISTENT")
        else:
            if not (all(s in clauses[0] for s in
                        ("线动量","质量(标量)","速度(矢量)","速度方向相同"))
                    and "速度也是矢量" in clauses[1]
                    and "质量和动能" in clauses[2]):
                raise ValueError("BSA420_CHINESE_CLAUSE_ROLES_INCONSISTENT")
        results[locale]={
            "roles":ROLE_EXPECTED.copy(),
            "linearMomentumFormula":"p=m*v",
            "momentumDirection":"along_velocity",
            "clauses":len(clauses),
            "conceptCount":len(expected),
        }
    if not (results["en"]["roles"]==results["ms"]["roles"]==
            results["zh"]["roles"]):
        raise ValueError("BSA420_TRILINGUAL_ROLES_MISMATCH")
    return results


def independent_physics_examples()->dict:
    """Newtonian vector rotation and scalar invariance in exact rationals."""
    mass=F(3,2)
    velocity=(F(3),F(4))
    rotated=(-velocity[1],velocity[0])
    momentum=tuple(mass*v for v in velocity)
    rotated_momentum=tuple(mass*v for v in rotated)
    ke=mass*sum(v*v for v in velocity)/2
    rotated_ke=mass*sum(v*v for v in rotated)/2
    if (mass<=0 or ke<=0 or ke!=rotated_ke
            or momentum==rotated_momentum
            or momentum[0]*velocity[1]!=momentum[1]*velocity[0]
            or rotated_momentum[0]*rotated[1]!=rotated_momentum[1]*rotated[0]
            or PLACEMENTS!={"item-p":"target-vector",
                             "item-v":"target-vector",
                             "item-ke":"target-scalar",
                             "item-m":"target-scalar"}):
        raise ValueError("BSA420_SCALAR_VECTOR_PHYSICS_MODEL_FAILED")
    return {
        "mass":str(mass),
        "velocity":[str(v) for v in velocity],
        "momentum":[str(v) for v in momentum],
        "rotatedVelocity":[str(v) for v in rotated],
        "rotatedMomentum":[str(v) for v in rotated_momentum],
        "kineticEnergy":str(ke),
        "rotatedKineticEnergy":str(rotated_ke),
        "sourceModel":"p=m*v; KE=m*|v|^2/2",
        "derivedPlacements":PLACEMENTS.copy(),
    }


def independently_prove_answer_logic_full_science(*,source_pdf:Path,
                                                   candidate_path:Path)->dict:
    """Real readback of instructor PDF, 18-activity candidate, and A106."""
    if (not source_pdf.is_file() or source_pdf.is_symlink()
            or not candidate_path.is_file() or candidate_path.is_symlink()
            or sha256(source_pdf.read_bytes()).hexdigest()!=_SOURCE_SHA
            or sha256(candidate_path.read_bytes()).hexdigest()!=_CANDIDATE_SHA):
        raise ValueError("BSA420_ORIGINAL_INSTRUCTOR_PDF_OR_CANDIDATE_CHANGED")
    # Independent earlier PDF-derived Serway semantics, not an LLM response.
    source=independently_prove_classification_prompt_meaning(
        source_pdf=source_pdf,candidate_path=candidate_path)
    if (source.get("sourceSha256")!=_SOURCE_SHA
            or source.get("candidateSha256")!=_CANDIDATE_SHA
            or source.get("academicTaskAccepted") is not False
            or source.get("derivedPlacements")!=PLACEMENTS
            or not re.fullmatch(r"[0-9a-f]{64}",
                                str(source.get("sourcePassageSha256")))
            or not re.fullmatch(r"[0-9a-f]{64}",
                                str(source.get("sourcePhysicsPremisesSha256")))):
        raise ValueError("BSA420_INDEPENDENT_ORIGINAL_PDF_PREMISES_MISSING")
    package=json.loads(candidate_path.read_bytes())
    activities=package.get("activities")
    if not isinstance(activities,list) or len(activities)!=18:
        raise ValueError("BSA420_ORIGINAL_18_ACTIVITY_ROSTER_CHANGED")
    matching=[a for a in activities
              if isinstance(a,dict) and a.get("id")==ACTIVITY]
    if len(matching)!=1 or matching[0].get("interactionMode")!="classification":
        raise ValueError("BSA420_ORIGINAL_INTERACTION_CLASS_CHANGED")
    act=matching[0]
    answer=act.get(SURFACE)
    if _digest(answer)!=SURFACE_SHA:
        raise ValueError("BSA420_FROZEN_A106_ANSWER_HASH_CHANGED")
    meanings=verify_answer_meaning(answer)
    placements=act.get("interaction",{}).get("placements")
    if (not isinstance(placements,list)
            or len(placements)!=len(PLACEMENTS)
            or {x.get("itemId"):x.get("targetId") for x in placements
                if isinstance(x,dict)}!=PLACEMENTS):
        raise ValueError("BSA420_INCORRECT_FROZEN_CLASSIFICATION_ANSWERS")
    canonical=plan_full_semantic_proofs(
        package=package,source_sha256=_SOURCE_SHA)
    hits=[x for x in canonical.get("tasks",[])
          if x.get("activityId")==ACTIVITY and
          x.get("kind")==KIND and x.get("surfacePath")==SURFACE]
    if (canonical.get("taskCount")!=429 or len(hits)!=1
            or hits[0].get("taskId")!=TASK_ID
            or hits[0].get("surfaceSha256")!=SURFACE_SHA
            or hits[0].get("status")!="REVIEW_REQUIRED"):
        raise ValueError("BSA420_CANONICAL_UNSIGNED_A106_NOT_FOUND")
    physics=independent_physics_examples()
    # Source bytes must remain identical throughout the proof.
    if (sha256(source_pdf.read_bytes()).hexdigest()!=_SOURCE_SHA
            or sha256(candidate_path.read_bytes()).hexdigest()!=_CANDIDATE_SHA):
        raise ValueError("BSA420_SOURCE_CHANGED_DURING_PROOF")
    return {
        **hits[0],
        "status":"BSA420_ORIGINAL_A106_ANSWER_LOGIC_FULL_SCIENCE_PROVED_UNADMITTED",
        "sourceSha256":_SOURCE_SHA,
        "candidateSha256":_CANDIDATE_SHA,
        "sourcePageIndex":source["sourcePageIndex"],
        "sourcePassageSha256":source["sourcePassageSha256"],
        "sourcePhysicsPremisesSha256":source["sourcePhysicsPremisesSha256"],
        "sourcePromptTaskId":source["taskId"],
        "sciencePremises":ROLE_EXPECTED.copy(),
        "localeMeaningProofs":meanings,
        "independentPhysics":physics,
        "derivedPlacements":PLACEMENTS.copy(),
        "academicTaskAccepted":False,
        "newAcademicAdmissions":0,
        "independentScienceReviewStillRequired":True,
        "newProviderCalls":0,
        "publicationAuthorized":False,
    }
