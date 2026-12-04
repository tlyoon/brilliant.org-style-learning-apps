"""Run Bosla's full eligible signed academic continuation without user pauses.

This is a synchronous, restart-safe owner Yoga6 CLI, NOT a new recurring
scheduled task or unbounded background agent. Always checks hosted exact CI
and original selected textbook evidence before any new academic acceptance.
If an individual science task needs a new reviewed proof handler, do not
forge it; preserve the other eligible work and report the exact frontier.
"""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import re
import traceback
import sys

from app_generator.runtime.v3_autonomous_academic_advancement import (
    advance_all_eligible_academic_actions,
)
from app_generator.runtime.v3_paired_glider_academic_batch_admission import (
    verify_paired_glider_batch_across_git_heads,
)
from app_generator.runtime.v3_third_law_academic_batch_admission import (
    verify_third_law_batch_across_git_heads,
)
from app_generator.runtime.v3_equal_speed_academic_batch_admission import (
    verify_equal_speed_batch_across_git_heads,
)
from app_generator.runtime.v3_equal_energy_academic_batch_admission import (
    verify_equal_energy_batch_across_git_heads,
)
from app_generator.runtime.v3_isolated_pair_academic_batch_admission import (
    verify_isolated_pair_batch_across_git_heads,
)
from app_generator.runtime.v3_newton_explanation_academic_admission import (
    verify_newton_explanation_across_git_heads,
)
from app_generator.runtime.v3_glider_explanation_academic_admission import (
    verify_glider_explanation_across_git_heads,
)
from app_generator.runtime.v3_isolated_pair_explanation_academic_admission import (
    verify_isolated_pair_explanation_across_git_heads,
)
from app_generator.runtime.v3_spring_buffer_explanation_academic_admission import (
    verify_spring_buffer_explanation_across_git_heads,
)
from app_generator.runtime.v3_contrast_explanation_academic_admission import (
    verify_contrast_explanation_across_git_heads,
)
from app_generator.runtime.v3_conservation_selection_explanation_academic_admission import (
    verify_conservation_selection_explanation_across_git_heads,
)
from app_generator.runtime.v3_mechanics_models_explanation_academic_admission import (
    verify_mechanics_models_explanation_across_git_heads,
)
from app_generator.runtime.v3_vector_option_meaning_academic_admission import (
    verify_vector_option_meaning_across_git_heads,
)
from app_generator.runtime.v3_si_explanation_meaning_academic_admission import (
    _COUNT as _SI_EXPLANATION_MEANING_COUNT, verify_si_explanation_meaning_across_git_heads,
)
from app_generator.runtime.v3_si_option_meaning_academic_admission import (
    _COUNT as _SI_OPTION_MEANING_COUNT, verify_si_option_meaning_across_git_heads,
)
from app_generator.runtime.v3_si_prompt_meaning_academic_admission import (
    _COUNT as _SI_PROMPT_MEANING_COUNT, verify_si_prompt_meaning_across_git_heads,
)
from app_generator.runtime.v3_newton_explanation_meaning_academic_admission import (
    _COUNT as _NEWTON_EXPLANATION_MEANING_COUNT, verify_newton_explanation_meaning_across_git_heads,
)
from app_generator.runtime.v3_newton_option_meaning_academic_admission import (
    _COUNT as _NEWTON_OPTION_MEANING_COUNT, verify_newton_option_meaning_across_git_heads,
)
from app_generator.runtime.v3_newton_prompt_meaning_academic_admission import (
    _COUNT as _NEWTON_PROMPT_MEANING_COUNT, verify_newton_prompt_meaning_across_git_heads,
)
from app_generator.runtime.v3_glider_explanation_meaning_academic_admission import (
    _COUNT as _GLIDER_EXPLANATION_MEANING_COUNT, verify_glider_explanation_meaning_across_git_heads,
)
from app_generator.runtime.v3_glider_option_meaning_academic_admission import (
    _COUNT as _GLIDER_OPTION_MEANING_COUNT, verify_glider_option_meaning_across_git_heads,
)
from app_generator.runtime.v3_third_law_explanation_meaning_academic_admission import (
    _COUNT as _THIRD_LAW_EXPLANATION_MEANING_COUNT, verify_third_law_explanation_meaning_across_git_heads,
)
from app_generator.runtime.v3_third_law_option_meaning_academic_admission import (
    _COUNT as _THIRD_LAW_OPTION_MEANING_COUNT, verify_third_law_option_meaning_across_git_heads,
)
from app_generator.runtime.v3_third_law_prompt_meaning_academic_admission import (
    _COUNT as _THIRD_LAW_PROMPT_MEANING_COUNT, verify_third_law_prompt_meaning_across_git_heads,
)
from app_generator.runtime.v3_equal_speed_explanation_meaning_academic_admission import (
    _COUNT as _EQUAL_SPEED_EXPLANATION_MEANING_COUNT, verify_equal_speed_explanation_meaning_across_git_heads,
)
from app_generator.runtime.v3_equal_speed_option_meaning_academic_admission import (
    _COUNT as _EQUAL_SPEED_OPTION_MEANING_COUNT, verify_equal_speed_option_meaning_across_git_heads,
)
from app_generator.runtime.v3_equal_speed_prompt_meaning_academic_admission import (
    _COUNT as _EQUAL_SPEED_PROMPT_MEANING_COUNT, verify_equal_speed_prompt_meaning_across_git_heads,
)
from app_generator.runtime.v3_equal_energy_explanation_meaning_academic_admission import (
    _COUNT as _EQUAL_ENERGY_EXPLANATION_MEANING_COUNT, verify_equal_energy_explanation_meaning_across_git_heads,
)
from app_generator.runtime.v3_equal_energy_option_meaning_academic_admission import (
    _COUNT as _EQUAL_ENERGY_OPTION_MEANING_COUNT, verify_equal_energy_option_meaning_across_git_heads,
)
from app_generator.runtime.v3_isolated_pair_explanation_meaning_academic_admission import (
    _COUNT as _ISOLATED_PAIR_EXPLANATION_MEANING_COUNT, verify_isolated_pair_explanation_meaning_across_git_heads,
)
from app_generator.runtime.v3_isolated_pair_option_meaning_academic_admission import (
    _COUNT as _ISOLATED_PAIR_OPTION_MEANING_COUNT, verify_isolated_pair_option_meaning_across_git_heads,
)
from app_generator.runtime.v3_isolated_pair_prompt_meaning_academic_admission import (
    _COUNT as _ISOLATED_PAIR_PROMPT_MEANING_COUNT, verify_isolated_pair_prompt_meaning_across_git_heads,
)
from app_generator.runtime.v3_spring_buffer_explanation_meaning_academic_admission import (
    _COUNT as _SPRING_BUFFER_EXPLANATION_MEANING_COUNT, verify_spring_buffer_explanation_meaning_across_git_heads,
)
from app_generator.runtime.v3_spring_buffer_option_meaning_academic_admission import (
    _COUNT as _SPRING_BUFFER_OPTION_MEANING_COUNT, verify_spring_buffer_option_meaning_across_git_heads,
)
from app_generator.runtime.v3_spring_buffer_prompt_meaning_academic_admission import (
    _COUNT as _SPRING_BUFFER_PROMPT_MEANING_COUNT, verify_spring_buffer_prompt_meaning_across_git_heads,
)
from app_generator.runtime.v3_classification_prompt_meaning_academic_admission import (
    _COUNT as _CLASSIFICATION_PROMPT_MEANING_COUNT, verify_classification_prompt_meaning_across_git_heads,
)
from app_generator.runtime.v3_classification_answer_logic_meaning_academic_admission import (
    _COUNT as _CLASSIFICATION_ANSWER_LOGIC_MEANING_COUNT,
    verify_classification_answer_logic_meaning_across_git_heads,
)
from app_generator.runtime.v3_dimension_match_prompt_meaning_academic_admission import (
    _COUNT as _DIMENSION_MATCH_PROMPT_MEANING_COUNT,
    verify_dimension_match_prompt_meaning_across_git_heads,
)
from app_generator.runtime.v3_dimension_match_answer_logic_meaning_academic_admission import (
    _COUNT as _DIMENSION_MATCH_ANSWER_LOGIC_MEANING_COUNT,
    verify_dimension_match_answer_logic_meaning_across_git_heads,
)
from app_generator.runtime.v3_dimension_match_explanation_meaning_academic_admission import (
    _COUNT as _DIMENSION_MATCH_EXPLANATION_MEANING_COUNT,
    verify_dimension_match_explanation_meaning_across_git_heads,
)
from app_generator.runtime.v3_momentum_properties_prompt_meaning_academic_admission import (
    _COUNT as _MOMENTUM_PROPERTIES_PROMPT_MEANING_COUNT,
    verify_momentum_properties_prompt_meaning_across_git_heads,
)
from app_generator.runtime.v3_momentum_properties_answer_logic_meaning_academic_admission import (
    _COUNT as _MOMENTUM_PROPERTIES_ANSWER_LOGIC_MEANING_COUNT,
    verify_momentum_properties_answer_logic_meaning_across_git_heads,
)
from app_generator.runtime.v3_contrast_prompt_meaning_academic_admission import (
    _COUNT as _CONTRAST_PROMPT_MEANING_COUNT,
    verify_contrast_prompt_meaning_across_git_heads,
)
from app_generator.runtime.v3_contrast_answer_logic_meaning_academic_admission import (
    _COUNT as _CONTRAST_ANSWER_LOGIC_MEANING_COUNT,
    verify_contrast_answer_logic_meaning_across_git_heads,
)
from app_generator.runtime.v3_conservation_derivation_answer_logic_meaning_academic_admission import (
    _COUNT as _CONSERVATION_DERIVATION_ANSWER_LOGIC_MEANING_COUNT,
    verify_conservation_derivation_answer_logic_meaning_across_git_heads,
)
from app_generator.runtime.v3_conservation_derivation_prompt_meaning_academic_admission import (
    _COUNT as _CONSERVATION_DERIVATION_PROMPT_MEANING_COUNT,
    verify_conservation_derivation_prompt_meaning_across_git_heads,
)
from app_generator.runtime.v3_conservation_derivation_explanation_meaning_academic_admission import (
    _COUNT as _CONSERVATION_DERIVATION_EXPLANATION_MEANING_COUNT,
    verify_conservation_derivation_explanation_meaning_across_git_heads,
)
from app_generator.runtime.v3_signed_momentum_ranking_explanation_meaning_academic_admission import (
    _COUNT as _SIGNED_MOMENTUM_RANKING_EXPLANATION_MEANING_COUNT,
    verify_signed_momentum_ranking_explanation_meaning_across_git_heads,
)
from app_generator.runtime.v3_signed_momentum_ranking_prompt_meaning_academic_admission import (
    _COUNT as _SIGNED_MOMENTUM_RANKING_PROMPT_MEANING_COUNT,
    verify_signed_momentum_ranking_prompt_meaning_across_git_heads,
)
from app_generator.runtime.v3_momentum_magnitude_ranking_prompt_meaning_academic_admission import (
    _COUNT as _MOMENTUM_MAGNITUDE_RANKING_PROMPT_MEANING_COUNT,
    verify_momentum_magnitude_ranking_prompt_meaning_across_git_heads,
)
from app_generator.runtime.v3_momentum_magnitude_ranking_explanation_meaning_academic_admission import (
    _COUNT as _MOMENTUM_MAGNITUDE_RANKING_EXPLANATION_MEANING_COUNT,
    verify_momentum_magnitude_ranking_explanation_meaning_across_git_heads,
)
from app_generator.runtime.v3_conservation_selection_prompt_meaning_academic_admission import (
    _COUNT as _CONSERVATION_SELECTION_PROMPT_MEANING_COUNT,
    verify_conservation_selection_prompt_meaning_across_git_heads,
)
from app_generator.runtime.v3_conservation_selection_answer_logic_meaning_academic_admission import (
    _COUNT as _CONSERVATION_SELECTION_ANSWER_LOGIC_MEANING_COUNT,
    verify_conservation_selection_answer_logic_meaning_across_git_heads,
)
from app_generator.runtime.v3_conservation_selection_explanation_meaning_academic_admission import (
    _COUNT as _CONSERVATION_SELECTION_EXPLANATION_MEANING_COUNT,
    verify_conservation_selection_explanation_meaning_across_git_heads,
)
from app_generator.runtime.v3_mechanics_models_prompt_meaning_academic_admission import (
    _COUNT as _MECHANICS_MODELS_PROMPT_MEANING_COUNT,
    verify_mechanics_models_prompt_meaning_across_git_heads,
)
from app_generator.runtime.v3_mechanics_models_explanation_meaning_academic_admission import (
    _COUNT as _MECHANICS_MODELS_EXPLANATION_MEANING_COUNT,
    verify_mechanics_models_explanation_meaning_across_git_heads,
)

ROOT=Path(__file__).resolve().parents[1]


def main(argv:list[str]|None=None)->int:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--max-steps",type=int,default=24)
    args=parser.parse_args(argv)
    home=os.environ.get("LOCALAPPDATA")
    if not home:
        print(json.dumps({"status":"BSA276_AUTHORIZED_YOGA6_OWNER_REQUIRED"}))
        return 2
    private=Path(home)/"Microvid"/"BoslaV3ReviewYoga6"
    try:
        result=advance_all_eligible_academic_actions(
            repo=ROOT,private=private,max_steps=args.max_steps)
        # Guard: the durable normal horizon reader must agree before a
        # command can claim new academic acceptance.
        from app_generator.runtime.v3_long_horizon_development import (
            read_long_horizon_development,
        )
        state=read_long_horizon_development(private)
        readback = {
            42: verify_conservation_selection_explanation_across_git_heads,
            43: verify_mechanics_models_explanation_across_git_heads,
            44: verify_vector_option_meaning_across_git_heads,
            _SI_EXPLANATION_MEANING_COUNT: verify_si_explanation_meaning_across_git_heads,
            _SI_OPTION_MEANING_COUNT: verify_si_option_meaning_across_git_heads,
            _SI_PROMPT_MEANING_COUNT: verify_si_prompt_meaning_across_git_heads,
            _NEWTON_EXPLANATION_MEANING_COUNT: verify_newton_explanation_meaning_across_git_heads,
            _NEWTON_OPTION_MEANING_COUNT: verify_newton_option_meaning_across_git_heads,
            _NEWTON_PROMPT_MEANING_COUNT: verify_newton_prompt_meaning_across_git_heads,
            _GLIDER_EXPLANATION_MEANING_COUNT: verify_glider_explanation_meaning_across_git_heads,
            _GLIDER_OPTION_MEANING_COUNT: verify_glider_option_meaning_across_git_heads,
            _THIRD_LAW_EXPLANATION_MEANING_COUNT: verify_third_law_explanation_meaning_across_git_heads,
            _THIRD_LAW_OPTION_MEANING_COUNT: verify_third_law_option_meaning_across_git_heads,
            _THIRD_LAW_PROMPT_MEANING_COUNT: verify_third_law_prompt_meaning_across_git_heads,
            _EQUAL_SPEED_EXPLANATION_MEANING_COUNT: verify_equal_speed_explanation_meaning_across_git_heads,
            _EQUAL_SPEED_OPTION_MEANING_COUNT: verify_equal_speed_option_meaning_across_git_heads,
            _EQUAL_SPEED_PROMPT_MEANING_COUNT: verify_equal_speed_prompt_meaning_across_git_heads,
            _EQUAL_ENERGY_EXPLANATION_MEANING_COUNT: verify_equal_energy_explanation_meaning_across_git_heads,
            _EQUAL_ENERGY_OPTION_MEANING_COUNT: verify_equal_energy_option_meaning_across_git_heads,
            _ISOLATED_PAIR_EXPLANATION_MEANING_COUNT: verify_isolated_pair_explanation_meaning_across_git_heads,
            _ISOLATED_PAIR_OPTION_MEANING_COUNT: verify_isolated_pair_option_meaning_across_git_heads,
            _ISOLATED_PAIR_PROMPT_MEANING_COUNT: verify_isolated_pair_prompt_meaning_across_git_heads,
            _SPRING_BUFFER_EXPLANATION_MEANING_COUNT: verify_spring_buffer_explanation_meaning_across_git_heads,
            _SPRING_BUFFER_OPTION_MEANING_COUNT: verify_spring_buffer_option_meaning_across_git_heads,
            _SPRING_BUFFER_PROMPT_MEANING_COUNT: verify_spring_buffer_prompt_meaning_across_git_heads,
            _CLASSIFICATION_PROMPT_MEANING_COUNT: verify_classification_prompt_meaning_across_git_heads,
            _CLASSIFICATION_ANSWER_LOGIC_MEANING_COUNT: verify_classification_answer_logic_meaning_across_git_heads,
            _DIMENSION_MATCH_PROMPT_MEANING_COUNT: verify_dimension_match_prompt_meaning_across_git_heads,
            _DIMENSION_MATCH_ANSWER_LOGIC_MEANING_COUNT: verify_dimension_match_answer_logic_meaning_across_git_heads,
            _DIMENSION_MATCH_EXPLANATION_MEANING_COUNT: verify_dimension_match_explanation_meaning_across_git_heads,
            _MOMENTUM_PROPERTIES_PROMPT_MEANING_COUNT: verify_momentum_properties_prompt_meaning_across_git_heads,
            _MOMENTUM_PROPERTIES_ANSWER_LOGIC_MEANING_COUNT:
                verify_momentum_properties_answer_logic_meaning_across_git_heads,
            _CONTRAST_PROMPT_MEANING_COUNT: verify_contrast_prompt_meaning_across_git_heads,
            _CONTRAST_ANSWER_LOGIC_MEANING_COUNT: verify_contrast_answer_logic_meaning_across_git_heads,
            _CONSERVATION_DERIVATION_ANSWER_LOGIC_MEANING_COUNT:
                verify_conservation_derivation_answer_logic_meaning_across_git_heads,
            _CONSERVATION_DERIVATION_PROMPT_MEANING_COUNT:
                verify_conservation_derivation_prompt_meaning_across_git_heads,
            _CONSERVATION_DERIVATION_EXPLANATION_MEANING_COUNT:
                verify_conservation_derivation_explanation_meaning_across_git_heads,
            _SIGNED_MOMENTUM_RANKING_EXPLANATION_MEANING_COUNT:
                verify_signed_momentum_ranking_explanation_meaning_across_git_heads,
            _SIGNED_MOMENTUM_RANKING_PROMPT_MEANING_COUNT:
                verify_signed_momentum_ranking_prompt_meaning_across_git_heads,
            _MOMENTUM_MAGNITUDE_RANKING_PROMPT_MEANING_COUNT:
                verify_momentum_magnitude_ranking_prompt_meaning_across_git_heads,
            _MOMENTUM_MAGNITUDE_RANKING_EXPLANATION_MEANING_COUNT:
                verify_momentum_magnitude_ranking_explanation_meaning_across_git_heads,
            _CONSERVATION_SELECTION_PROMPT_MEANING_COUNT:
                verify_conservation_selection_prompt_meaning_across_git_heads,
            _CONSERVATION_SELECTION_ANSWER_LOGIC_MEANING_COUNT:
                verify_conservation_selection_answer_logic_meaning_across_git_heads,
            _CONSERVATION_SELECTION_EXPLANATION_MEANING_COUNT:
                verify_conservation_selection_explanation_meaning_across_git_heads,
            _MECHANICS_MODELS_PROMPT_MEANING_COUNT:
                verify_mechanics_models_prompt_meaning_across_git_heads,
            _MECHANICS_MODELS_EXPLANATION_MEANING_COUNT:
                verify_mechanics_models_explanation_meaning_across_git_heads,
        }[result["academicProofTasksAccepted"]]
        verified = readback(private=private)
        if (state["gitHead"]!=result["currentGitHead"]
            or verified["currentGitHead"]!=state["gitHead"]
            or verified["independentlyAcceptedAcademicTasks"]!=
               result["academicProofTasksAccepted"]
            or verified["fullAcademicTasksStillOpen"]!=
               result["fullAcademicProofTasksStillOpen"]):
            raise ValueError("BSA276_AUTONOMOUS_FRONTIER_CANNOT_SELF_ATTEST")
        print(json.dumps(result,sort_keys=True))
        return 0
    except (OSError,ValueError,KeyError,TypeError,IndexError,
            ArithmeticError) as e:
        # BSA303: the prior generic mask erased which missing field caused
        # KeyError. Report only a strictly sanitized field token and code
        # location; never expose textbook text or arbitrary dictionary data.
        key=(e.args[0] if isinstance(e,KeyError) and
             len(e.args)==1 and isinstance(e.args[0],str) else None)
        key=(key if key is not None and re.fullmatch(
             r"[A-Za-z][A-Za-z0-9_]{0,45}",key) else None)
        error=("BSA303_KEY_ERROR_"+key.upper() if key else
            "BSA303_KEY_ERROR_REDACTED") if isinstance(e,KeyError) else (
            str(e) if isinstance(e,ValueError) else
            "AUTHORITATIVE_SOURCE_OR_SIGNED_EVIDENCE_UNAVAILABLE")
        site="UNKNOWN"
        for frame in reversed(traceback.extract_tb(e.__traceback__)):
            try:
                rel=Path(frame.filename).resolve().relative_to(ROOT.resolve())
            except ValueError:
                continue
            if all(re.fullmatch(r"[A-Za-z0-9_./-]+",part)
                   for part in rel.parts):
                site=str(rel).replace("\\","/")+":"+str(frame.lineno)
                break
        print(json.dumps({
            "status":"BSA276_ELIGIBLE_ACADEMIC_STEP_UNVERIFIED",
            "errorClass":type(e).__name__,
            "errorCode":error,
            "failureSite":site,
            "academicAcceptanceAdvanced":False,
            "publicationAuthorized":False,
        },sort_keys=True))
        return 2


if __name__=="__main__":
    sys.exit(main())
