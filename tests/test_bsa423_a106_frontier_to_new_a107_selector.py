"""BSA423: new genuine A106 HMAC frontier must select A107, never A106."""
from __future__ import annotations

from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from app_generator.runtime import v3_incremental_signed_science_progress as stages
from app_generator.runtime import v3_classification_answer_logic_full_science_academic_admission as admission
from app_generator.runtime.v3_verified_unsigned_science_selector import (
    select_unsigned_science_tasks,
)
from app_generator.validation.full_semantic_proof_queue import plan_full_semantic_proofs
from app_generator.validation.section91_formal_physics import _SOURCE_SHA
from app_generator.validation.section91_classification_answer_logic_full_science_proof import TASK_ID
from scripts import bosla_bsa411_unsigned_science_preflight as preflight

HEAD="a"*40


def stage(ids:list[str]) -> dict:
    return {
        "status":"BSA421_ORIGINAL_SERWAY_A106_SIGNED_AND_REVERIFIED",
        "currentGitHead":HEAD,
        "independentlyAcceptedAcademicTasks":len(ids),
        "fullAcademicTasksStillOpen":429-len(ids),
        "acceptedAcademicTaskIds":ids,
        "completeAcademicProofGatesStillOpen":90,
        "fullAcademicActivityPASS":0,
        "newProviderCalls":0,
        "publicationAuthorized":False,
    }


class Latest106SignedFrontier(TestCase):
    def test_106_hmac_is_first_historical_entry_not_105(self):
        # BSA425: newer signed frontiers must not break this historical
        # regression or require a manual index repair for every A107+.
        historical=[x for x in stages.STAGES if x[0] <= 106]
        count,mod,front,method=historical[0]
        self.assertEqual(count,106)
        self.assertEqual(mod,admission.__name__)
        self.assertEqual(front,"FRONTIER")
        self.assertTrue(admission.FRONTIER.endswith("A106_FRONTIER_V1.json"))
        self.assertEqual(method,"verify_answer_logic_academic_admission")
        self.assertEqual(historical[1][0],105)
        self.assertEqual([x[0] for x in historical][:4],
                         [106,105,104,103])

    def test_106_stage_requires_106_unique_task_ids(self):
        ids=[f"{i:064x}" for i in range(105)]+[TASK_ID]
        result=stages.validate_independent_stage(
            result=stage(ids),head=HEAD,expected_count=106)
        self.assertEqual(result["acceptedCount"],106)
        self.assertEqual(result["pendingCount"],323)
        self.assertTrue(result["sourceBound"])

    def test_duplicate_or_wrong_frontier_count_rejected(self):
        ids=[f"{i:064x}" for i in range(105)]+[TASK_ID]
        for change in (
            {"independentlyAcceptedAcademicTasks":105},
            {"acceptedAcademicTaskIds":ids[:-1]},
            {"acceptedAcademicTaskIds":ids[:-1]+[ids[0]]},
            {"currentGitHead":"b"*40},
            {"publicationAuthorized":True},
            {"newProviderCalls":1},
            {"fullAcademicTasksStillOpen":324},
            {"status":"BSA421_UNVERIFIED"},
        ):
            with self.subTest(change=change),self.assertRaises(ValueError):
                stages.validate_independent_stage(
                    result={**stage(ids),**change},
                    head=HEAD,expected_count=106)

    def test_highest_frontier_is_verified_before_selection_no_fallback(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            f=root/"long-horizon-development"
            f.mkdir()
            (f/admission.FRONTIER).write_text("HMAC frontier present",encoding="utf8")
            payload=stage([f"{i:064x}" for i in range(105)]+[TASK_ID])
            with patch.object(preflight,"read_long_horizon_development",
                              return_value={"gitHead":HEAD}),\
                 patch.object(preflight,"import_module",
                              return_value=SimpleNamespace(
                                  FRONTIER=admission.FRONTIER,
                                  verify_answer_logic_academic_admission=
                                  lambda **kwargs:payload)),\
                 patch.object(preflight,"validate_independent_stage") as verify:
                out=preflight.independently_reopen_latest_signed_stage(root)
            self.assertEqual(out["verifiedCount"],106)
            self.assertIs(out["stage"],payload)
            verify.assert_called_once_with(
                result=payload,head=HEAD,expected_count=106)

    def test_corrupt_highest_frontier_never_reverts_to_105(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            f=root/"long-horizon-development";f.mkdir()
            (f/admission.FRONTIER).write_text("broken",encoding="utf8")
            with patch.object(preflight,"read_long_horizon_development",
                              return_value={"gitHead":HEAD}),\
                 patch.object(preflight,"import_module",
                              return_value=SimpleNamespace(
                                  FRONTIER=admission.FRONTIER,
                                  verify_answer_logic_academic_admission=
                                  lambda **kwargs:{})),\
                 patch.object(preflight,"validate_independent_stage",
                              side_effect=ValueError("WRONG_HMAC_106")):
                with self.assertRaisesRegex(ValueError,"WRONG_HMAC_106"):
                    preflight.independently_reopen_latest_signed_stage(root)

    def test_original_user_source_check_without_hmac_is_not_106(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            with self.assertRaises((ValueError,OSError,FileNotFoundError)):
                admission.verify_answer_logic_academic_admission(private=root)

    def test_actual_dell_hmac_source_106_when_original_user_inputs_present(self):
        # CI has no private original instructor data and must never sign fake
        # data. On trusted Dell user machine this is an executable read-only
        # end-to-end test of the real HMAC frontier, and the source queue.
        try:
            from scripts.bosla_bsa400_continuation_supervisor import (
                PRIVATE,SOURCE,CANDIDATE,
            )
        except ImportError:
            self.skipTest("No original private owner source available")
        if not SOURCE.is_file() or not CANDIDATE.is_file() or not (
            PRIVATE/"long-horizon-development"/admission.FRONTIER).is_file():
            self.skipTest("Private original source or HMAC 106 not on CI runner")
        status=preflight.independently_reopen_latest_signed_stage(PRIVATE)
        self.assertEqual(status["verifiedCount"],106)
        signed=status["stage"]
        self.assertEqual(signed["acceptedAcademicTaskIds"][-1],TASK_ID)
        from app_generator.runtime.v3_verified_unsigned_science_selector import (
            select_original_serway_unsigned_tasks,
        )
        result=select_original_serway_unsigned_tasks(
            source_pdf=SOURCE,candidate_path=CANDIDATE,
            verified_stage=signed,current_head=status["sourceHead"])
        self.assertEqual(result["signedAcademicCount"],106)
        self.assertEqual(result["pendingAcademicCount"],323)
        self.assertEqual(result["excludedAlreadySigned"],106)
        self.assertTrue(result["firstEligible"])
        self.assertNotEqual(result["firstEligible"][0]["taskId"],TASK_ID)
        self.assertNotIn(
            TASK_ID,{task["taskId"] for task in result["firstEligible"]})


if __name__=="__main__":
    import unittest
    unittest.main()
