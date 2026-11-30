"""Original-source trilingual proof of the complete MCQ09 question."""
from __future__ import annotations

from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path
import re

from app_generator.validation.full_semantic_proof_queue import SHA, plan_full_semantic_proofs
from app_generator.validation.section91_formal_physics import _CANDIDATE_SHA, _SOURCE_SHA, _digest
from app_generator.validation.section91_spring_buffer_explanation_meaning_proof import _compression
from app_generator.validation.section91_spring_buffer_explanation_proof import independently_prove_spring_buffer_explanation
from app_generator.validation.section91_spring_buffer_option_meaning_proof import _ACTIVITY, _KIND, _POSITION

_SURFACE = "prompt"
_GRAMMARS = {
    "en": (
        r"An (?P<docking_pod>autonomous docking pod) (?:(?P<coasts>coasts)|accelerates) along a "
        r"(?:(?P<straight_rail>straight guide rail)|curved guide rail) and (?P<collides>collides with) an "
        r"(?P<spring_buffer>energy-absorbing spring buffer), (?P<temporary_compression>temporarily compressing the spring) "
        r"to (?:(?P<maximum_deflection>maximum deflection)|half its maximum deflection) and "
        r"(?:(?P<momentary_stop>coming momentarily to rest)|continuing to move)[.] Comparing "
        r"(?:(?P<linear_momentum>linear momentum)|angular momentum) and (?:(?P<kinetic_energy>kinetic energy)|force) "
        r"(?:(?P<during_process>during this process)|after this process), which statement is physically accurate[?]"
    ),
    "ms": (
        r"Sebuah (?P<docking_pod>pod dok berautonomi) (?:(?P<coasts>meluncur)|memecut) di sepanjang "
        r"(?:(?P<straight_rail>rel panduan lurus)|rel panduan melengkung) dan (?P<collides>berlanggar dengan) "
        r"(?P<spring_buffer>penimbal spring penyerap tenaga), "
        r"(?P<temporary_compression>memampatkan spring buat sementara waktu) ke "
        r"(?:(?P<maximum_deflection>pesongan maksimum)|separuh pesongan maksimum) dan "
        r"(?:(?P<momentary_stop>berhenti seketika)|terus bergerak)[.] Membandingkan "
        r"(?:(?P<linear_momentum>momentum linear)|momentum sudut) dan (?:(?P<kinetic_energy>tenaga kinetik)|daya) "
        r"(?:(?P<during_process>semasa proses ini)|selepas proses ini), pernyataan manakah yang tepat dari segi fizik[?]"
    ),
    "zh": (
        r"一个(?P<docking_pod>自主对接舱)沿着(?:(?P<straight_rail>平直的导轨)|弯曲的导轨)"
        r"(?:(?P<coasts>滑行)|加速)并(?P<collides>撞上)一个(?P<spring_buffer>吸能弹簧缓冲器)，"
        r"(?P<temporary_compression>暂时将弹簧压缩)至(?:(?P<maximum_deflection>最大形变量)|一半最大形变量)"
        r"并(?:(?P<momentary_stop>瞬间停下)|继续移动)。"
        r"对比(?:(?P<during_process>该过程中)|该过程结束后)(?:(?P<linear_momentum>线动量)|角动量)与"
        r"(?:(?P<kinetic_energy>动能)|力)的行为，下列哪项陈述在物理上是准确的？"
    ),
}


def _parse_meanings(prompt: object) -> dict[str, dict[str, bool]]:
    if not isinstance(prompt, dict) or prompt.keys() != _GRAMMARS.keys():
        raise ValueError("BSA353_COMPLETE_SPRING_BUFFER_PROMPT_LOCALES_REQUIRED")
    meanings = {}
    for locale, grammar in _GRAMMARS.items():
        question = prompt[locale]
        match = re.fullmatch(grammar, question) if isinstance(question, str) else None
        if match is None:
            raise ValueError("BSA353_UNSUPPORTED_COMPLETE_SPRING_BUFFER_PROMPT")
        meanings[locale] = {clause: token is not None for clause, token in match.groupdict().items()}
    return meanings


def _fixed_buffer_trajectory(mass: F, incoming: F, omega: F) -> dict:
    """Sample the exact ideal contact solution in the straight rail coordinate."""
    if mass <= 0 or incoming == 0 or omega <= 0:
        raise ValueError("BSA353_NONZERO_APPROACH_AND_PASSIVE_SPRING_REQUIRED")
    # From m*x'' = -k*x with x(0)=0 and x'(0)=incoming. The first
    # turning point is at phase pi/2 and the contact ends at phase pi.
    stiffness = mass * omega**2
    samples = {
        "firstContact": (F(0), F(1)),
        "compressing": (F(3, 5), F(4, 5)),
        "turningPoint": (F(1), F(0)),
        "rebounding": (F(3, 5), F(-4, 5)),
        "separation": (F(0), F(-1)),
    }
    initial_energy = mass * incoming**2 / 2
    initial_momentum = mass * incoming
    trajectory = {}
    for phase, (sin, cos) in samples.items():
        displacement = incoming * sin / omega
        velocity = incoming * cos
        momentum = mass * velocity
        kinetic = mass * velocity**2 / 2
        spring_energy = stiffness * displacement**2 / 2
        force = -stiffness * displacement
        # The rail/support receives the opposite contact impulse, obtained
        # by integrating +k*x over the phase interval from first contact.
        rail_impulse = stiffness * incoming * (1 - cos) / omega**2
        if kinetic + spring_energy != initial_energy or momentum + rail_impulse != initial_momentum:
            raise ValueError("BSA353_SPRING_TRAJECTORY_ENERGY_OR_IMPULSE_BALANCE_FAILED")
        trajectory[phase] = {
            "displacement": str(displacement), "velocity": str(velocity), "podMomentum": str(momentum),
            "podKineticEnergy": str(kinetic), "springEnergy": str(spring_energy),
            "podContactForce": str(force), "railImpulse": str(rail_impulse),
        }
    return trajectory


def _derive_meaning() -> tuple[dict, dict]:
    forward = _fixed_buffer_trajectory(F(3), F(2), F(2))
    reverse = _fixed_buffer_trajectory(F(3), F(-2), F(2))
    start, approach, peak, rebound, end = (
        forward[name] for name in ("firstContact", "compressing", "turningPoint", "rebounding", "separation")
    )
    # A freely moving finite receiver shares a common nonzero velocity
    # with the pod at peak compression. The prompt's stop is a premise.
    finite = _compression((F(3), F(2)), ((F(2), F(0)), (F(0), F(0))), F(1), F(1), F(0))
    if (start["podContactForce"] != "0" or start["railImpulse"] != "0"
            or not 0 < F(approach["displacement"]) < F(peak["displacement"])
            or not 0 < F(approach["velocity"]) < F(start["velocity"])
            or peak["velocity"] != "0" or peak["podMomentum"] != "0" or peak["podKineticEnergy"] != "0"
            or peak["springEnergy"] != start["podKineticEnergy"]
            or F(peak["podContactForce"]) >= 0 or peak["railImpulse"] != start["podMomentum"]
            or rebound["displacement"] != approach["displacement"] or F(rebound["velocity"]) >= 0
            or F(rebound["podMomentum"]) != -F(approach["podMomentum"])
            or rebound["podKineticEnergy"] != approach["podKineticEnergy"]
            or end["displacement"] != "0" or end["podContactForce"] != "0"
            or F(end["railImpulse"]) != 2 * F(start["podMomentum"])
            or reverse["turningPoint"]["springEnergy"] != peak["springEnergy"]
            or F(reverse["turningPoint"]["railImpulse"]) != -F(peak["railImpulse"])
            or finite["podMomentumAtCompression"] == ["0", "0"]):
        raise ValueError("BSA353_PROMPT_STOP_TIMING_OR_SYSTEM_BOUNDARY_NOT_DERIVED")
    return dict.fromkeys((
        "docking_pod", "coasts", "straight_rail", "collides", "spring_buffer", "temporary_compression",
        "maximum_deflection", "momentary_stop", "linear_momentum", "kinetic_energy", "during_process",
    ), True), {"fixedRail": forward, "reversedApproach": reverse, "freeFiniteRail": finite}


def independently_prove_spring_buffer_prompt_meaning(*, source_pdf: Path, candidate_path: Path) -> dict:
    if any(path.is_symlink() or not path.is_file() for path in (source_pdf, candidate_path)):
        raise ValueError("BSA353_SOURCE_BINDING_MISMATCH_EXACT_SERWAY_AND_V20_REQUIRED")
    raw = candidate_path.read_bytes()
    if sha256(raw).hexdigest() != _CANDIDATE_SHA or sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA:
        raise ValueError("BSA353_SOURCE_BINDING_MISMATCH_EXACT_SERWAY_AND_V20_REQUIRED")
    package = json.loads(raw)
    activities = package["activities"]
    if len(activities) != 18 or activities[_POSITION - 1]["id"] != _ACTIVITY or activities[_POSITION - 1]["type"] != "mcq":
        raise ValueError("BSA353_FROZEN_NINTH_MCQ_REQUIRED")
    prompt = activities[_POSITION - 1][_SURFACE]
    meanings = _parse_meanings(prompt)
    intended, models = _derive_meaning()
    if any(meaning != intended for meaning in meanings.values()):
        raise ValueError("BSA353_PROMPT_MEANING_DISAGREES_WITH_SPRING_BUFFER_PHYSICS")

    # Reopen Serway's momentum and energy premises and the exact MCQ09
    # source location. The explanation producer resolves a separate task.
    science = independently_prove_spring_buffer_explanation(source_pdf=source_pdf, candidate_path=candidate_path)
    queue = plan_full_semantic_proofs(package=package, source_sha256=_SOURCE_SHA)
    hits = [task for task in queue["tasks"] if task["activityId"] == _ACTIVITY
            and task["kind"] == _KIND and task["surfacePath"] == _SURFACE]
    if (queue["taskCount"] != 429 or len(hits) != 1 or hits[0]["surfaceSha256"] != _digest(prompt)
            or hits[0]["taskId"] == science["taskId"] or not SHA.fullmatch(science["sourcePassageSha256"])):
        raise ValueError("BSA353_CANONICAL_SPRING_BUFFER_PROMPT_MEANING_TASK_NOT_REDERIVED")
    if (sha256(source_pdf.read_bytes()).hexdigest() != _SOURCE_SHA
            or sha256(candidate_path.read_bytes()).hexdigest() != _CANDIDATE_SHA):
        raise ValueError("BSA353_SOURCE_BINDING_MISMATCH_SOURCE_OR_CANDIDATE_CHANGED_DURING_PROOF")
    return {
        **hits[0], "sourceSha256": _SOURCE_SHA, "candidateSha256": _CANDIDATE_SHA,
        "sourcePageIndex": science["sourcePageIndex"], "sourcePassageSha256": science["sourcePassageSha256"],
        "independentScienceWitnessSha256": science["witnessSha256"],
        "localeMeanings": meanings, "derivedMeaning": intended, "exactModels": models,
        "academicTaskAccepted": False, "completeAcademicProofGatesStillOpen": 90,
        "newProviderCalls": 0, "publicationAuthorized": False,
    }
