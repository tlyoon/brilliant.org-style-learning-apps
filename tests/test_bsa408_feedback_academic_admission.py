"""BSA408 source-science HMAC admission for four distinct feedback/logic tasks.

This test is only ready to execute after BSA406 main has integrated the
verified 93/94/95 predecessor module and the BSA408 worktree is rebased.
"""
from __future__ import annotations
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import json
from unittest import TestCase
from unittest.mock import patch

from app_generator.runtime import (
    v3_mechanics_models_feedback_academic_admission as owner,
    v3_incremental_signed_science_progress as stages,
)
from scripts import bosla_bsa408_feedback_admission as cli

HEAD="a"*40
_TASK_IDS=[
    "43cd6356024ade0c546cab3c69968f51bdd95702e2a68e8789aa7cb8d1a82a1f",
    "24c8a4e3e860b25d0328ac1bb185484177ee3b0eb598373af9b1e3346eba8b96",
    "0c3451fd57eef20eeef78b14710269a9b66674dcde6bffe32b5557b55994566a",
    "38d73231bafc48572970c8594d56032b60198e84c69d1faba6bd9a84ac760bc5",
]


def _prior(index:int):
    prev=[f"{i:064x}" for i in range(1,96)]+_TASK_IDS[:index]
    assert len(prev)==95+index
    return {
        "acceptedAcademicTaskIds":prev,
        owner._CONFIG[index]["previousKey"]:"e"*64,
    }


def _src():
    tasks=[]
    for i in range(4):
        tasks.append({
            "taskId":_TASK_IDS[i],
            "kind":owner._TASK_KINDS[i%2],
            "activityId":owner._ACTIVITY,
            "surfacePath":owner._SURFACES[i//2],
            "localeMeanings":{k:{"dimensionMLT":(1,1,-2)}
                              for k in ("en","ms","zh")},
            "academicTaskAccepted":False,
            "publicationAuthorized":False,
        })
    return (None,
            {"integritySha256":"1"*64},
            {"integritySha256":"2"*64},
            {"tasks":tasks,"independentPhysics":{"kineticEnergy":"75/4"},
             "sourceItemTaskIds":[f"{i:064x}" for i in range(93,96)]},
            {"integritySha256":"3"*64})


class BSA408SignedFeedbackAcademicProofs(TestCase):
    def test_all_four_sequential_unique_task_counts_and_immutable_json(self):
        for i in range(4):
            body=owner._body(
                index=i,ready={"gitHead":HEAD,"proposalSha256":"4"*64},
                previous=_prior(i),source=_src())
            cfg=owner._CONFIG[i]
            self.assertEqual(body["totalAcademicTaskAcceptances"],96+i)
            self.assertEqual(body["fullAcademicTasksStillOpen"],333-i)
            self.assertEqual(body["newOriginalFeedbackMeaning"]["taskId"],
                             _TASK_IDS[i])
            self.assertEqual(body["newIndependentlyAdmittedAcademicTasks"],1)
            self.assertEqual(json.loads(json.dumps(body)),body)
            self.assertFalse(body["publicationAuthorized"])
            self.assertEqual(body["newProviderCalls"],0)
            self.assertEqual(owner._frontier_body(
                i,{"gitHead":HEAD,"proposalSha256":"4"*64},
                {**body,"integritySha256":"5"*64}
            )["cumulativeAcademicTasksAccepted"],96+i)

    def test_ci_review_manifest_is_valid_on_actual_repository(self):
        from scripts import bosla_portable_review_gate as review
        root=Path(__file__).resolve().parents[1]
        reviewed=review.validate_review_manifest(
            root,"docs/code_pr_manifests/BSA408-original-Serway-feedback-meaning-96-99.json")
        self.assertEqual(reviewed["status"],"BSA396_REVIEW_MANIFEST_VERIFIED")
        self.assertEqual(reviewed["changeId"],
                         "BSA408-original-serway-feedback-meaning-96-99")

    def test_four_next_source_stages_are_descending_independent_proof_only(self):
        historic = [entry for entry in stages.STAGES if entry[0] <= 105]
        self.assertEqual([x[0] for x in historic[6:12]],[99,98,97,96,95,94])
        self.assertEqual([x[3] for x in historic[6:10]],[
            "verify_feedback3","verify_feedback2",
            "verify_feedback1","verify_feedback0"])
        self.assertEqual(len({owner._CONFIG[i]["frontier"] for i in range(4)}),4)

    def test_wrong_95_to_98_predecessor_reuse_and_drift_rejected(self):
        for i in range(4):
            original=_prior(i)
            bads=[
                original["acceptedAcademicTaskIds"][:-1],
                original["acceptedAcademicTaskIds"][:-1]+[
                    original["acceptedAcademicTaskIds"][-2]],
                original["acceptedAcademicTaskIds"][:-1]+["f"*64],
            ]
            for prior in bads:
                with self.subTest(i=i,prior=prior):
                    with self.assertRaisesRegex(ValueError,"PREVIOUS_SIGNED_CHAIN"):
                        owner._body(
                            index=i,ready={"gitHead":HEAD,
                                           "proposalSha256":"4"*64},
                            previous={**original,"acceptedAcademicTaskIds":prior},
                            source=_src())
            for key,bad in (
                ("taskId",original["acceptedAcademicTaskIds"][-1]),
                ("surfacePath","interaction/targets/0/label"),
                ("kind","VISUAL_COVERAGE_NEEDS_SOURCE"),
                ("academicTaskAccepted",True),
                ("publicationAuthorized",True),
            ):
                source=list(_src())
                source[3]=deepcopy(source[3])
                source[3]["tasks"][i][key]=bad
                with self.subTest(i=i,key=key):
                    with self.assertRaisesRegex(ValueError,"PREVIOUS_SIGNED_CHAIN"):
                        owner._body(
                            index=i,ready={"gitHead":HEAD,
                                           "proposalSha256":"4"*64},
                            previous=original,source=tuple(source))

    def test_corrupt_signed_frontier_cannot_be_overwritten(self):
        for i in range(4):
            with TemporaryDirectory() as td:
                private=Path(td)
                with self.assertRaises((ValueError,KeyError,OSError)):
                    owner.admit_step(private=private,index=i)
                target=private/"long-horizon-development"/owner._CONFIG[i]["frontier"]
                target.parent.mkdir(exist_ok=True)
                target.write_text("forged HMAC",encoding="utf8")
                with self.assertRaises((ValueError,KeyError,OSError)):
                    owner.admit_step(private=private,index=i)
                self.assertEqual(target.read_text(encoding="utf8"),"forged HMAC")

    def test_cli_denies_missing_live_master_reviewed_head_or_ci(self):
        args=["--master","none","--live-sha","0"*64,
              "--live-revision","none","--private-root","none","--admit-all"]
        with patch.object(cli.governor,"bootstrap",side_effect=
                          cli.governor.GateStop("BSA396_MASTER_NOT_LIVE")):
            self.assertEqual(cli.main(args),3)
        with patch.object(cli.governor,"bootstrap",return_value={
            "git":{"branch":"main","localSha":HEAD,"mainSha":HEAD}
        }):
            self.assertEqual(cli.main(args),3)

    def test_cli_dispatches_four_actual_different_accepted_tasks(self):
        called=[]
        def verified(*,private,index):
            called.append(index)
            cfg=owner._CONFIG[index]
            return {
                "currentGitHead":HEAD,
                "batchProofOriginGitHead":HEAD,
                "independentlyAcceptedAcademicTasks":cfg["count"],
                "fullAcademicTasksStillOpen":429-cfg["count"],
                "completeAcademicProofGatesStillOpen":90,
                "fullAcademicActivityPASS":0,
                "publicationAuthorized":False,
                "newProviderCalls":0,
                cfg["key"]:"c"*64,
            }
        with (patch.object(cli.governor,"bootstrap",return_value={
                 "git":{"branch":"feature/valid-reviewed-head",
                        "localSha":HEAD,"mainSha":"b"*40}}),
              patch.object(cli,"exact_hosted_ci"),
              patch.object(cli,"read_long_horizon_development",
                           return_value={"gitHead":HEAD}),
              patch.object(cli,"admit_step",side_effect=verified)):
            self.assertEqual(cli.main([
                "--master","none","--live-sha","0"*64,
                "--live-revision","none","--private-root","none","--admit-all",
            ]),0)
        self.assertEqual(called,[0,1,2,3])
