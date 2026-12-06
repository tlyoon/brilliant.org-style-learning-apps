"""BSA402: source-bound academic target0 receipt cannot bypass signed 89."""
from __future__ import annotations
from pathlib import Path
import json
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from app_generator.runtime import v3_mechanics_models_targets_meaning_academic_admission as a
from app_generator.runtime import v3_incremental_signed_science_progress as stages
from scripts import bosla_bsa402_target0_admission as cli

HEAD="a"*40
TASK="1"*64
HINT0="2"*64
HINT1="3"*64


def prior():
    return {
        "acceptedAcademicTaskIds":[f"{i:064x}" for i in range(1,88)]+[HINT0,HINT1],
        "mechanicsModelsHintMeaningReceiptSha256":"4"*64,
    }


def fake_full():
    return {
        "tasks":[{
            "taskId":TASK,
            "sourceHintTaskIds":[HINT0,HINT1],
            "academicTaskAccepted":False,
        }],
        "physicsControl":{"sourceBoundEnergyConversionModels":2},
    }


class Target0SignedAcademicGate(TestCase):
    def test_only_signed_prior_89_plus_new_canonical_id_can_advance_90(self):
        out=a._receipt_body(
            ready={"gitHead":HEAD,"proposalSha256":"5"*64},
            v36={"integritySha256":"6"*64},
            part={"integritySha256":"7"*64},full=fake_full(),
            prior=prior(),audit_sha="8"*64)
        self.assertEqual(out["totalAcademicTaskAcceptances"],90)
        self.assertEqual(out["fullAcademicTasksStillOpen"],339)
        self.assertEqual(out["newIndependentlyAdmittedAcademicTasks"],1)
        self.assertFalse(out["publicationAuthorized"])
        self.assertEqual(out["newProviderCalls"],0)
        self.assertEqual(out["previousAcademicTaskIds"][-2:],[HINT0,HINT1])
        self.assertEqual(out["newTargetMeaningProof"]["taskId"],TASK)
        frontier=a._frontier_body({"gitHead":HEAD},{
            **out,"integritySha256":"9"*64})
        self.assertEqual(frontier["cumulativeAcademicTasksAccepted"],90)
        self.assertEqual(frontier["newAcceptedTaskId"],TASK)

    def test_json_native_si_dimension_witness_is_stable_on_signed_receipt_restart(self):
        from app_generator.runtime.v3_native_release_adapter import _v6_checkpoint
        original=fake_full()
        original['tasks'][0]['localeMeanings']={
            'en':{'dimensionMLT':(1,1,-2),'physicalQuantity':'net force'},
            'ms':{'dimensionMLT':(1,1,-2),'physicalQuantity':'net force'},
            'zh':{'dimensionMLT':(1,1,-2),'physicalQuantity':'net force'},
        }
        original['tasks'][0]['verifiedMeaning']={'dimensionMLT':(1,1,-2)}
        def body():
            return a._receipt_body(
                ready={'gitHead':HEAD,'proposalSha256':'5'*64},
                v36={'integritySha256':'6'*64},
                part={'integritySha256':'7'*64},full=original,
                prior=prior(),audit_sha='8'*64)
        witness=body()
        self.assertEqual(json.loads(json.dumps(witness)),witness)
        self.assertEqual(witness['newTargetMeaningProof']['localeMeanings']['zh']['dimensionMLT'],[1,1,-2])
        with TemporaryDirectory() as td:
            path=Path(td)/'owner-private-signature.json'
            first=_v6_checkpoint(path,witness)
            existing_bytes=path.read_bytes()
            second=_v6_checkpoint(path,body())
            self.assertEqual(first,second)
            self.assertEqual(existing_bytes,path.read_bytes())
            self.assertEqual(first['integritySha256'],json.loads(existing_bytes)['integritySha256'])

    def test_corrupt_existing_private_receipt_cannot_be_replaced_on_retry(self):
        from app_generator.runtime.v3_native_release_adapter import _v6_checkpoint
        original=fake_full()
        original['tasks'][0]['verifiedMeaning']={'dimensionMLT':(1,1,-2)}
        body=a._receipt_body(
            ready={'gitHead':HEAD,'proposalSha256':'5'*64},
            v36={'integritySha256':'6'*64},
            part={'integritySha256':'7'*64},full=original,
            prior=prior(),audit_sha='8'*64)
        with TemporaryDirectory() as td:
            path=Path(td)/'owner-private-signature.json'
            _v6_checkpoint(path,body)
            content=json.loads(path.read_text(encoding='utf8'))
            content['newTargetMeaningProof']['taskId']='f'*64
            path.write_text(json.dumps(content),encoding='utf8')
            untrusted=path.read_bytes()
            with self.assertRaisesRegex(ValueError,'V3_NATIVE_ADAPTER_V6_CHECKPOINT_CHANGED'):
                _v6_checkpoint(path,body)
            self.assertEqual(path.read_bytes(),untrusted)

    def test_missing_inconsistent_or_duplicate_predecessor_blocks_signature(self):
        p=prior()
        variants=[
            {**p,"acceptedAcademicTaskIds":p["acceptedAcademicTaskIds"][:-1]},
            {**p,"acceptedAcademicTaskIds":p["acceptedAcademicTaskIds"][:-1]+[p["acceptedAcademicTaskIds"][-2]]},
        ]
        for old in variants:
            with self.subTest(old=old):
                with self.assertRaisesRegex(ValueError,"PRIOR_89"):
                    a._receipt_body(
                        ready={"gitHead":HEAD},v36={"integritySha256":"a"*64},
                        part={"integritySha256":"b"*64},
                        full=fake_full(),prior=old,audit_sha="c"*64)
        wrong=fake_full()
        wrong["tasks"][0]["sourceHintTaskIds"]=[HINT1,HINT0]
        with self.assertRaisesRegex(ValueError,"PRIOR_89"):
            a._receipt_body(
                ready={"gitHead":HEAD},v36={"integritySha256":"a"*64},
                part={"integritySha256":"b"*64},
                full=wrong,prior=p,audit_sha="c"*64)
        duplicate=fake_full()
        duplicate["tasks"][0]["taskId"]=HINT1
        with self.assertRaisesRegex(ValueError,"PRIOR_89"):
            a._receipt_body(
                ready={"gitHead":HEAD},v36={"integritySha256":"a"*64},
                part={"integritySha256":"b"*64},
                full=duplicate,prior=p,audit_sha="c"*64)

    def test_no_signed_current_owner_checkout_cannot_admit(self):
        with TemporaryDirectory() as temp:
            with self.assertRaises((ValueError,OSError,KeyError)):
                a.admit_target0(private=Path(temp))

    def test_existing_invalid_receipt_cannot_be_silently_overwritten(self):
        with TemporaryDirectory() as temp:
            root=Path(temp)
            file=root/"long-horizon-development"/a._FRONTIER
            file.parent.mkdir(parents=True)
            file.write_text("corrupt receipt",encoding="utf8")
            with self.assertRaises((ValueError,OSError)):
                a.admit_target0(private=root)
            self.assertEqual(file.read_text(encoding="utf8"),"corrupt receipt")

    def test_full_progress_registry_requires_new_ninety_verified_stage(self):
        historic = [entry for entry in stages.STAGES if entry[0] <= 105]
        self.assertEqual(historic[15][0],90)
        self.assertEqual(historic[15][3],"verify_target0")
        self.assertEqual(historic[16][0],89)
        self.assertEqual(historic[17][0],88)

    def test_cli_must_be_previously_ci_gated_and_live_master_authenticated(self):
        with patch.object(cli.g,"bootstrap",side_effect=cli.g.GateStop(
                "BSA396_LIVE_DRIVE_METADATA_ATTESTATION_REQUIRED")):
            self.assertEqual(cli.main([
                "--master","none","--live-sha","0"*64,
                "--live-revision","bad","--private-root","missing","--admit",
            ]),3)
        with patch.object(cli.g,"bootstrap",return_value={
             "git":{"branch":"","localSha":HEAD,"mainSha":HEAD}}):
            self.assertEqual(cli.main([
                "--master","none","--live-sha","1"*64,
                "--live-revision","test","--private-root","missing","--admit",
            ]),3)

    def test_no_admission_or_verify_mode_defaults_to_fail_closed(self):
        self.assertEqual(cli.main([
            "--master","none","--live-sha","1"*64,
            "--live-revision","test","--private-root","missing",
        ]),3)
