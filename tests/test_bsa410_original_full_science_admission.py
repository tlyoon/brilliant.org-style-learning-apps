"""BSA410 exact 101->102->103->104 original source-bound admission gates.

Requires BSA409 branch merged and this worktree rebased before execution.
"""
from __future__ import annotations

from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from app_generator.runtime import (
    v3_mechanics_models_prompt_hints_full_academic_admission as owner,
    v3_incremental_signed_science_progress as stages,
)
from scripts import bosla_bsa410_full_hint_admission as cli

_HEAD="a"*40
_PREFIX=[f"{n:064x}" for n in range(1,90)]
_TARGET=[f"{n:064x}" for n in range(90,93)]
_ITEMS=[f"{n:064x}" for n in range(93,96)]
_FEEDBACK=[f"{n:064x}" for n in range(96,100)]
_ACCESS=[f"{n:064x}" for n in range(100,102)]
_FULL=[
 "25f813927ab17f3d2907bed37346322bc33447eadac6682031ad5c1309c9d043",
 "f1ae307f1283f125300487f8f64e3a468010f88eff6726e03963f02430873eec",
 "75e98dd9a3d04bd7b79dc5dbb3d21fbe959ea33e3047ae8db48c6377787db543",
]


def _previous(index:int)->dict:
    ids=[*_PREFIX,*_TARGET,*_ITEMS,*_FEEDBACK,*_ACCESS,*_FULL[:index]]
    assert len(ids)==101+index
    return {
        "acceptedAcademicTaskIds":ids,
        owner._CONFIG[index]["previousKey"]:"e"*64,
    }


def _source()->tuple:
    tasks=[{
        "taskId":_FULL[i],"activityId":owner._ACTIVITY,
        "kind":owner._KIND,"surfacePath":owner._PATHS[i],
        "academicTaskAccepted":False,"publicationAuthorized":False,
        "localeMeanings":{
            lang:{"netForceEqualsDpDt":True} for lang in ("en","ms","zh")},
    } for i in range(3)]
    accessible={
        "priorTargetTaskIds":_TARGET,
        "priorItemTaskIds":_ITEMS,
        "tasks":[{"taskId":r} for r in _ACCESS],
        "blockedUnrelatedPrerequisite":{
            "academicAcceptanceAuthorized":False,
            "declaredPrerequisiteId":"newtons-third-law",
        },
    }
    feedback={"tasks":[{"taskId":r} for r in _FEEDBACK]}
    return (
        None,
        {"integritySha256":"1"*64},
        {"integritySha256":"2"*64},
        {"tasks":tasks,"independentPhysics":{"netForce":["-3","1/2"]}},
        accessible,feedback,{"integritySha256":"3"*64},
    )


class BSA410ThreeTrueOriginalAcademicGates(TestCase):
    def test_sequential_distinct_102_103_104_json_native_and_source_bound(self):
        for index in range(3):
            r=owner._body(
                index=index,
                ready={"gitHead":_HEAD,"proposalSha256":"7"*64},
                previous=_previous(index),source=_source())
            self.assertEqual(r["totalAcademicTaskAcceptances"],102+index)
            self.assertEqual(r["fullAcademicTasksStillOpen"],327-index)
            self.assertEqual(r["newOriginalFullScientificMeaning"]["taskId"],
                             _FULL[index])
            self.assertEqual(r["newIndependentlyAdmittedAcademicTasks"],1)
            self.assertEqual(json.loads(json.dumps(r)),r)
            self.assertFalse(r["publicationAuthorized"])
            self.assertEqual(r["newProviderCalls"],0)
            self.assertTrue(r["unrelatedPrerequisiteQuarantined"])
            front=owner._frontier_body(
                index,{"gitHead":_HEAD,"proposalSha256":"7"*64},
                {**r,"integritySha256":"8"*64})
            self.assertEqual(front["cumulativeAcademicTasksAccepted"],102+index)

    def test_missing_or_forged_101_to_103_predecessor_and_source_roles_rejected(self):
        for index in range(3):
            original=_previous(index)
            old=original["acceptedAcademicTaskIds"]
            for corrupted in (
                old[:-1],
                old[:-1]+[old[-2]],
                old[:89]+["b"*64]+old[90:],
            ):
                with self.subTest(index=index,corrupt=corrupted[-3:]):
                    with self.assertRaisesRegex(ValueError,"PREDECESSOR_OR_SCIENCE"):
                        owner._body(
                            index=index,
                            ready={"gitHead":_HEAD,"proposalSha256":"7"*64},
                            previous={**original,"acceptedAcademicTaskIds":corrupted},
                            source=_source())
            for field,value in (
                ("taskId",old[-1]),
                ("kind","TRILINGUAL_MEANING_EQUIVALENCE"),
                ("surfacePath","prerequisiteRecovery/prompt"),
                ("academicTaskAccepted",True),
                ("publicationAuthorized",True),
            ):
                src=list(_source())
                src[3]=deepcopy(src[3])
                src[3]["tasks"][index][field]=value
                with self.subTest(index=index,field=field):
                    with self.assertRaisesRegex(ValueError,"PREDECESSOR_OR_SCIENCE"):
                        owner._body(
                            index=index,ready={"gitHead":_HEAD,
                                                "proposalSha256":"7"*64},
                            previous=original,source=tuple(src))

    def test_corrupt_existing_private_receipt_cannot_be_overwritten(self):
        for index in range(3):
            with TemporaryDirectory() as td:
                private=Path(td)
                with self.assertRaises((ValueError,KeyError,OSError)):
                    owner.admit_step(private=private,index=index)
                frontier=private/"long-horizon-development"/owner._CONFIG[index]["frontier"]
                frontier.parent.mkdir(exist_ok=True)
                frontier.write_text("tampered",encoding="utf8")
                with self.assertRaises((ValueError,KeyError,OSError)):
                    owner.admit_step(private=private,index=index)
                self.assertEqual(frontier.read_text(encoding="utf8"),"tampered")

    def test_distinct_science_readback_stages_precede_existing_101_and_100(self):
        historic = [entry for entry in stages.STAGES if entry[0] <= 105]
        self.assertEqual([s[0] for s in historic[1:6]],[104,103,102,101,100])
        self.assertEqual([s[3] for s in historic[1:4]],
                         ["verify_full_hint2","verify_full_hint1","verify_full_hint0"])
        self.assertEqual(len({owner._CONFIG[i]["frontier"] for i in range(3)}),3)

    def test_absent_live_master_or_unreviewed_main_denies_all_admissions(self):
        args=["--master","none","--live-sha","0"*64,
              "--live-revision","unknown","--private-root","missing",
              "--admit-all"]
        with patch.object(cli.governor,"bootstrap",side_effect=
                          cli.governor.GateStop("BSA396_MASTER_NOT_LIVE")):
            self.assertEqual(cli.main(args),3)
        with patch.object(cli.governor,"bootstrap",return_value={
            "git":{"branch":"main","localSha":_HEAD,"mainSha":_HEAD}
        }):
            self.assertEqual(cli.main(args),3)

    def test_one_cli_execution_dispatches_all_three_verified_steps_in_order(self):
        sequence=[]
        def signed(*,private,index):
            sequence.append(index)
            cfg=owner._CONFIG[index]
            return {
                "currentGitHead":_HEAD,
                "independentlyAcceptedAcademicTasks":cfg["count"],
                "fullAcademicTasksStillOpen":429-cfg["count"],
                "completeAcademicProofGatesStillOpen":90,
                "fullAcademicActivityPASS":0,
                "newProviderCalls":0,"publicationAuthorized":False,
                cfg["key"]:"c"*64,
            }
        with (patch.object(cli.governor,"bootstrap",return_value={
                 "git":{"branch":"feature/bsa410-serway-prompt-hints",
                        "localSha":_HEAD,"mainSha":"b"*40}}),
              patch.object(cli,"exact_hosted_ci"),
              patch.object(cli,"read_long_horizon_development",
                           return_value={"gitHead":_HEAD}),
              patch.object(cli,"admit_step",side_effect=signed)):
            self.assertEqual(cli.main([
                "--master","none","--live-sha","0"*64,
                "--live-revision","test","--private-root","none","--admit-all",
            ]),0)
        self.assertEqual(sequence,[0,1,2])
