"""Source-bound meaning of the complete Interactive 08 selection prompt."""
from __future__ import annotations

from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path
import re

from app_generator.runtime.v3_selected_textbook_scientific_provenance import _source_activity_anchors
from app_generator.validation.full_semantic_proof_queue import SHA, plan_full_semantic_proofs
from app_generator.validation.section91_conservation_derivation_explanation_meaning_proof import _checked_impulse
from app_generator.validation.section91_conservation_derivation_explanation_proof import _derive_rate, _evolve
from app_generator.validation.section91_conservation_selection_explanation_proof import _ACTIVITY, _POSITION, _PREMISES
from app_generator.validation.section91_formal_physics import _CANDIDATE_SHA, _SOURCE_SHA, _digest, _source_axioms
from app_generator.validation.source_passages import extract_pages

_KIND = "TRILINGUAL_MEANING_EQUIVALENCE"
_SURFACE = "prompt"
_PROMPTS = {
    "en": (
        r"Two pucks, 1 and 2, interact on a (?P<surface>frictionless|rough) horizontal surface in an "
        r"(?P<system>isolated|open) system[.] Select (?P<count>ALL|ONE OF THE) statements that "
        r"(?P<validity>correctly|incorrectly) describe the forces and momentum relationships according to Newton's laws "
        r"and the principle of conservation of (?P<quantity>linear momentum|kinetic energy)[.]"
    ),
    "ms": (
        r"Dua puk, 1 dan 2, berinteraksi di atas permukaan mendatar (?P<surface>tanpa geseran|kasar) dalam suatu sistem "
        r"(?P<system>terpencil|terbuka)[.] Pilih (?P<count>SEMUA|SATU DARIPADA) pernyataan yang menerangkan dengan "
        r"(?P<validity>betul|salah) daya dan hubungan momentum mengikut hukum Newton serta prinsip pemuliharaan "
        r"(?P<quantity>momentum linear|tenaga kinetik)[.]"
    ),
    "zh": (
        r"两只冰球 1 和 2 在(?P<surface>无摩擦|粗糙)水平面上相互作用，构成一个(?P<system>孤立|开放)系统。"
        r"请选择(?P<count>所有|一条)根据牛顿定律和(?P<quantity>线动量|动能)守恒原理"
        r"(?P<validity>正确|错误)描述力和动量关系的陈述。"
    ),
}

# These are the complete activity choices. Each localized form maps
# to a proposition whose truth is derived below from the force and rate laws.
_CHOICES = {
    "item-action-reaction-sum": {
        "en": r"The mutual interaction forces between the pucks satisfy F_12 \+ F_21 = 0 at every instant[.]",
        "ms": r"Daya interaksi saling antara puk mematuhi F_12 \+ F_21 = 0 pada setiap ketika[.]",
        "zh": r"冰球之间的相互作用力在每一瞬时均满足 F_12 \+ F_21 = 0。",
    },
    "item-total-rate-zero": {
        "en": r"The time derivative of the total momentum of the two-puck system is zero, d\(p1 \+ p2\)/dt = 0[.]",
        "ms": r"Terbitan masa bagi jumlah momentum sistem dua puk adalah sifar, d\(p1 \+ p2\)/dt = 0[.]",
        "zh": r"两冰球系统总动量对时间的一阶导数为零，即 d\(p1 \+ p2\)/dt = 0。",
    },
    "item-individual-conserved": {
        "en": r"Because the system is isolated, the linear momentum of puck 1 alone remains constant throughout the interaction[.]",
        "ms": r"Kerana sistem ini terpencil, momentum linear puk 1 secara bersendirian kekal malar sepanjang interaksi[.]",
        "zh": r"由于系统是孤立的，冰球 1 单独的线动量在整个相互作用过程中保持不变。",
    },
    "item-force-is-momentum": {
        "en": r"The contact force acting on puck 1 is equivalent to the instantaneous linear momentum of puck 1[.]",
        "ms": r"Daya sentuhan yang bertindak ke atas puk 1 adalah setara dengan momentum linear seketika puk 1[.]",
        "zh": r"作用在冰球 1 上的接触力等同于冰球 1 的瞬时线动量。",
    },
}


def _interpret_prompt(prompt: object) -> dict:
    if not isinstance(prompt, dict) or prompt.keys() != _PROMPTS.keys():
        raise ValueError("BSA374_COMPLETE_CONSERVATION_SELECTION_PROMPT_LOCALES_REQUIRED")
    meanings = {}
    for locale, grammar in _PROMPTS.items():
        sentence = prompt[locale]
        match = re.fullmatch(grammar, sentence) if isinstance(sentence, str) else None
        if match is None:
            raise ValueError("BSA374_UNSUPPORTED_COMPLETE_CONSERVATION_SELECTION_PROMPT")
        meanings[locale] = {
            "puckIds": [1, 2], "interactingOnHorizontalSurface": True, "applyNewtonLaws": True,
            "frictionless": match["surface"] in {"frictionless", "tanpa geseran", "无摩擦"},
            "isolatedSystem": match["system"] in {"isolated", "terpencil", "孤立"},
            "selectAll": match["count"] in {"ALL", "SEMUA", "所有"},
            "selectTrue": match["validity"] in {"correctly", "betul", "正确"},
            "conservedQuantity": ("linearMomentum" if match["quantity"] in {"linear momentum", "momentum linear", "线动量"}
                                  else "kineticEnergy"),
        }
    return meanings


def _interpret_choices(items: list) -> dict:
    labels = {item["id"]: item["label"] for item in items}
    if len(items) != len(labels) or labels.keys() != _CHOICES.keys():
        raise ValueError("BSA374_FOUR_DISTINCT_CONSERVATION_SELECTION_CHOICES_REQUIRED")
    for item, localized in labels.items():
        grammar = _CHOICES[item]
        if (not isinstance(localized, dict) or localized.keys() != grammar.keys()
                or any(not isinstance(localized[locale], str) or re.fullmatch(pattern, localized[locale]) is None
                       for locale, pattern in grammar.items())):
            raise ValueError("BSA374_UNSUPPORTED_COMPLETE_CONSERVATION_SELECTION_CHOICE")
    return labels


def _derive_selection() -> tuple[dict, dict]:
    rates = _derive_rate()
    first, second = rates["particle1Rate"], rates["particle2Rate"]
    combined = [a + b for a, b in zip(first, second, strict=True)]
    if first != [1, 1, 0] or second != [-1, 0, 1] or combined != [0, 1, 1] or rates["systemRate"] != combined:
        raise ValueError("BSA374_INTERNAL_CANCELLATION_OR_EXTERNAL_RATE_NOT_DERIVED")

    zero = (F(0), F(0))
    masses = (F(2), F(3))
    velocities = (zero, (F(3), F(-4)))
    reversed_velocities = tuple(tuple(-v for v in velocity) for velocity in velocities)
    contact = (F(3), F(-4))
    duration = F(2, 5)
    applied = (F(5, 2), F(-5))
    isolated = _evolve(masses, velocities, contact, (zero, zero), duration)
    reversed_contact = _evolve(masses, reversed_velocities, tuple(-f for f in contact), (zero, zero), duration)
    coasting = _evolve(masses, velocities, zero, (zero, zero), duration)
    externally_forced = _evolve(masses, velocities, contact, (zero, applied), duration)
    first_change, second_change, before, after = _checked_impulse(isolated)
    reverse_first, reverse_second, reverse_before, reverse_after = _checked_impulse(reversed_contact)
    coast_first, coast_second, coast_before, coast_after = _checked_impulse(coasting)
    _, _, forced_before, forced_after = _checked_impulse(externally_forced)
    external_change = tuple(a - b for a, b in zip(forced_after, forced_before, strict=True))
    if (zero in (before, first_change, second_change) or before != after
            or reverse_before != tuple(-v for v in before) or reverse_after != reverse_before
            or reverse_first != tuple(-v for v in first_change) or reverse_second != tuple(-v for v in second_change)
            or (coast_first, coast_second) != (zero, zero) or coast_before != before or coast_after != before
            or forced_before != before or external_change == zero or external_change != tuple(f * duration for f in applied)):
        raise ValueError("BSA374_ISOLATED_EXCHANGE_OR_EXTERNAL_IMPULSE_NOT_DERIVED")

    # M, L, T exponents for m*v and its time derivative. At the first instant
    # of the isolated control, puck 1 is at rest despite its nonzero contact force.
    momentum = tuple(m + v for m, v in zip((1, 0, 0), (0, 1, -1), strict=True))
    force = (*momentum[:2], momentum[2] - 1)
    first_momentum = tuple(masses[0] * v for v in velocities[0])
    if first_momentum != zero or contact == zero:
        raise ValueError("BSA374_FORCE_AT_ZERO_MOMENTUM_CONTROL_NOT_DERIVED")
    validity = {
        "item-action-reaction-sum": first[0] == -second[0],
        "item-total-rate-zero": combined[0] == 0 and before == after,
        "item-individual-conserved": first_change == reverse_first == zero,
        "item-force-is-momentum": momentum == force and contact == first_momentum,
    }
    return validity, {
        "vectorRateCoefficients": rates, "isolatedInteraction": isolated, "reversedContactControl": reversed_contact,
        "zeroContactControl": coasting, "externalForceCountermodel": externally_forced,
        "momentumDimensionsMLT": list(momentum), "forceDimensionsMLT": list(force),
        "initialPuck1Momentum": list(map(str, first_momentum)),
    }


def independently_prove_conservation_selection_prompt_meaning(*, source_pdf: Path, candidate_path: Path) -> dict:
    if any(path.is_symlink() or not path.is_file() for path in (source_pdf, candidate_path)):
        raise ValueError("BSA374_SOURCE_BINDING_MISMATCH_EXACT_V20_REQUIRED")
    raw = candidate_path.read_bytes()
    if sha256(raw).hexdigest() != _CANDIDATE_SHA or sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA:
        raise ValueError("BSA374_SOURCE_BINDING_MISMATCH_EXACT_V20_REQUIRED")
    package = json.loads(raw)
    activities = package["activities"]
    if len(activities) != 18:
        raise ValueError("BSA374_FROZEN_SEVENTEENTH_ACTIVITY_REQUIRED")
    activity = activities[_POSITION - 1]
    if (activity["id"], activity["type"], activity.get("interactionMode")) != (_ACTIVITY, "interactive", "selection"):
        raise ValueError("BSA374_FROZEN_SEVENTEENTH_ACTIVITY_REQUIRED")

    prompt = activity[_SURFACE]
    meanings = _interpret_prompt(prompt)
    interaction = activity["interaction"]
    labels = _interpret_choices(interaction["items"])
    axioms = _source_axioms(source_pdf, _SOURCE_SHA)
    if any(axioms.get(premise, 0) < count for premise, count in _PREMISES.items()):
        raise ValueError("BSA374_ORIGINAL_CONSERVATION_PREMISES_MISSING")
    anchor, = _source_activity_anchors(pages=extract_pages(source_pdf), activities=[activity])
    if (anchor.get("activityId") != _ACTIVITY or anchor.get("uniquePagePassageLocated") is not True
            or type(anchor.get("physicalPage")) is not int or not 1 <= anchor["physicalPage"] <= 3
            or not SHA.fullmatch(str(anchor.get("passageSha256")))):
        raise ValueError("BSA374_ORIGINAL_SOURCE_ANCHOR_MISSING")

    validity, models = _derive_selection()
    derived = {
        "puckIds": [1, 2], "interactingOnHorizontalSurface": True, "applyNewtonLaws": True,
        "frictionless": True, "isolatedSystem": True, "selectAll": True, "selectTrue": True,
        "conservedQuantity": "linearMomentum",
    }
    if any(meaning != derived for meaning in meanings.values()):
        raise ValueError("BSA374_PROMPT_MEANING_DISAGREES_WITH_SERWAY_CONSERVATION_SELECTION")
    selected = interaction.get("correctSelections")
    valid = sorted(item for item, is_valid in validity.items() if is_valid)
    if not isinstance(selected, list) or any(not isinstance(item, str) for item in selected) or sorted(selected) != valid:
        raise ValueError("BSA374_FROZEN_SELECTION_DISAGREES_WITH_NEWTON_LAWS")

    queue = plan_full_semantic_proofs(package=package, source_sha256=_SOURCE_SHA)
    hits = [row for row in queue["tasks"] if row["activityId"] == _ACTIVITY
            and row["kind"] == _KIND and row["surfacePath"] == _SURFACE]
    if queue["taskCount"] != 429 or len(hits) != 1 or hits[0]["surfaceSha256"] != _digest(prompt):
        raise ValueError("BSA374_CANONICAL_CONSERVATION_SELECTION_PROMPT_TASK_NOT_REDERIVED")
    if (sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA
            or sha256(candidate_path.read_bytes()).hexdigest() != _CANDIDATE_SHA):
        raise ValueError("BSA374_SOURCE_BINDING_MISMATCH_SOURCE_OR_CANDIDATE_CHANGED_DURING_PROOF")

    proof = {
        **hits[0], "sourceSha256": _SOURCE_SHA, "candidateSha256": _CANDIDATE_SHA,
        "sourcePageIndex": anchor["physicalPage"], "sourcePassageSha256": anchor["passageSha256"],
        "sourcePhysicsPremisesSha256": _digest({key: axioms[key] for key in _PREMISES}),
        "localeMeanings": meanings, "derivedMeaning": derived, "choiceLabelsSha256": _digest(labels),
        "derivedSelectionValidity": validity, "derivedSelections": valid, "exactModels": models,
        "academicTaskAccepted": False, "completeAcademicProofGatesStillOpen": 90,
        "newProviderCalls": 0, "publicationAuthorized": False,
    }
    return {**proof, "witnessSha256": _digest(proof)}
