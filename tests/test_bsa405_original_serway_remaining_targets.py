"""BSA405: genuine independent original Serway target1/target2 admissions."""
from __future__ import annotations

import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from app_generator.runtime import (
    v3_mechanics_models_remaining_targets_admission as a,
    v3_incremental_signed_science_progress as stages,
)
from scripts import bosla_bsa405_remaining_targets_admission as cli

H="a"*40
TARGET0="b"*64
TARGET1="c"*64
TARGET2="d"*64
SIGNED_TARGET0="e"*64
SIGNED_TARGET1="f"*64
FIRST_HINT="1"*64
SECOND_HINT="2"*64


def _prior(index:int)->dict:
    ids=[f"{x:064x}" for x in range(1,88)]
    ids.extend((FIRST_HINT,SECOND_HINT,TARGET0))
    if index==2:
        ids.append(TARGET1)
    return {
        "acceptedAcademicTaskIds":ids,
        a._TARGET0_KEY if index==1 else a._READBACK_RECEIPT_KEY1:
            SIGNED_TARGET0 if index==1 else SIGNED_TARGET1,
    }


def _source()->tuple:
    tasks=[]
    for i,ident in enumerate((TARGET0,TARGET1,TARGET2)):
        tasks.append({
            "taskId":ident,
            "sourceHintTaskIds":[FIRST_HINT,SECOND_HINT],
            "activityId":a._ACTIVITY,
            "surfacePath":a._PATHS[i],
            "kind":a._KIND,
            "academicTaskAccepted":False,
            "publicationAuthorized":False,
            "localeMeanings":{
                lang:{"dimensionMLT": (1,1,-1) if i==1 else (1,2,-2)}
                for lang in ("en","ms","zh")
            },
        })
    return (
        None,
        {"integritySha256":"3"*64},
        {"integritySha256":"4"*64},
        {"tasks":tasks,"physicsControl":{"momentum":["6","-9/2"]}},
        {"integritySha256":"5"*64},
    )


class RemainingSerwayTargetAdmissions(TestCase):
    def _body(self,index:int,prior:dict|None=None,source:tuple|None=None):
        return a._body(
            index=index,
            ready={"gitHead":H,"proposalSha256":"7"*64},
            prior=prior or _prior(index),
            source=source or _source(),
        )

    def test_first_remaining_proof_has_exactly_91_and_338_pending(self):
        receipt=self._body(1)
        self.assertEqual(receipt["totalAcademicTaskAcceptances"],91)
        self.assertEqual(receipt["fullAcademicTasksStillOpen"],338)
        self.assertEqual(receipt["newTargetMeaningProof"]["taskId"],TARGET1)
        self.assertEqual(receipt["previousAcademicTaskIds"][-1],TARGET0)
        self.assertEqual(receipt["newIndependentlyAdmittedAcademicTasks"],1)
        self.assertEqual(receipt["previousSignedReceiptSha256"],SIGNED_TARGET0)
        self.assertFalse(receipt["publicationAuthorized"])
        self.assertEqual(receipt["newProviderCalls"],0)
        self.assertEqual(
            self._frontier(1,receipt)["cumulativeAcademicTasksAccepted"],91)

    def test_second_remaining_proof_follows_genuine_91_receipt_only(self):
        receipt=self._body(2)
        self.assertEqual(receipt["totalAcademicTaskAcceptances"],92)
        self.assertEqual(receipt["fullAcademicTasksStillOpen"],337)
        self.assertEqual(receipt["newTargetMeaningProof"]["taskId"],TARGET2)
        self.assertEqual(receipt["previousAcademicTaskIds"][-2:],
                         [TARGET0,TARGET1])
        self.assertEqual(receipt["previousSignedReceiptSha256"],SIGNED_TARGET1)
        self.assertEqual(
            self._frontier(2,receipt)["cumulativeAcademicTasksAccepted"],92)

    def _frontier(self,index,receipt):
        return a._frontier_body(
            index=index,ready={"gitHead":H,"proposalSha256":"7"*64},
            receipt={**receipt,"integritySha256":"6"*64})

    def test_json_native_meaning_witness_survives_immutable_round_trip(self):
        for index in (1,2):
            receipt=self._body(index)
            self.assertEqual(json.loads(json.dumps(receipt)),receipt)
            self.assertIsInstance(
                receipt["newTargetMeaningProof"]["localeMeanings"]["en"]
                ["dimensionMLT"],list)

    def test_forged_or_incomplete_previous_90_or_91_is_rejected(self):
        for index in (1,2):
            prev=_prior(index)
            candidates=[
                {**prev,"acceptedAcademicTaskIds":
                 prev["acceptedAcademicTaskIds"][:-1]},
                {**prev,"acceptedAcademicTaskIds":
                 prev["acceptedAcademicTaskIds"][:-1]
                 +[prev["acceptedAcademicTaskIds"][-2]]},
                {**prev,"acceptedAcademicTaskIds":
                 prev["acceptedAcademicTaskIds"][:-1]+["a"*64]},
            ]
            for fake in candidates:
                with self.subTest(index=index,adversarial=fake):
                    with self.assertRaisesRegex(ValueError,"CHAIN_OR_TARGET"):
                        self._body(index,prior=fake)

    def test_wrong_target_meaning_or_source_link_is_rejected(self):
        for index in (1,2):
            for corruption in ("taskId","surfacePath","sourceHintTaskIds",
                               "academicTaskAccepted","activityId","kind"):
                source=list(_source())
                source[3]=json.loads(json.dumps(source[3]))
                task=source[3]["tasks"][index]
                task[corruption]={
                    "taskId":TARGET0,
                    "surfacePath":a._PATHS[(index+1)%3],
                    "sourceHintTaskIds":[SECOND_HINT,FIRST_HINT],
                    "academicTaskAccepted":True,
                    "activityId":"forged-other-activity",
                    "kind":"SOURCE_FIDELITY",
                }[corruption]
                with self.subTest(index=index,corruption=corruption):
                    with self.assertRaisesRegex(ValueError,"CHAIN_OR_TARGET"):
                        self._body(index,source=tuple(source))

    def test_missing_or_corrupt_private_source_refuses_unverified_admission(self):
        for index in (1,2):
            with TemporaryDirectory() as td:
                private=Path(td)
                admit=a.admit_target1 if index==1 else a.admit_target2
                with self.assertRaises((ValueError,KeyError,OSError)):
                    admit(private=private)
                root=private/"long-horizon-development"
                root.mkdir(exist_ok=True)
                frontier=root/a._CONFIG[index]["frontier"]
                frontier.write_text("tampered",encoding="utf8")
                with self.assertRaises((ValueError,KeyError,OSError)):
                    admit(private=private)
                self.assertEqual(frontier.read_text(encoding="utf8"),"tampered")

    def test_both_new_stages_are_descending_and_distinct(self):
        historic = [entry for entry in stages.STAGES if entry[0] <= 105]
        self.assertEqual([r[0] for r in historic[10:17]],[95,94,93,92,91,90,89])
        self.assertEqual([r[3] for r in historic[13:16]],
                         ["verify_target2","verify_target1","verify_target0"])
        self.assertNotEqual(a._FRONTIER1,a._FRONTIER2)

    def test_cli_fails_closed_without_live_contract_and_current_head_ci(self):
        with patch.object(cli.g,"bootstrap",side_effect=cli.g.GateStop(
                "BSA396_LIVE_DRIVE_METADATA_ATTESTATION_REQUIRED")):
            for index in (1,2):
                self.assertEqual(cli.main([
                    "--master","none","--live-sha","0"*64,
                    "--live-revision","test","--private-root","missing",
                    "--target",str(index),"--admit",
                ]),3)
        with patch.object(cli.g,"bootstrap",return_value={
            "git":{"branch":"main","localSha":H,"mainSha":H}
        }):
            self.assertEqual(cli.main([
                "--master","none","--live-sha","0"*64,
                "--live-revision","test","--private-root","missing",
                "--target","1","--admit",
            ]),3)
