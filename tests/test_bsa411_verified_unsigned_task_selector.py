"""BSA411: independently revalidated queue excludes already signed tasks.

Regression for the 6 Dec duplicate-selection failure: three valid source
candidates were mistakenly selected after their queue IDs were signed.
"""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from app_generator.runtime.v3_verified_unsigned_science_selector import (
    select_unsigned_science_tasks, select_original_serway_unsigned_tasks,
)
from app_generator.validation.full_semantic_proof_queue import (
    plan_full_semantic_proofs,
)
from app_generator.validation.section91_formal_physics import _SOURCE_SHA


def _package(*, quarantined=False):
    return {"activities": [{
        "id": ("act-int-09-mechanics-models-match" if quarantined else
               "act-mcq-04-two-particle-opposite-momentum"),
        "type": "interactive",
        "prompt": {"en": "Momentum", "ms": "Momentum", "zh": "动量"},
        **({"prerequisiteRecovery": {
            "prompt":{"en":"Second law","ms":"Hukum kedua","zh":"牛顿第二定律"}
        }} if quarantined else {}),
    }]}


def _stage(ids):
    return {
        "status":"BSA411_SOURCE_BOUND_REVERIFIED",
        "currentGitHead":"a"*40,
        "independentlyAcceptedAcademicTasks":len(ids),
        "fullAcademicTasksStillOpen":429-len(ids),
        "acceptedAcademicTaskIds":list(ids),
        "completeAcademicProofGatesStillOpen":90,
        "fullAcademicActivityPASS":0,
        "publicationAuthorized":False,
        "newProviderCalls":0,
    }


class BSA411RejectRepeatSelection(TestCase):
    def test_signed_ids_are_excluded_even_if_source_proof_would_be_valid(self):
        package=_package()
        queue=plan_full_semantic_proofs(package=package,source_sha256=_SOURCE_SHA)
        self.assertEqual(queue["taskCount"],4)
        signed=[queue["tasks"][1]["taskId"],queue["tasks"][2]["taskId"]]
        result=select_unsigned_science_tasks(
            package=package,source_sha=_SOURCE_SHA,verified_stage=_stage(signed),
            current_head="a"*40, expected_task_count=4)
        self.assertEqual(result["signedAcademicCount"],2)
        self.assertEqual(result["pendingAcademicCount"],2)
        self.assertEqual(result["excludedAlreadySigned"],2)
        self.assertEqual(result["eligibleNotYetIndependentlyProven"],2)
        self.assertFalse({t["taskId"] for t in result["firstEligible"]}&set(signed))
        self.assertFalse(result["academicAcceptanceAdvanced"])
        for task in signed:
            with self.subTest(task=task):
                with self.assertRaisesRegex(ValueError,"ALREADY_SIGNED"):
                    select_unsigned_science_tasks(
                        package=package,source_sha=_SOURCE_SHA,
                        verified_stage=_stage(signed),current_head="a"*40,
                        expected_task_count=4,requested_task_ids=(task,))

    def test_quarantined_prerequisite_is_not_authorized_by_queue_presence(self):
        package=_package(quarantined=True)
        queue=plan_full_semantic_proofs(package=package,source_sha256=_SOURCE_SHA)
        self.assertEqual(queue["taskCount"],6)
        signed=[queue["tasks"][0]["taskId"]]
        result=select_unsigned_science_tasks(
            package=package,source_sha=_SOURCE_SHA,verified_stage=_stage(signed),
            current_head="a"*40,expected_task_count=6)
        self.assertEqual(result["pendingAcademicCount"],5)
        self.assertEqual(result["quarantinedCount"],2)
        self.assertEqual(result["eligibleNotYetIndependentlyProven"],3)
        self.assertTrue(all(x["surfacePath"]=="prerequisiteRecovery/prompt"
                            for x in result["quarantined"]))
        for task in result["quarantined"]:
            with self.assertRaisesRegex(ValueError,"QUARANTINED"):
                select_unsigned_science_tasks(
                    package=package,source_sha=_SOURCE_SHA,
                    verified_stage=_stage(signed),current_head="a"*40,
                    expected_task_count=6,requested_task_ids=(task["taskId"],))

    def test_forged_signed_or_unverified_frontier_cannot_select_tasks(self):
        package=_package()
        queue=plan_full_semantic_proofs(package=package,source_sha256=_SOURCE_SHA)
        ids=[queue["tasks"][0]["taskId"]]
        for mutation in (
            {"acceptedAcademicTaskIds":["f"*64]},
            {"acceptedAcademicTaskIds":ids*2},
            {"publicationAuthorized":True},
            {"newProviderCalls":1},
            {"currentGitHead":"b"*40},
            {"status":"READY_NOT_REVERIFIED"},
            {"fullAcademicActivityPASS":1},
        ):
            with self.subTest(mutation=mutation):
                stage={**_stage(ids),**mutation}
                with self.assertRaises(ValueError):
                    select_unsigned_science_tasks(
                        package=package,source_sha=_SOURCE_SHA,
                        verified_stage=stage,current_head="a"*40,
                        expected_task_count=4)

    def test_mutated_candidate_or_source_file_denied_without_side_effect(self):
        with TemporaryDirectory() as temp:
            root=Path(temp)
            pdf=root/"source.pdf"
            candidate=root/"candidate.json"
            pdf.write_bytes(b"not the original Serway PDF")
            candidate.write_text("{}",encoding="utf8")
            with self.assertRaisesRegex(ValueError,"ORIGINAL_INSTRUCTOR_SOURCE"):
                select_original_serway_unsigned_tasks(
                    source_pdf=pdf,candidate_path=candidate,
                    verified_stage=_stage(["f"*64]),current_head="a"*40)

    def test_unknown_ids_and_wrong_queue_size_are_never_accepted(self):
        package=_package()
        q=plan_full_semantic_proofs(package=package,source_sha256=_SOURCE_SHA)
        stage=_stage([q["tasks"][0]["taskId"]])
        with self.assertRaisesRegex(ValueError,"CANONICAL_TASK_QUEUE"):
            select_unsigned_science_tasks(
                package=package,source_sha=_SOURCE_SHA,verified_stage=stage,
                current_head="a"*40,expected_task_count=429)
        with self.assertRaisesRegex(ValueError,"QUARANTINED_OR_UNKNOWN"):
            select_unsigned_science_tasks(
                package=package,source_sha=_SOURCE_SHA,verified_stage=stage,
                current_head="a"*40,expected_task_count=4,
                requested_task_ids=("a"*64,))
        with self.assertRaisesRegex(ValueError,"INVALID_REQUESTED_TASK"):
            select_unsigned_science_tasks(
                package=package,source_sha=_SOURCE_SHA,verified_stage=stage,
                current_head="a"*40,expected_task_count=4,
                requested_task_ids=("not-sha",))
