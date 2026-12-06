"""BSA412: source-bound full science of the FIRST classification accessibility text.

Candidate for the *unsigned* original Serway A105 task. The prior A104 is
not replaced or copied. Classification of momentum/velocity as vectors and
mass/kinetic energy as scalars is re-derived with exact rational models.
Learner source and original PDF are read only; proof never signs a receipt.
"""
from __future__ import annotations

from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path
import re

from app_generator.validation.full_semantic_proof_queue import (
    plan_full_semantic_proofs,SHA,
)
from app_generator.validation.section91_formal_physics import (
    _SOURCE_SHA,_CANDIDATE_SHA,_digest,
)
from app_generator.validation.section91_classification_prompt_meaning_proof import (
    independently_prove_classification_prompt_meaning,
    _classify,
    _ACTIVITY,
    _POSITION,
)

_SURFACE="accessibilityText"
_KIND="COMPLETE_SCIENTIFIC_MEANING"
_TASK_ID="c6b4d5ec8ae6a93561682cd446a831539e07881c166e2ac002f49beca56b4a63"
_EXPECTED_PLACEMENTS={
    "item-p":"target-vector",
    "item-v":"target-vector",
    "item-ke":"target-scalar",
    "item-m":"target-scalar",
}
_TEMPLATES={
    "en": (
      r"A classification activity where (?P<number>four) quantities—"
      r"(?P<momentum>linear momentum), (?P<velocity>velocity), "
      r"(?P<energy>kinetic energy), and (?P<mass>mass)—must be sorted "
      r"into (?P<categoryCount>two) categories: "
      r"(?P<vector>Vector quantity) or (?P<scalar>Scalar quantity)\."
    ),
    "ms": (
      r"Aktiviti pengelasan di mana (?P<number>empat) kuantiti—"
      r"(?P<momentum>momentum linear), (?P<velocity>halaju), "
      r"(?P<energy>tenaga kinetik), dan (?P<mass>jisim)—mesti disusun "
      r"ke dalam (?P<categoryCount>dua) kategori: "
      r"(?P<vector>Kuantiti vektor) atau (?P<scalar>Kuantiti skalar)\."
    ),
    "zh": (
      r"一个分类活动，需将(?P<momentum>线动量)、(?P<velocity>速度)、"
      r"(?P<energy>动能)和(?P<mass>质量)这(?P<number>四)个物理量"
      r"归入(?P<categoryCount>两)类：(?P<vector>矢量)或(?P<scalar>标量)。"
    ),
}
_LABELS={
  "momentum":"item-p","velocity":"item-v",
  "energy":"item-ke","mass":"item-m",
}


def parse_accessibility_classification(accessibility: object) -> dict:
    """Read all semantic clauses independently, not from the stored answers."""
    if not isinstance(accessibility,dict) or set(accessibility)!=set(_TEMPLATES):
        raise ValueError("BSA412_ORIGINAL_TRILINGUAL_ACCESSIBILITY_REQUIRED")
    parsed={}
    for lang, pattern in _TEMPLATES.items():
        text=accessibility.get(lang)
        match=re.fullmatch(pattern,text) if isinstance(text,str) else None
        if match is None or any(not x for x in match.groupdict().values()):
            raise ValueError("BSA412_UNSUPPORTED_ACCESSIBILITY_CLAUSE_OR_LOCALE")
        parsed[lang]=match.groupdict()
    if any(set(clauses)!=set(parsed["en"]) for clauses in parsed.values()):
        raise ValueError("BSA412_DIFFERENT_ACCESSIBILITY_LOGICAL_ROLES")
    return parsed


def _independent_models()->dict:
    oblique,_w1=_classify(F(3,2),(F(3),F(4)))
    reversed_axis,_w2=_classify(F(5,3),(F(0),F(-7,2)))
    if oblique !=_EXPECTED_PLACEMENTS or reversed_axis!=_EXPECTED_PLACEMENTS:
        raise ValueError("BSA412_NEWTONIAN_SCALAR_VECTOR_INFERENCE_FAILED")
    # A genuine vector changes with direction; m and 1/2 mv^2 stay scalar.
    p1=(F(3,2)*F(3),F(3,2)*F(4))
    p2=(F(3,2)*F(-4),F(3,2)*F(3))
    ke1=F(3,2)*(F(3)**2+F(4)**2)/2
    ke2=F(3,2)*(F(-4)**2+F(3)**2)/2
    if p1==p2 or p1==(F(0),F(0)) or ke1!=ke2 or ke1<=0:
        raise ValueError("BSA412_VECTOR_ROTATION_SCALAR_INVARIANCE_NOT_PROVED")
    return {"placements":oblique,
            "oblique":_w1,"nonAxial":_w2,
            "rotatedMomentum":[str(x) for x in p2],
            "initialMomentum":[str(x) for x in p1],
            "initialAndRotatedKineticEnergy":[str(ke1),str(ke2)]}


def independently_prove_classification_accessibility_full_science(
        *,source_pdf:Path,candidate_path:Path)->dict:
    if (not source_pdf.is_file() or not candidate_path.is_file()
            or source_pdf.is_symlink() or candidate_path.is_symlink()
            or sha256(source_pdf.read_bytes()).hexdigest()!=_SOURCE_SHA
            or sha256(candidate_path.read_bytes()).hexdigest()!=_CANDIDATE_SHA):
        raise ValueError("BSA412_ORIGINAL_SOURCE_OR_V20_CANDIDATE_CHANGED")
    # BSA354's original instructor PDF anchor and independent prompt-model
    # physics are explicitly re-executed rather than copied from a receipt.
    original=independently_prove_classification_prompt_meaning(
        source_pdf=source_pdf,candidate_path=candidate_path)
    package=json.loads(candidate_path.read_bytes())
    activities=package["activities"]
    if len(activities)!=18:
        raise ValueError("BSA412_FROZEN_18_ACTIVITY_ROSTER_REQUIRED")
    activity=activities[_POSITION-1]
    if (activity.get("id")!=_ACTIVITY
            or activity.get("interactionMode")!="classification"):
        raise ValueError("BSA412_WRONG_ORIGINAL_CLASSIFICATION_ACTIVITY")
    accessibility=activity[_SURFACE]
    semantics=parse_accessibility_classification(accessibility)
    models=_independent_models()
    if (original.get("derivedPlacements")!=models["placements"]
            or original.get("sourceSha256")!=_SOURCE_SHA
            or original.get("candidateSha256")!=_CANDIDATE_SHA
            or original.get("academicTaskAccepted") is not False
            or not SHA.fullmatch(str(original.get("sourcePassageSha256")))
            or not SHA.fullmatch(str(original.get("sourcePhysicsPremisesSha256")))):
        raise ValueError("BSA412_ORIGINAL_NEWTONIAN_SOURCE_PROOF_NOT_VERIFIED")
    items=activity["interaction"]["items"]
    targets=activity["interaction"]["targets"]
    by_item={item["id"]:item for item in items}
    by_target={target["id"]:target for target in targets}
    if (set(by_item)!=set(_EXPECTED_PLACEMENTS)
            or set(by_target)!=set(_EXPECTED_PLACEMENTS.values())):
        raise ValueError("BSA412_ORIGINAL_ACCESSIBILITY_CLASS_ROSTER_CHANGED")
    for locale,clauses in semantics.items():
        for name,item_id in _LABELS.items():
            label=by_item[item_id]["label"].get(locale)
            if not isinstance(label,str) or label.casefold()!=clauses[name].casefold():
                raise ValueError("BSA412_ACCESSIBILITY_ITEM_LABEL_MISMATCH")
        if (not by_target["target-vector"]["label"][locale].casefold().startswith(
                      clauses["vector"].casefold())
                or not by_target["target-scalar"]["label"][locale].casefold().startswith(
                      clauses["scalar"].casefold())):
            raise ValueError("BSA412_ACCESSIBILITY_CLASS_LABEL_MISMATCH")
    queue=plan_full_semantic_proofs(package=package,source_sha256=_SOURCE_SHA)
    hits=[t for t in queue["tasks"] if
          t["activityId"]==_ACTIVITY and t["kind"]==_KIND
          and t["surfacePath"]==_SURFACE]
    if (queue["taskCount"]!=429 or len(hits)!=1
            or hits[0]["taskId"]!=_TASK_ID
            or hits[0]["surfaceSha256"]!=_digest(accessibility)
            or hits[0]["status"]!="REVIEW_REQUIRED"):
        raise ValueError("BSA412_CANONICAL_UNSIGNED_ACCESSIBILITY_SCIENCE_REQUIRED")
    if (sha256(source_pdf.read_bytes()).hexdigest()!=_SOURCE_SHA
            or sha256(candidate_path.read_bytes()).hexdigest()!=_CANDIDATE_SHA):
        raise ValueError("BSA412_SOURCE_CHANGED_DURING_SCIENCE_PROOF")
    return {
        **hits[0],
        "status":"BSA412_ORIGINAL_ACCESSIBILITY_FULL_SCIENCE_PROVED_UNADMITTED",
        "sourceSha256":_SOURCE_SHA,
        "candidateSha256":_CANDIDATE_SHA,
        "sourcePageIndex":original["sourcePageIndex"],
        "sourcePassageSha256":original["sourcePassageSha256"],
        "sourcePhysicsPremisesSha256":original["sourcePhysicsPremisesSha256"],
        "promptSourceProofId":original["taskId"],
        "localeMeaningRoles":{locale:sorted(x) for locale,x in semantics.items()},
        "independentPhysics":models,
        "derivedPlacements":_EXPECTED_PLACEMENTS,
        "academicTaskAccepted":False,
        "newAcademicAdmissions":0,
        "newProviderCalls":0,
        "publicationAuthorized":False,
    }
