"""BSA424: original Serway A107 scientific contradiction and safe source hold.

This is a SOURCE-BOUND negative science check, not an LLM-generated pass.
It proves the original instructor's *equal-mass* prerequisite is missing
from the frozen EN/MS/ZH A107 explanation, and produces a counterexample.
No original source/candidate changes, new academic HMAC, or publication.
"""
from __future__ import annotations

from fractions import Fraction as F
from hashlib import sha256
from pathlib import Path
import json
import re
import unicodedata

from app_generator.validation.section91_formal_physics import (
    _SOURCE_SHA, _CANDIDATE_SHA, _digest,
)
from app_generator.validation.full_semantic_proof_queue import (
    plan_full_semantic_proofs,
)

TASK_ID="d036085bb07f86eccc232514859807ee585c9e9c77a8aaadcf668fc2f0dc65b3"
ACTIVITY="act-int-01-scalar-vs-vector-class"
SURFACE="explanation"
SURFACE_SHA="c309c70f2f696503bdefede80a4f3bc14b518a41a40ee430ecc0087acf9de480"
KIND="COMPLETE_SCIENTIFIC_MEANING"
_SOURCE_ANCHOR=(
    "consider a system of two equal-mass particles heading toward each "
    "other along a line with equal speeds"
)
_CLAIMS={
    "en":(
        "two objects moving with equal speeds in opposite directions",
        "momentum vectors point in opposite directions and cancel out"),
    "ms":(
        "dua objek yang bergerak dengan laju yang sama dalam arah bertentangan",
        "vektor momentumnya menunjuk ke arah bertentangan dan saling membatalkan"),
    "zh":("两个以相同速率反向运动的物体","动量矢量方向相反并相互抵消"),
}
_QUALIFIERS={
    "en":("equal-mass","equal mass","same mass","identical masses",
          "masses are equal","equal masses"),
    "ms":("jisim yang sama","jisim sama","sama jisim","kedua-duanya berjisim sama"),
    "zh":("质量相等","等质量","质量相同","相同质量","质量一样"),
}


def _norm(value:str)->str:
    if not isinstance(value,str):
        raise ValueError("BSA424_NONSTRING_EXPLANATION")
    return " ".join(unicodedata.normalize("NFKC",value).casefold().split())


def verify_missing_equal_mass(explanation:object)->dict:
    """Reject incomplete or already-corrected text, never silently rewrite."""
    if not isinstance(explanation,dict) or set(explanation)!=set(_CLAIMS):
        raise ValueError("BSA424_EXACT_EN_MS_ZH_REQUIRED")
    findings={}
    for lang in _CLAIMS:
        text=_norm(explanation[lang])
        if not 100<len(text)<=900:
            raise ValueError("BSA424_INVALID_EXPLANATION_LENGTH")
        if any(fragment not in text for fragment in _CLAIMS[lang]):
            raise ValueError("BSA424_NO_LONGER_SAME_CANONICAL_CANCELLATION_CLAIM")
        if any(q in text for q in _QUALIFIERS[lang]):
            raise ValueError("BSA424_EQUAL_MASS_QUALIFIER_ALREADY_PRESENT")
        findings[lang]={
            "equalOppositeSpeedClaim":True,
            "unqualifiedCancellationClaim":True,
            "equalMassPrerequisiteIncluded":False,
            "unsafeToAdmitAsExact":True,
        }
    return findings


def numerical_counterexample()->dict:
    """Equal speeds opposite directions DO NOT cancel for unequal masses."""
    m1,m2=F(1),F(2)
    v1,v2=F(3),F(-3)
    p1,p2=m1*v1,m2*v2
    e1,e2=m1*v1*v1/2,m2*v2*v2/2
    equal_mass_total=m1*v1+m1*v2
    if (abs(v1)!=abs(v2) or v1!=-v2 or m1==m2
            or p1+p2==0 or e1<=0 or e2<=0
            or equal_mass_total!=0):
        raise ValueError("BSA424_UNEQUAL_MASS_COUNTEREXAMPLE_FAILED")
    return {
        "massesKg":[str(m1),str(m2)],
        "oppositeVelocitiesMs":[str(v1),str(v2)],
        "momentaKgMs":[str(p1),str(p2)],
        "totalMomentumKgMs":str(p1+p2),
        "kineticEnergiesJ":[str(e1),str(e2)],
        "totalKineticEnergyJ":str(e1+e2),
        "equalMassControlTotalMomentumKgMs":str(equal_mass_total),
        "prerequisite":"m1=m2, |v1|=|v2| and v1=-v2 for cancellation",
    }


def original_source_a107_explanation_hold(*,source_pdf:Path,
                                           candidate_path:Path)->dict:
    if (not source_pdf.is_file() or not candidate_path.is_file()
            or source_pdf.is_symlink() or candidate_path.is_symlink()
            or sha256(source_pdf.read_bytes()).hexdigest()!=_SOURCE_SHA
            or sha256(candidate_path.read_bytes()).hexdigest()!=_CANDIDATE_SHA):
        raise ValueError("BSA424_ORIGINAL_SERWAY_SOURCE_OR_CANDIDATE_CHANGED")
    import fitz
    with fitz.open(source_pdf) as document:
        if len(document)!=3:
            raise ValueError("BSA424_UNEXPECTED_ORIGINAL_SERWAY_PAGES")
        passage=document[1].get_text("text")
    # Source PDF wraps "momen-\ntum"; join layout hyphenation before
    # verifying the original textbook's substantive scientific clause.
    dewrapped=re.sub(r"(?<=\\w)-\\s*\\n\\s*(?=\\w)","",passage)
    normalized=" ".join(dewrapped.casefold().split())
    if (_SOURCE_ANCHOR not in normalized
            or "kinetic energy is a scalar" not in normalized
            or "momentum is a vector" not in normalized):
        raise ValueError("BSA424_MISSING_ORIGINAL_EQUAL_MASS_PREMISE")
    candidate=json.loads(candidate_path.read_bytes())
    activities=candidate.get("activities")
    if not isinstance(activities,list) or len(activities)!=18:
        raise ValueError("BSA424_FROZEN_ORIGINAL_18_ACTIVITY_ROSTER_MISSING")
    matches=[x for x in activities
             if isinstance(x,dict) and x.get("id")==ACTIVITY]
    if len(matches)!=1:
        raise ValueError("BSA424_UNIQUE_ORIGINAL_ACTIVITY_MISSING")
    field=matches[0].get(SURFACE)
    if _digest(field)!=SURFACE_SHA:
        raise ValueError("BSA424_FROZEN_A107_EXPLANATION_SHA_CHANGED")
    findings=verify_missing_equal_mass(field)
    q=plan_full_semantic_proofs(package=candidate,source_sha256=_SOURCE_SHA)
    matches=[x for x in q.get("tasks",[])
             if x.get("taskId")==TASK_ID]
    if (q.get("taskCount")!=429 or len(matches)!=1
            or matches[0].get("activityId")!=ACTIVITY
            or matches[0].get("surfacePath")!=SURFACE
            or matches[0].get("surfaceSha256")!=SURFACE_SHA
            or matches[0].get("kind")!=KIND
            or matches[0].get("status")!="REVIEW_REQUIRED"):
        raise ValueError("BSA424_CANONICAL_UNSIGNED_A107_NOT_VERIFIED")
    model=numerical_counterexample()
    if (sha256(source_pdf.read_bytes()).hexdigest()!=_SOURCE_SHA
            or sha256(candidate_path.read_bytes()).hexdigest()!=_CANDIDATE_SHA):
        raise ValueError("BSA424_SOURCE_CHANGED_DURING_REVIEW")
    return {
        "status":"BSA424_A107_ORIGINAL_SOURCE_EQUAL_MASS_CONTRADICTION_HOLD",
        "canonicalUnsignedTaskId":TASK_ID,
        "activityId":ACTIVITY,"surfacePath":SURFACE,
        "surfaceSha256":SURFACE_SHA,
        "sourceSha256":_SOURCE_SHA,"candidateSha256":_CANDIDATE_SHA,
        "sourcePageIndex":1,
        "sourcePassageSha256":sha256(passage.encode("utf8")).hexdigest(),
        "sourceRequiredEqualMass":True,
        "frozenExplanationMissingEqualMass":findings,
        "independentCounterexample":model,
        "sourceCorrectionRequired":True,
        "candidateFrozenNoMutation":True,
        "academicTaskAccepted":False,
        "newAcademicAdmissions":0,
        "publicationAuthorized":False,
    }
