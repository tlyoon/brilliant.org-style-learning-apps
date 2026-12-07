"""BSA303: monotonic, signed scientific progress independent of owner outcome.

The owner may fail A22 after signing A21. A successful, independent source-
bound cross-head receipt readback remains valid even if the following task
fails. This module never creates or signs academic evidence and never promotes
a checkpoint merely because a file, model output, or GitHub CI exists.
"""
from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
from importlib import import_module
import json
from pathlib import Path
import re
from typing import Any

from app_generator.runtime.v3_long_horizon_development import read_long_horizon_development
from app_generator.runtime.v3_reviewed_signed_science_stage_catalog import reviewed_extension_entries

_SHA = re.compile(r"[0-9a-f]{64}\Z")
_HEAD = re.compile(r"[0-9a-f]{40}\Z")
TOTAL = 429
# Descending: never replay/write proof producers here. Verifiers only.
STAGES = (
 # BSA423: genuine signed Serway A106 must become the newest authenticated
 # science frontier. Never let the legacy 105-stage monitor reselect A106.
 (106,"app_generator.runtime.v3_classification_answer_logic_full_science_academic_admission","FRONTIER","verify_answer_logic_academic_admission"),
 (105,"app_generator.runtime.v3_classification_accessibility_full_science_academic_admission","_FRONTIER","verify_classification_accessibility"),
 (104,"app_generator.runtime.v3_mechanics_models_prompt_hints_full_academic_admission","_FRONTIER2","verify_full_hint2"),
 (103,"app_generator.runtime.v3_mechanics_models_prompt_hints_full_academic_admission","_FRONTIER1","verify_full_hint1"),
 (102,"app_generator.runtime.v3_mechanics_models_prompt_hints_full_academic_admission","_FRONTIER0","verify_full_hint0"),
 (101,"app_generator.runtime.v3_mechanics_models_accessibility_academic_admission","_FRONTIER1","verify_accessibility1"),
 (100,"app_generator.runtime.v3_mechanics_models_accessibility_academic_admission","_FRONTIER0","verify_accessibility0"),
 (99,"app_generator.runtime.v3_mechanics_models_feedback_academic_admission","_FRONTIER3","verify_feedback3"),
 (98,"app_generator.runtime.v3_mechanics_models_feedback_academic_admission","_FRONTIER2","verify_feedback2"),
 (97,"app_generator.runtime.v3_mechanics_models_feedback_academic_admission","_FRONTIER1","verify_feedback1"),
 (96,"app_generator.runtime.v3_mechanics_models_feedback_academic_admission","_FRONTIER0","verify_feedback0"),
 (95,"app_generator.runtime.v3_mechanics_models_items_meaning_academic_admission","_FRONTIER2","verify_item2"),
 (94,"app_generator.runtime.v3_mechanics_models_items_meaning_academic_admission","_FRONTIER1","verify_item1"),
 (93,"app_generator.runtime.v3_mechanics_models_items_meaning_academic_admission","_FRONTIER0","verify_item0"),
 (92,"app_generator.runtime.v3_mechanics_models_remaining_targets_admission","_FRONTIER2","verify_target2"),
 (91,"app_generator.runtime.v3_mechanics_models_remaining_targets_admission","_FRONTIER1","verify_target1"),
 (90,"app_generator.runtime.v3_mechanics_models_targets_meaning_academic_admission","_FRONTIER","verify_target0"),
 (89,"app_generator.runtime.v3_mechanics_models_hints_meaning_academic_admission","_FRONTIER_HINT1","verify_hint1"),
 (88,"app_generator.runtime.v3_mechanics_models_hints_meaning_academic_admission","_FRONTIER_HINT0","verify_hint0"),
 (87,"app_generator.runtime.v3_mechanics_models_explanation_meaning_academic_admission","_FRONTIER","verify_mechanics_models_explanation_meaning_across_git_heads"),
 (86,"app_generator.runtime.v3_mechanics_models_prompt_meaning_academic_admission","_FRONTIER","verify_mechanics_models_prompt_meaning_across_git_heads"),
 (85,"app_generator.runtime.v3_conservation_selection_explanation_meaning_academic_admission","_FRONTIER","verify_conservation_selection_explanation_meaning_across_git_heads"),
 (84,"app_generator.runtime.v3_conservation_selection_answer_logic_meaning_academic_admission","_FRONTIER","verify_conservation_selection_answer_logic_meaning_across_git_heads"),
 (83,"app_generator.runtime.v3_conservation_selection_prompt_meaning_academic_admission","_FRONTIER","verify_conservation_selection_prompt_meaning_across_git_heads"),
 (82,"app_generator.runtime.v3_momentum_magnitude_ranking_explanation_meaning_academic_admission","_FRONTIER","verify_momentum_magnitude_ranking_explanation_meaning_across_git_heads"),
 (81,"app_generator.runtime.v3_momentum_magnitude_ranking_prompt_meaning_academic_admission","_FRONTIER","verify_momentum_magnitude_ranking_prompt_meaning_across_git_heads"),
 (80,"app_generator.runtime.v3_signed_momentum_ranking_prompt_meaning_academic_admission","_FRONTIER","verify_signed_momentum_ranking_prompt_meaning_across_git_heads"),
 (79,"app_generator.runtime.v3_signed_momentum_ranking_explanation_meaning_academic_admission","_FRONTIER","verify_signed_momentum_ranking_explanation_meaning_across_git_heads"),
 (78,"app_generator.runtime.v3_conservation_derivation_explanation_meaning_academic_admission","_FRONTIER","verify_conservation_derivation_explanation_meaning_across_git_heads"),
 (77,"app_generator.runtime.v3_conservation_derivation_prompt_meaning_academic_admission","_FRONTIER","verify_conservation_derivation_prompt_meaning_across_git_heads"),
 (76,"app_generator.runtime.v3_conservation_derivation_answer_logic_meaning_academic_admission","_FRONTIER","verify_conservation_derivation_answer_logic_meaning_across_git_heads"),
 (75,"app_generator.runtime.v3_contrast_answer_logic_meaning_academic_admission","_FRONTIER","verify_contrast_answer_logic_meaning_across_git_heads"),
 (74,"app_generator.runtime.v3_contrast_prompt_meaning_academic_admission","_FRONTIER","verify_contrast_prompt_meaning_across_git_heads"),
 (73,"app_generator.runtime.v3_momentum_properties_answer_logic_meaning_academic_admission","_FRONTIER","verify_momentum_properties_answer_logic_meaning_across_git_heads"),
 (72,"app_generator.runtime.v3_momentum_properties_prompt_meaning_academic_admission","_FRONTIER","verify_momentum_properties_prompt_meaning_across_git_heads"),
 (71,"app_generator.runtime.v3_dimension_match_explanation_meaning_academic_admission","_FRONTIER","verify_dimension_match_explanation_meaning_across_git_heads"),
 (70,"app_generator.runtime.v3_dimension_match_answer_logic_meaning_academic_admission","_FRONTIER","verify_dimension_match_answer_logic_meaning_across_git_heads"),
 (69,"app_generator.runtime.v3_dimension_match_prompt_meaning_academic_admission","_FRONTIER","verify_dimension_match_prompt_meaning_across_git_heads"),
 (68,"app_generator.runtime.v3_classification_answer_logic_meaning_academic_admission","_FRONTIER","verify_classification_answer_logic_meaning_across_git_heads"),
 (67,"app_generator.runtime.v3_classification_prompt_meaning_academic_admission","_FRONTIER","verify_classification_prompt_meaning_across_git_heads"),
 (66,"app_generator.runtime.v3_spring_buffer_prompt_meaning_academic_admission","_FRONTIER","verify_spring_buffer_prompt_meaning_across_git_heads"),
 (65,"app_generator.runtime.v3_spring_buffer_option_meaning_academic_admission","_FRONTIER","verify_spring_buffer_option_meaning_across_git_heads"),
 (64,"app_generator.runtime.v3_spring_buffer_explanation_meaning_academic_admission","_FRONTIER","verify_spring_buffer_explanation_meaning_across_git_heads"),
 (63,"app_generator.runtime.v3_isolated_pair_prompt_meaning_academic_admission","_FRONTIER","verify_isolated_pair_prompt_meaning_across_git_heads"),
 (62,"app_generator.runtime.v3_isolated_pair_option_meaning_academic_admission","_FRONTIER","verify_isolated_pair_option_meaning_across_git_heads"),
 (61,"app_generator.runtime.v3_isolated_pair_explanation_meaning_academic_admission","_FRONTIER","verify_isolated_pair_explanation_meaning_across_git_heads"),
 (60,"app_generator.runtime.v3_equal_energy_option_meaning_academic_admission","_FRONTIER","verify_equal_energy_option_meaning_across_git_heads"),
 (59,"app_generator.runtime.v3_equal_energy_explanation_meaning_academic_admission","_FRONTIER","verify_equal_energy_explanation_meaning_across_git_heads"),
 (58,"app_generator.runtime.v3_equal_speed_prompt_meaning_academic_admission","_FRONTIER","verify_equal_speed_prompt_meaning_across_git_heads"),
 (57,"app_generator.runtime.v3_equal_speed_option_meaning_academic_admission","_FRONTIER","verify_equal_speed_option_meaning_across_git_heads"),
 (56,"app_generator.runtime.v3_equal_speed_explanation_meaning_academic_admission","_FRONTIER","verify_equal_speed_explanation_meaning_across_git_heads"),
 (55,"app_generator.runtime.v3_third_law_prompt_meaning_academic_admission","_FRONTIER","verify_third_law_prompt_meaning_across_git_heads"),
 (54,"app_generator.runtime.v3_third_law_option_meaning_academic_admission","_FRONTIER","verify_third_law_option_meaning_across_git_heads"),
 (53,"app_generator.runtime.v3_third_law_explanation_meaning_academic_admission","_FRONTIER","verify_third_law_explanation_meaning_across_git_heads"),
 (52,"app_generator.runtime.v3_glider_option_meaning_academic_admission","_FRONTIER","verify_glider_option_meaning_across_git_heads"),
 (51,"app_generator.runtime.v3_glider_explanation_meaning_academic_admission","_FRONTIER","verify_glider_explanation_meaning_across_git_heads"),
 (50,"app_generator.runtime.v3_newton_prompt_meaning_academic_admission","_FRONTIER","verify_newton_prompt_meaning_across_git_heads"),
 (49,"app_generator.runtime.v3_newton_option_meaning_academic_admission","_FRONTIER","verify_newton_option_meaning_across_git_heads"),
 (48,"app_generator.runtime.v3_newton_explanation_meaning_academic_admission","_FRONTIER","verify_newton_explanation_meaning_across_git_heads"),
 (47,"app_generator.runtime.v3_si_prompt_meaning_academic_admission","_FRONTIER","verify_si_prompt_meaning_across_git_heads"),
 (46,"app_generator.runtime.v3_si_option_meaning_academic_admission","_FRONTIER","verify_si_option_meaning_across_git_heads"),
 (45,"app_generator.runtime.v3_si_explanation_meaning_academic_admission","_FRONTIER","verify_si_explanation_meaning_across_git_heads"),
 (44,"app_generator.runtime.v3_vector_option_meaning_academic_admission","_FRONTIER","verify_vector_option_meaning_across_git_heads"),
 (43,"app_generator.runtime.v3_mechanics_models_explanation_academic_admission","_FRONTIER","verify_mechanics_models_explanation_across_git_heads"),
 (42,"app_generator.runtime.v3_conservation_selection_explanation_academic_admission","_FRONTIER","verify_conservation_selection_explanation_across_git_heads"),
 (41,"app_generator.runtime.v3_momentum_magnitude_ranking_explanation_academic_admission","_FRONTIER","verify_momentum_magnitude_ranking_explanation_across_git_heads"),
 (40,"app_generator.runtime.v3_signed_momentum_ranking_explanation_academic_admission","_FRONTIER","verify_signed_momentum_ranking_explanation_across_git_heads"),
 (39,"app_generator.runtime.v3_conservation_derivation_explanation_academic_admission","_FRONTIER","verify_conservation_derivation_explanation_across_git_heads"),
 (38,"app_generator.runtime.v3_contrast_explanation_academic_admission","_FRONTIER","verify_contrast_explanation_across_git_heads"),
 (37,"app_generator.runtime.v3_dimension_explanation_academic_admission","_FRONTIER","verify_dimension_explanation_across_git_heads"),
 (36,"app_generator.runtime.v3_spring_buffer_explanation_academic_admission","_FRONTIER","verify_spring_buffer_explanation_across_git_heads"),
 (35,"app_generator.runtime.v3_isolated_pair_explanation_academic_admission","_FRONTIER","verify_isolated_pair_explanation_across_git_heads"),
 (34,"app_generator.runtime.v3_equal_energy_explanation_academic_admission","_FRONTIER","verify_equal_energy_explanation_across_git_heads"),
 (33,"app_generator.runtime.v3_equal_speed_explanation_academic_admission","_FRONTIER","verify_equal_speed_explanation_across_git_heads"),
 (32,"app_generator.runtime.v3_third_law_explanation_academic_admission","_FRONTIER","verify_third_law_explanation_across_git_heads"),
 (31,"app_generator.runtime.v3_glider_explanation_academic_admission","_FRONTIER","verify_glider_explanation_across_git_heads"),
 (30,"app_generator.runtime.v3_newton_explanation_academic_admission","_FRONTIER","verify_newton_explanation_across_git_heads"),
 (29,"app_generator.runtime.v3_si_explanation_academic_admission","_FRONTIER","verify_si_explanation_across_git_heads"),
 (28,"app_generator.runtime.v3_vector_explanation_academic_admission","_FRONTIER","verify_vector_explanation_across_git_heads"),
 (27,"app_generator.runtime.v3_spring_buffer_academic_batch_admission","_FRONTIER","verify_spring_buffer_batch_across_git_heads"),
 (24,"app_generator.runtime.v3_isolated_pair_academic_batch_admission","_FRONTIER","verify_isolated_pair_batch_across_git_heads"),
 (21,"app_generator.runtime.v3_equal_energy_academic_batch_admission","_FRONTIER","verify_equal_energy_batch_across_git_heads"),
 (18,"app_generator.runtime.v3_equal_speed_academic_batch_admission","_FRONTIER","verify_equal_speed_batch_across_git_heads"),
 (15,"app_generator.runtime.v3_third_law_academic_batch_admission","_FRONTIER","verify_third_law_batch_across_git_heads"),
)

# BSA425: preserve importability even if a FUTURE reviewed catalog is
# temporarily malformed or the file is unavailable. No JSON/file I/O,
# dynamic verifier imports, or GitHub checks may occur at module import.
# A controller that cannot import cannot diagnose or recover its own
# source configuration, reproducing the native bootstrap deadlock.
# Historical STAGES remains stable and immutable for old callers/tests;
# live workers must call current_stage_catalog() within the signed-proof
# verification boundary. A broken catalog fails CLOSED only that lane.
_HISTORICAL_STAGES = STAGES


def current_stage_catalog() -> tuple[tuple[int, str, str, str], ...]:
    """Re-read protected data on EACH scheduler/long-running worker cycle.

    An already running non-Codex browser worker may have imported this
    module before a newly reviewed source update. Never keep its old
    module-level STAGES snapshot after a verified Git checkout moves.
    The catalog alone cannot grant any science admission; each private
    HMAC frontier must be independently reopened by the caller.
    """
    return reviewed_extension_entries() + _HISTORICAL_STAGES


def validate_independent_stage(*, result:dict[str,Any],head:str,
                               expected_count:int)->dict[str,Any]:
    """Strictly validate the *result of an executed independent verifier*."""
    if not isinstance(result,dict) or not isinstance(head,str) or not _HEAD.fullmatch(head):
        raise ValueError("BSA303_INVALID_SCIENCE_FRONTIER_RESULT")
    count=result.get("independentlyAcceptedAcademicTasks")
    remaining=result.get("fullAcademicTasksStillOpen")
    ids=result.get("acceptedAcademicTaskIds")
    if (type(count) is not int or count!=expected_count
        or remaining!=TOTAL-count
        or result.get("currentGitHead")!=head
        or not str(result.get("status","")).endswith("_REVERIFIED")
        or result.get("completeAcademicProofGatesStillOpen")!=90
        or result.get("fullAcademicActivityPASS")!=0
        or result.get("publicationAuthorized") is not False
        or result.get("newProviderCalls")!=0
        or not isinstance(ids,list) or len(ids)!=count
        or len(set(ids))!=count
        or not all(isinstance(i,str) and _SHA.fullmatch(i) for i in ids)):
        raise ValueError("BSA303_SCIENCE_FRONTIER_NOT_INDEPENDENT")
    digest=sha256(json.dumps(result,sort_keys=True,ensure_ascii=True,
        separators=(",",":")).encode("utf8")).hexdigest()
    return {"acceptedCount":count,"pendingCount":remaining,
            "verifiedEvidenceSha256":digest,
            "sourceProofHead":result.get("batchProofOriginGitHead"),
            "lastVerifiedHead":head,"sourceBound":True,
            "fullAcademicProofGatesStillOpen":90}

def apply_independent_progress(*,state:dict[str,Any],verified:dict[str,Any],
                               head:str,now:str,cycle:int)->dict[str,Any]:
    """Publish only upward progress from a successful independent recheck."""
    stamp=datetime.fromisoformat(now)
    if stamp.tzinfo is None or stamp.utcoffset() is None:
        raise ValueError("BSA303_PROGRESS_TIME_MUST_BE_AWARE")
    if verified.get("lastVerifiedHead")!=head:
        raise ValueError("BSA303_STALE_SCIENCE_READBACK")
    count=verified["acceptedCount"]
    old=state.get("scienceAcceptance",{})
    prior=old.get("acceptedCount",0) if isinstance(old,dict) else 0
    if type(prior) is not int or count<prior:
        raise ValueError("BSA303_SIGNED_SCIENCE_COUNT_ROLLBACK")
    is_gain=count>prior
    # BSA314: a successfully reverified source frontier at a *different*
    # owner head with no new acceptance is genuine zero-gain evidence.
    # A heartbeat or a reread of the same head must not add an attempt.
    prior_head=old.get("lastVerifiedHead") if isinstance(old,dict) else None
    previous_no_gain=old.get("noGainOwnerHeads",0) if isinstance(old,dict) else 0
    if type(previous_no_gain) is not int or previous_no_gain<0:
        raise ValueError("BSA314_INVALID_PREVIOUS_STALL_COUNTER")
    new_head_without_gain=bool(
        not is_gain and isinstance(prior_head,str)
        and prior_head!=head)
    no_gain=0 if is_gain else previous_no_gain+int(new_head_without_gain)
    recorded={**verified,"lastVerifiedAt":now,
        "lastIncreaseAt":now if is_gain else old.get("lastIncreaseAt",now),
        "lastVerifiedCycle":cycle,
        "independentReceiptSha256":verified["verifiedEvidenceSha256"],
        "noGainOwnerHeads":no_gain,
        "advancedThisObservation":is_gain,
        "evidence":"BSA303_INDEPENDENT_SOURCE_BOUND_SIGNED_FRONTIER_REVERIFIED"}
    state["scienceAcceptance"]=recorded
    state["scientificProgress"]={
        "accepted":count,"remaining":TOTAL-count,"verifiedHead":head,
        "signedEvidenceSha256":verified["verifiedEvidenceSha256"],
        "verifiedAt":now,"fullAcademicGatesStillOpen":90,
        "publicationAuthorized":False,"proofAccepted":True}
    if is_gain:
        state.pop("scienceStall",None)
    return recorded

def reconcile_independent_science(*,private:Path,state:dict[str,Any],
                                 head:str,now:str,cycle:int)->dict[str,Any]:
    """Reopen latest eligible signed source-bound frontier; never sign it."""
    check=read_long_horizon_development(private)
    if check.get("gitHead")!=head:
        raise ValueError("BSA303_SOURCE_HEAD_NOT_CURRENT")
    attempted=[]
    for count,modname,frontier_key,verification_name in current_stage_catalog():
        module=import_module(modname)
        frontier=private/"long-horizon-development"/getattr(module,frontier_key)
        if not frontier.is_file() or frontier.is_symlink():
            continue
        try:
            actual=getattr(module,verification_name)(private=private)
            signed=validate_independent_stage(
                result=actual,head=head,expected_count=count)
        except (OSError,ValueError,KeyError,TypeError,IndexError) as exc:
            # Don't certify an invalid/broken highest milestone. Try only
            # previously signed *independent* lower milestones.
            attempted.append({"count":count,"class":type(exc).__name__})
            continue
        updated=apply_independent_progress(
            state=state,verified=signed,head=head,now=now,cycle=cycle)
        return {"status":"BSA303_SIGNED_SCIENTIFIC_PROGRESS_RECONCILED",
                "acceptedCount":updated["acceptedCount"],
                "pendingCount":updated["pendingCount"],
                "higherFrontiersQuarantined":attempted,
                "independentVerifierExecuted":True,
                "publicationAuthorized":False}
    return {"status":"BSA303_NO_INDEPENDENT_SIGNED_FRONTIER_ADMITTED",
            "priorAcceptedCount":state.get("scienceAcceptance",{}).get("acceptedCount"),
            "higherFrontiersQuarantined":attempted,
            "independentVerifierExecuted":False,
            "publicationAuthorized":False}
