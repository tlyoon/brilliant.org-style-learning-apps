"""Source-bound interpretation of the complete MCQ08 question."""
from __future__ import annotations

from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path
import re

from app_generator.validation.full_semantic_proof_queue import SHA, plan_full_semantic_proofs
from app_generator.validation.section91_conservation_derivation_explanation_proof import _derive_rate, _evolve
from app_generator.validation.section91_formal_physics import _CANDIDATE_SHA, _SOURCE_SHA, _digest
from app_generator.validation.section91_isolated_pair_explanation_proof import independently_prove_isolated_pair_explanation
from app_generator.validation.section91_isolated_pair_option_meaning_proof import _ACTIVITY, _KIND, _POSITION

_SURFACE = "prompt"

# The named groups describe the setup and the question's target independently.
# For example, isolation of the pair does not establish isolation of Nadia.
_GRAMMARS = {
    "en": (
        r"Two astronauts, Nadia and Leo, (?:(?P<initially_at_rest>are at rest)|are moving) floating together "
        r"in deep space (?:(?P<no_celestial_gravity>far from any celestial gravitational influence)|near a planet)[.] "
        r"(?:(?P<nadia_pushes_leo>Nadia then pushes Leo)|Leo then pushes Nadia) away "
        r"(?:(?P<horizontal_push>horizontally)|vertically)[.] Treating the "
        r"(?:(?P<isolated_pair>two-astronaut pair as an isolated system)|Nadia-only subsystem as isolated) "
        r"(?:(?P<during_push>during the push)|after the push), which statement correctly describes the "
        r"(?:(?P<linear_momentum>linear momentum)|kinetic energy) of (?:(?P<nadia_alone>Nadia alone)|the pair)[?]"
    ),
    "ms": (
        r"Dua orang angkasawan, Nadia dan Leo, berada dalam keadaan "
        r"(?:(?P<initially_at_rest>pegun)|bergerak) terapung bersama-sama di angkasa lepas "
        r"(?:(?P<no_celestial_gravity>jauh daripada sebarang pengaruh graviti cakerawala)|berhampiran sebuah planet)[.] "
        r"(?:(?P<nadia_pushes_leo>Nadia kemudian menolak Leo)|Leo kemudian menolak Nadia) ke arah "
        r"(?:(?P<horizontal_push>mengufuk)|menegak)[.] Dengan menganggap "
        r"(?:(?P<isolated_pair>pasangan dua angkasawan itu sebagai sistem terpencil)|Nadia sahaja sebagai sistem terpencil) "
        r"(?:(?P<during_push>semasa tolakan tersebut)|selepas tolakan tersebut), pernyataan manakah yang menerangkan "
        r"(?:(?P<linear_momentum>momentum linear)|tenaga kinetik) "
        r"(?:(?P<nadia_alone>Nadia secara bersendirian)|pasangan itu) dengan betul[?]"
    ),
    "zh": (
        r"两位宇航员纳迪娅（Nadia）和利奥（Leo）最初(?:(?P<initially_at_rest>处于静止状态)|正在运动)，一起漂浮在"
        r"(?:(?P<no_celestial_gravity>远离任何天体引力影响的深空中)|一颗行星附近)。随后"
        r"(?:(?P<nadia_pushes_leo>纳迪娅)|利奥)"
        r"(?:(?P<horizontal_push>水平)|竖直)推开(?(nadia_pushes_leo)利奥|纳迪娅)。"
        r"(?:(?P<during_push>在推开的过程中)|在推开后)，将"
        r"(?:(?P<isolated_pair>这两名宇航员视为一个孤立系统)|纳迪娅单独视为一个孤立系统)，下列哪项关于"
        r"(?:(?P<nadia_alone>纳迪娅单个人)|两人的)(?:(?P<linear_momentum>线动量)|动能)的描述是正确的？"
    ),
}


def _parse_meanings(prompt: object) -> dict[str, dict[str, bool]]:
    if not isinstance(prompt, dict) or prompt.keys() != _GRAMMARS.keys():
        raise ValueError("BSA350_COMPLETE_ISOLATED_PAIR_PROMPT_LOCALES_REQUIRED")
    meanings = {}
    for locale, grammar in _GRAMMARS.items():
        question = prompt[locale]
        match = re.fullmatch(grammar, question) if isinstance(question, str) else None
        if match is None:
            raise ValueError("BSA350_UNSUPPORTED_COMPLETE_ISOLATED_PAIR_PROMPT")
        meanings[locale] = {claim: token is not None for claim, token in match.groupdict().items()}
    return meanings


def _derive_meaning() -> tuple[dict, dict]:
    # The coefficients hold instant by instant even for time-varying forces.
    # The exact trajectories below use constant forces along a horizontal axis.
    rates = _derive_rate()
    zero = (F(0), F(0))
    rest = (zero, zero)
    first_masses = (F(2), F(3))
    push_on_nadia = (F(-3, 2), F(0))
    duration = F(2, 3)
    pushes = [
        _evolve(first_masses, rest, push_on_nadia, rest, duration),
        _evolve((F(5, 2), F(7, 3)), rest, (F(5, 3), F(0)), rest, F(3, 4)),
    ]
    # Starting the coast with the velocities attained in the first push
    # separates nonzero momentum from an ongoing change in momentum.
    coast_velocities = tuple(
        tuple(F(p) / mass for p in change)
        for change, mass in zip(pushes[0]["particleMomentumChanges"], first_masses, strict=True)
    )
    coast = _evolve(first_masses, coast_velocities, zero, rest, duration)
    moving = _evolve(first_masses, ((F(1), F(0)), (F(1), F(0))), push_on_nadia, rest, duration)
    cancel_force = (F(3, 2), F(0))
    forced = _evolve(first_masses, rest, push_on_nadia, (cancel_force, zero), duration)

    zero_row = ["0", "0"]
    for case in pushes:
        first, second = (tuple(map(F, row)) for row in case["particleMomentumChanges"])
        force = tuple(map(F, case["mutualForceOnParticle1"]))
        if (case["initialVelocities"] != [zero_row, zero_row]
                or case["externalForces"] != [zero_row, zero_row]
                or first[0] == 0 or first[1] != 0
                or first != tuple(component * F(case["duration"]) for component in force)
                or second != tuple(-component for component in first)
                or case["systemMomentumBefore"] != zero_row or case["systemMomentumAfter"] != zero_row):
            raise ValueError("BSA350_ISOLATED_PUSH_MOMENTUM_NOT_DERIVED")

    coast_momenta = tuple(tuple(mass * component for component in velocity)
                          for mass, velocity in zip(first_masses, coast_velocities, strict=True))
    if (rates != {"particle1Rate": [1, 1, 0], "particle2Rate": [-1, 0, 1], "systemRate": [0, 1, 1]}
            or coast_momenta[0] == zero or coast_momenta[1] != tuple(-x for x in coast_momenta[0])
            or coast["particleMomentumChanges"] != [zero_row, zero_row]
            or coast["systemMomentumBefore"] != zero_row or coast["systemMomentumAfter"] != zero_row
            or moving["systemMomentumBefore"] != ["5", "0"] or moving["systemMomentumAfter"] != ["5", "0"]
            or forced["particleMomentumChanges"][0] != zero_row
            or tuple(map(F, forced["systemMomentumAfter"])) != tuple(x * duration for x in cancel_force)):
        raise ValueError("BSA350_PROMPT_BOUNDARY_OR_TIMING_CONTROL_FAILED")

    return dict.fromkeys((
        "initially_at_rest", "no_celestial_gravity", "nadia_pushes_leo", "horizontal_push",
        "isolated_pair", "during_push", "linear_momentum", "nadia_alone",
    ), True), {
        "vectorRateCoefficients": rates, "isolatedPushFromRest": pushes, "coastAfterRelease": coast,
        "coMovingIsolatedPair": moving, "externalForceCancelsPushOnNadia": forced,
    }


def independently_prove_isolated_pair_prompt_meaning(*, source_pdf: Path, candidate_path: Path) -> dict:
    if any(path.is_symlink() or not path.is_file() for path in (source_pdf, candidate_path)):
        raise ValueError("BSA350_SOURCE_BINDING_MISMATCH_EXACT_SERWAY_AND_V20_REQUIRED")
    raw = candidate_path.read_bytes()
    if sha256(raw).hexdigest() != _CANDIDATE_SHA or sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA:
        raise ValueError("BSA350_SOURCE_BINDING_MISMATCH_EXACT_SERWAY_AND_V20_REQUIRED")
    package = json.loads(raw)
    activities = package["activities"]
    if len(activities) != 18 or activities[_POSITION - 1]["id"] != _ACTIVITY or activities[_POSITION - 1]["type"] != "mcq":
        raise ValueError("BSA350_FROZEN_EIGHTH_MCQ_REQUIRED")
    prompt = activities[_POSITION - 1][_SURFACE]
    meanings = _parse_meanings(prompt)
    intended, models = _derive_meaning()
    if any(meaning != intended for meaning in meanings.values()):
        raise ValueError("BSA350_PROMPT_MEANING_DISAGREES_WITH_ISOLATED_PAIR_PHYSICS")

    # Re-extract the source premises and original MCQ08 anchor using the
    # existing independent physics producer. Its explanation task is separate.
    physics = independently_prove_isolated_pair_explanation(source_pdf=source_pdf, candidate_path=candidate_path)
    queue = plan_full_semantic_proofs(package=package, source_sha256=_SOURCE_SHA)
    hits = [task for task in queue["tasks"] if task["activityId"] == _ACTIVITY
            and task["kind"] == _KIND and task["surfacePath"] == _SURFACE]
    if (queue["taskCount"] != 429 or len(hits) != 1 or hits[0]["surfaceSha256"] != _digest(prompt)
            or hits[0]["taskId"] == physics["taskId"]
            or not SHA.fullmatch(physics["sourcePassageSha256"])):
        raise ValueError("BSA350_CANONICAL_ISOLATED_PAIR_PROMPT_MEANING_TASK_NOT_REDERIVED")
    if (sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA
            or sha256(candidate_path.read_bytes()).hexdigest() != _CANDIDATE_SHA):
        raise ValueError("BSA350_SOURCE_BINDING_MISMATCH_SOURCE_OR_CANDIDATE_CHANGED_DURING_PROOF")
    return {
        **hits[0], "sourceSha256": _SOURCE_SHA, "candidateSha256": _CANDIDATE_SHA,
        "sourcePageIndex": physics["sourcePageIndex"], "sourcePassageSha256": physics["sourcePassageSha256"],
        "independentScienceWitnessSha256": physics["witnessSha256"],
        "localeMeanings": meanings, "derivedMeaning": intended, "exactVectorModels": models,
        "academicTaskAccepted": False, "completeAcademicProofGatesStillOpen": 90,
        "newProviderCalls": 0, "publicationAuthorized": False,
    }
