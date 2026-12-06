"""BSA409 independent original Serway accessible matching trilingual science."""
from __future__ import annotations

from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from app_generator.validation import (
    section91_mechanics_models_accessibility_science_proof as science,
)
from app_generator.runtime import (
    v3_mechanics_models_accessibility_academic_admission as owner,
    v3_incremental_signed_science_progress as stages,
)
from scripts import bosla_bsa409_accessibility_admission as cli

_HEAD="a"*40
_ORIGINAL=Path("G:/My Drive/Serway/Serway_8_14/9/9.1/source.pdf")
_CANDIDATE=Path.home()/"BoslaDevelopment/private/V20_FROZEN_CANDIDATE_LOCAL_TEST_ONLY.json"
_PREFIX=[f"{i:064x}" for i in range(1,90)]
_TARGET=[f"{i:064x}" for i in range(90,93)]
_ITEMS=[f"{i:064x}" for i in range(93,96)]
_FEEDBACK=[f"{i:064x}" for i in range(96,100)]
_ACCESS=[
    "5975e2968c3bf949cc6c8c0d034012ec16531ac2d5381f2c6e504693abb0b846",
    "1f21f8fb6ea964bcb66db9ee92bea94d5973cd01aafd83c9b04ca2923bce78a2",
]
_PLACEMENTS=[
    {"itemId":"item-rate-of-change","targetId":"target-force"},
    {"itemId":"item-vector-no-transform","targetId":"target-momentum"},
    {"itemId":"item-scalar-transforms","targetId":"target-energy"},
]


def _prior(i:int)->dict:
    ids=[*_PREFIX,*_TARGET,*_ITEMS,*_FEEDBACK,*_ACCESS[:i]]
    assert len(ids)==99+i
    return {
        "acceptedAcademicTaskIds":ids,
        owner._CONFIG[i]["previousKey"]:"f"*64,
    }


def _source()->tuple:
    tasks=[{
        "taskId":_ACCESS[i],
        "activityId":science._ACTIVITY,
        "kind":science._KINDS[i],
        "surfacePath":science._SURFACE,
        "academicTaskAccepted":False,
        "publicationAuthorized":False,
        "localeMeanings":{
            lang:{"matchingThreeCategories":True}
            for lang in science._LOCALES},
    } for i in range(2)]
    feedback={"tasks":[{"taskId":x} for x in _FEEDBACK]}
    proof={
        "tasks":tasks,
        "independentPhysics":{"netForce":["-3","1/2"]},
        "priorTargetTaskIds":_TARGET,
        "priorItemTaskIds":_ITEMS,
        "blockedUnrelatedPrerequisite":{
            "activityId":science._ACTIVITY,
            "declaredPrerequisiteId":"newtons-third-law",
            "textAddressesLaw":"newtons-second-law",
            "academicAcceptanceAuthorized":False,
        },
    }
    return (
        None,{"integritySha256":"1"*64},
        {"integritySha256":"2"*64},
        proof,feedback,{"integritySha256":"3"*64},
    )


class OriginalAccessibilityScience(TestCase):
    def test_real_source_trilingual_and_distinct_two_canonical_tasks(self):
        if not _ORIGINAL.is_file() or not _CANDIDATE.is_file():
            self.skipTest("original selected owner Serway PDF and frozen V20 unavailable")
        r=science.independently_prove_mechanics_accessibility(
            source_pdf=_ORIGINAL,candidate_path=_CANDIDATE)
        self.assertEqual(r["taskIds"],_ACCESS)
        self.assertEqual(r["taskCount"],2)
        self.assertEqual(r["sourceSha256"],science._SOURCE_SHA)
        self.assertEqual(r["candidateSha256"],science._CANDIDATE_SHA)
        self.assertEqual(r["newAcademicAdmissions"],0)
        self.assertFalse(r["publicationAuthorized"])
        self.assertFalse(r["academicAcceptanceAdvanced"])
        self.assertEqual(r["newProviderCalls"],0)
        self.assertEqual(r["independentPhysics"]["kineticEnergy"],"75/4")
        self.assertFalse(r["blockedUnrelatedPrerequisite"][
            "academicAcceptanceAuthorized"])

    def test_english_malay_chinese_category_means_exact_three_physical_roles(self):
        targets=[{"id":tid,"label":dict(labels)}
                 for tid,labels in science._TARGETS]
        labels=deepcopy(science._EXACT)
        m=science.independently_interpret_accessibility(
            labels,targets,deepcopy(_PLACEMENTS))
        self.assertEqual(set(m),set(science._LOCALES))
        self.assertEqual(m["en"],m["ms"])
        self.assertEqual(m["en"],m["zh"])
        self.assertTrue(all(m["en"].values()))

    def test_negative_missing_or_wrong_category_language_or_placement(self):
        targets=[{"id":tid,"label":dict(labels)}
                 for tid,labels in science._TARGETS]
        for lang in science._LOCALES:
            changed=deepcopy(science._EXACT)
            changed[lang]+=" incorrect fourth mechanics category"
            with self.subTest(locale=lang):
                with self.assertRaisesRegex(ValueError,"TRANSLATION_CHANGED"):
                    science.independently_interpret_accessibility(
                        changed,targets,deepcopy(_PLACEMENTS))
        for index in range(3):
            wrong=deepcopy(targets)
            wrong[index]["label"]["en"]="Wrong force and energy category"
            with self.subTest(target=index):
                with self.assertRaisesRegex(ValueError,"SOURCE_TARGETS_CHANGED"):
                    science.independently_interpret_accessibility(
                        deepcopy(science._EXACT),wrong,deepcopy(_PLACEMENTS))
        wrong=deepcopy(_PLACEMENTS)
        wrong[0]["targetId"],wrong[2]["targetId"]=(
            wrong[2]["targetId"],wrong[0]["targetId"])
        with self.assertRaisesRegex(ValueError,"PLACEMENT_CHANGED"):
            science.independently_interpret_accessibility(
                science._EXACT,targets,wrong)

    def test_wrong_source_or_frozen_candidate_cannot_claim_science(self):
        with TemporaryDirectory() as td:
            fake=Path(td)/"source.pdf"
            fake.write_bytes(b"not the instructor-selected Serway 9.1 PDF")
            with self.assertRaisesRegex(ValueError,"SERWAY_OR_V20_CHANGED"):
                science.independently_prove_mechanics_accessibility(
                    source_pdf=fake,candidate_path=_CANDIDATE)

    def test_separate_signed_100_then_101_source_bound_receipts(self):
        for i in range(2):
            body=owner._body(
                index=i,ready={"gitHead":_HEAD,"proposalSha256":"7"*64},
                previous=_prior(i),source=_source())
            self.assertEqual(body["totalAcademicTaskAcceptances"],100+i)
            self.assertEqual(body["fullAcademicTasksStillOpen"],329-i)
            self.assertEqual(body["newOriginalAccessibilityProof"]["taskId"],
                             _ACCESS[i])
            self.assertEqual(body["newIndependentlyAdmittedAcademicTasks"],1)
            self.assertFalse(body["publicationAuthorized"])
            self.assertEqual(body["newProviderCalls"],0)
            self.assertEqual(json.loads(json.dumps(body)),body)
            self.assertEqual(
                owner._frontier_body(
                    i,{"gitHead":_HEAD,"proposalSha256":"7"*64},
                    {**body,"integritySha256":"8"*64})[
                    "cumulativeAcademicTasksAccepted"],100+i)

    def test_forged_previous_ids_99_to_100_and_source_roles_fail(self):
        for i in range(2):
            prior=_prior(i)
            fake_ids=[
                prior["acceptedAcademicTaskIds"][:-1],
                prior["acceptedAcademicTaskIds"][:-1]+
                [prior["acceptedAcademicTaskIds"][-2]],
            ]
            for bad in fake_ids:
                with self.assertRaisesRegex(ValueError,"CHAIN_INCONSISTENT"):
                    owner._body(
                        index=i,ready={"gitHead":_HEAD,"proposalSha256":"7"*64},
                        previous={**prior,"acceptedAcademicTaskIds":bad},
                        source=_source())
            for key,value in (
                    ("kind","ORIGINAL_SOURCE_FIDELITY"),
                    ("activityId","forged-activity"),
                    ("surfacePath","prerequisiteRecovery/prompt"),
                    ("academicTaskAccepted",True),
                    ("publicationAuthorized",True)):
                src=list(_source())
                src[3]=deepcopy(src[3])
                src[3]["tasks"][i][key]=value
                with self.subTest(index=i,mutation=key):
                    with self.assertRaisesRegex(ValueError,"CHAIN_INCONSISTENT"):
                        owner._body(
                            index=i,ready={"gitHead":_HEAD,
                                           "proposalSha256":"7"*64},
                            previous=prior,source=tuple(src))

    def test_missing_or_corrupt_private_frontier_refuses_replay(self):
        for i in range(2):
            with TemporaryDirectory() as td:
                private=Path(td)
                with self.assertRaises((ValueError,KeyError,OSError)):
                    owner.admit_step(private=private,index=i)
                front=private/"long-horizon-development"/owner._CONFIG[i]["frontier"]
                front.parent.mkdir(exist_ok=True)
                front.write_text("tampered",encoding="utf8")
                with self.assertRaises((ValueError,KeyError,OSError)):
                    owner.admit_step(private=private,index=i)
                self.assertEqual(front.read_text(encoding="utf8"),"tampered")

    def test_verified_source_readback_order_and_no_quarantined_task(self):
        historic = [entry for entry in stages.STAGES if entry[0] <= 105]
        self.assertEqual([s[0] for s in historic[4:10]],
                         [101,100,99,98,97,96])
        self.assertEqual([s[3] for s in historic[4:6]],
                         ["verify_accessibility1","verify_accessibility0"])
        self.assertNotEqual(owner._FRONTIER0,owner._FRONTIER1)
        with self.assertRaisesRegex(ValueError,"QUARANTINED"):
            owner.admit_step(private=Path("."),index=2)

    def test_cli_rejects_missing_live_master_and_main_branch(self):
        argv=["--master","none","--live-sha","0"*64,
              "--live-revision","test","--private-root","missing",
              "--admit-all"]
        with patch.object(cli.governor,"bootstrap",side_effect=
                          cli.governor.GateStop("BSA396_LIVE_MASTER_REQUIRED")):
            self.assertEqual(cli.main(argv),3)
        with patch.object(cli.governor,"bootstrap",return_value={
            "git":{"branch":"main","localSha":_HEAD,"mainSha":_HEAD}
        }):
            self.assertEqual(cli.main(argv),3)

    def test_finite_cli_dispatches_two_real_separate_academic_steps(self):
        called=[]
        def admit(*,private,index):
            called.append(index)
            cfg=owner._CONFIG[index]
            return {
                "currentGitHead":_HEAD,
                "independentlyAcceptedAcademicTasks":cfg["count"],
                "fullAcademicTasksStillOpen":429-cfg["count"],
                "completeAcademicProofGatesStillOpen":90,
                "fullAcademicActivityPASS":0,
                "newProviderCalls":0,
                "publicationAuthorized":False,
                cfg["key"]:"c"*64,
            }
        with (patch.object(cli.governor,"bootstrap",return_value={
                  "git":{"branch":"feature/bsa409-serway-accessibility",
                         "localSha":_HEAD,"mainSha":"b"*40}}),
              patch.object(cli,"exact_hosted_ci"),
              patch.object(cli,"read_long_horizon_development",
                           return_value={"gitHead":_HEAD}),
              patch.object(cli,"admit_step",side_effect=admit)):
            self.assertEqual(cli.main([
                "--master","none","--live-sha","0"*64,
                "--live-revision","x","--private-root","none","--admit-all",
            ]),0)
        self.assertEqual(called,[0,1])
