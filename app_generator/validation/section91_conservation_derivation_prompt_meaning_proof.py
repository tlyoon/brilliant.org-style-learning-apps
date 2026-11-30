"""Source-bound meaning of the full Interactive 05 ordering prompt."""
from __future__ import annotations

from fractions import Fraction as F
from graphlib import TopologicalSorter
from hashlib import sha256
import json
from pathlib import Path
import re

from app_generator.validation.full_semantic_proof_queue import plan_full_semantic_proofs
from app_generator.validation.section91_conservation_derivation_explanation_proof import (
    _ACTIVITY,
    _POSITION,
    _evolve,
    independently_prove_conservation_derivation_explanation,
)
from app_generator.validation.section91_formal_physics import _CANDIDATE_SHA, _SOURCE_SHA, _digest

_KIND = "TRILINGUAL_MEANING_EQUIVALENCE"
_SURFACE = "prompt"
# The frozen labels define the four steps referenced by the prompt.
_STEP_LABELS_SHA = "c4d2dd92e2b35bea4c8535ce812d418223190ba0f4809d750e32a52664eac8a9"
_PROMPTS = {
    "en": (
        r"Arrange the theoretical derivation steps in (?P<order>logical|reverse) order to show how Newton's "
        r"(?P<first>third|second) law and (?P<second>second|third) law lead to "
        r"(?P<quantity>momentum|kinetic energy) conservation for an (?P<system>isolated|open) "
        r"(?P<count>two|three)-particle system[.]"
    ),
    "ms": (
        r"Susun langkah penerbitan teori mengikut urutan (?P<order>logik|terbalik) untuk menunjukkan "
        r"bagaimana hukum (?P<first>ketiga|kedua) dan hukum (?P<second>kedua|ketiga) Newton membawa kepada "
        r"pemuliharaan (?P<quantity>momentum|tenaga kinetik) bagi sistem (?P<count>dua|tiga) zarah "
        r"(?P<system>terpencil|terbuka)[.]"
    ),
    "zh": (
        r"按(?P<order>逻辑|倒序)顺序排列理论推导步骤，展示牛顿第(?P<first>三|二)定律和"
        r"第(?P<second>二|三)定律如何导出(?P<system>孤立|开放)(?P<count>双|三)粒子系统的"
        r"(?P<quantity>动量|动能)守恒。"
    ),
}


def _interpret_prompt(prompt: object) -> dict:
    if not isinstance(prompt, dict) or prompt.keys() != _PROMPTS.keys():
        raise ValueError("BSA367_COMPLETE_DERIVATION_PROMPT_LOCALES_REQUIRED")
    meanings = {}
    for locale, grammar in _PROMPTS.items():
        sentence = prompt[locale]
        match = re.fullmatch(grammar, sentence) if isinstance(sentence, str) else None
        if match is None:
            raise ValueError("BSA367_UNSUPPORTED_COMPLETE_DERIVATION_PROMPT")
        meanings[locale] = {
            "logicalDerivationOrdering": match["order"] in {"logical", "logik", "逻辑"},
            "newtonLaws": [3 if match[key] in {"third", "ketiga", "三"} else 2 for key in ("first", "second")],
            "conservedQuantity": "linearMomentum" if match["quantity"] in {"momentum", "动量"} else "kineticEnergy",
            "isolatedSystem": match["system"] in {"isolated", "terpencil", "孤立"},
            "particleCount": 2 if match["count"] in {"two", "dua", "双"} else 3,
        }
    return meanings


def _derive_order(interaction: dict) -> list[str]:
    # Use the mutual-force cancellation as the input to the second-law
    # substitution. At constant mass, the resulting sum is d(p1+p2)/dt.
    dependencies = {
        "step-system-constancy": {"step-sum-derivative"},
        "step-sum-derivative": {"step-second-law"},
        "step-second-law": {"step-third-law"},
        "step-third-law": set(),
    }
    order = list(TopologicalSorter(dependencies).static_order())
    items = interaction["items"]
    labels = {item["id"]: item["label"] for item in items}
    if len(items) != len(order) or labels.keys() != dependencies.keys() or _digest(labels) != _STEP_LABELS_SHA:
        raise ValueError("BSA367_DERIVATION_STEP_CONTEXT_CHANGED")
    if interaction.get("correctOrder") != order:
        raise ValueError("BSA367_DERIVATION_ORDER_DISAGREES_WITH_DEPENDENCIES")
    return order


def _system_change(model: dict) -> tuple[F, ...]:
    return tuple(F(end) - F(start) for start, end in zip(
        model["systemMomentumBefore"], model["systemMomentumAfter"], strict=True,
    ))


def _derive_meaning(physics: dict) -> tuple[dict, dict]:
    rate = physics["generalVectorRate"]
    isolated = physics["isolatedModels"]
    external = physics["externalForceCountermodel"]
    # A second pair of external forces acts on the same two bodies as in the
    # first isolated case. Their nonzero individual impulses sum to zero.
    first = isolated[0]
    applied = (F(2), F(-1))
    balanced = _evolve(
        tuple(map(F, first["masses"])),
        tuple(tuple(map(F, velocity)) for velocity in first["initialVelocities"]),
        tuple(map(F, first["mutualForceOnParticle1"])),
        (applied, tuple(-value for value in applied)),
        F(first["duration"]),
    )
    zero = (F(0), F(0))
    if (rate["particle1Rate"] != [1, 1, 0] or rate["particle2Rate"] != [-1, 0, 1]
            or rate["systemRate"] != [0, 1, 1]
            or len(isolated) != 2
            or any(_system_change(model) != zero or tuple(map(F, model["systemMomentumBefore"])) == zero
                   or ["0", "0"] in model["particleMomentumChanges"] for model in isolated)
            or _system_change(external) != (F(1), F(-1, 2))
            or _system_change(balanced) != zero
            or balanced["particleMomentumChanges"] == first["particleMomentumChanges"]):
        raise ValueError("BSA367_DERIVATION_SCOPE_NOT_ESTABLISHED")
    meaning = {
        "logicalDerivationOrdering": True, "newtonLaws": [3, 2], "conservedQuantity": "linearMomentum",
        "isolatedSystem": True, "particleCount": 2,
    }
    return meaning, {
        "generalVectorRate": rate, "isolatedModels": isolated,
        "externalForceCountermodel": external, "balancedExternalForcesControl": balanced,
    }


def independently_prove_conservation_derivation_prompt_meaning(*, source_pdf: Path, candidate_path: Path) -> dict:
    if candidate_path.is_symlink() or not candidate_path.is_file():
        raise ValueError("BSA367_SOURCE_BINDING_MISMATCH_EXACT_V20_REQUIRED")
    raw = candidate_path.read_bytes()
    if sha256(raw).hexdigest() != _CANDIDATE_SHA:
        raise ValueError("BSA367_SOURCE_BINDING_MISMATCH_EXACT_V20_REQUIRED")
    package = json.loads(raw)
    activities = package["activities"]
    if len(activities) != 18:
        raise ValueError("BSA367_FROZEN_FOURTEENTH_ACTIVITY_REQUIRED")
    activity = activities[_POSITION - 1]
    if (activity["id"], activity["type"], activity.get("interactionMode")) != (_ACTIVITY, "interactive", "ordering"):
        raise ValueError("BSA367_FROZEN_FOURTEENTH_ACTIVITY_REQUIRED")
    prompt = activity[_SURFACE]
    meanings = _interpret_prompt(prompt)
    order = _derive_order(activity["interaction"])
    source = independently_prove_conservation_derivation_explanation(source_pdf=source_pdf, candidate_path=candidate_path)
    derived, models = _derive_meaning(source["physics"])
    if any(meaning != derived for meaning in meanings.values()):
        raise ValueError("BSA367_PROMPT_MEANING_DISAGREES_WITH_SERWAY_DERIVATION")
    queue = plan_full_semantic_proofs(package=package, source_sha256=_SOURCE_SHA)
    hits = [row for row in queue["tasks"] if row["activityId"] == _ACTIVITY
            and row["kind"] == _KIND and row["surfacePath"] == _SURFACE]
    if (queue["taskCount"] != 429 or len(hits) != 1 or hits[0]["surfaceSha256"] != _digest(prompt)
            or hits[0]["activitySha256"] != source["activitySha256"] or hits[0]["taskId"] == source["taskId"]):
        raise ValueError("BSA367_CANONICAL_DERIVATION_PROMPT_TASK_NOT_REDERIVED")
    if (sha256(candidate_path.read_bytes()).hexdigest() != _CANDIDATE_SHA
            or sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA):
        raise ValueError("BSA367_SOURCE_BINDING_MISMATCH_SOURCE_OR_CANDIDATE_CHANGED_DURING_PROOF")

    task = hits[0]
    proof = {
        "taskId": task["taskId"], "activitySha256": task["activitySha256"], "surfaceSha256": task["surfaceSha256"],
        "kind": _KIND, "surfacePath": _SURFACE, "sourceSha256": _SOURCE_SHA, "candidateSha256": _CANDIDATE_SHA,
        "sourcePageIndex": source["sourcePageIndex"], "sourcePassageSha256": source["sourcePassageSha256"],
        "sourcePhysicsPremisesSha256": source["sourcePhysicsPremisesSha256"],
        "localeMeanings": meanings, "derivedMeaning": derived, "derivedStepOrder": order,
        "stepLabelsSha256": _STEP_LABELS_SHA, "exactModels": models,
        "academicTaskAccepted": False, "completeAcademicProofGatesStillOpen": 90,
        "newProviderCalls": 0, "publicationAuthorized": False,
    }
    return {**proof, "witnessSha256": _digest(proof)}
