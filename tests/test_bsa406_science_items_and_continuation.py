"""BSA406 source-grounded 93-95 proof producer and guarded no-schedule continuation."""
from __future__ import annotations
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from app_generator.validation import (
    section91_mechanics_models_items_meaning_proof as science,
)
from app_generator.runtime import (
    v3_mechanics_models_items_meaning_academic_admission as owner,
    v3_incremental_signed_science_progress as stages,
)
from scripts import bosla_bsa406_items_continuation as cli

H="a"*40
_ORIGINAL_SOURCE=Path("G:/My Drive/Serway/Serway_8_14/9/9.1/source.pdf")
_CANDIDATE=Path.home()/"BoslaDevelopment/private/V20_FROZEN_CANDIDATE_LOCAL_TEST_ONLY.json"


def candidate_parts():
    """Host-independent adverse fixture; private frozen V20 stays owner-only.

    The separate real-source proof test on Dell checks actual frozen bytes.
    GitHub CI must not depend on a private owner PDF or V20 file.
    """
    items=[{"id":science._IDS[i],"label":dict(science._LABELS[i])}
           for i in range(3)]
    placements=[{"itemId":science._IDS[i],"targetId":science._TARGET_IDS[i]}
                for i in range(3)]
    targets=[{"id":science._TARGET_IDS[i],"label":{}}
             for i in range(3)]
    return items,placements,targets


def fake_previous(index):
    ids=[f"{n:064x}" for n in range(1,90)]
    ids.extend(f"{n:064x}" for n in range(90,93))
    ids.extend(f"{n:064x}" for n in range(93,93+index))
    assert len(ids)==92+index
    return {
        "acceptedAcademicTaskIds":ids,
        owner._CONFIG[index]["previousKey"]:"e"*64,
    }


def fake_source(index):
    item_ids=[f"{i:064x}" for i in range(93,96)]
    target_ids=[f"{i:064x}" for i in range(90,93)]
    items=[{
        "taskId":item_ids[i],"activityId":science._ACTIVITY,
        "kind":science._KIND,
        "surfacePath":science._PATHS[i],
        "reusedSourceTargetProofId":target_ids[i],
        "localeMeanings":{k:{"dimensionMLT":(1,1,-2)}
                          for k in ("en","ms","zh")},
        "academicTaskAccepted":False,
        "publicationAuthorized":False,
    } for i in range(3)]
    return (None,
            {"integritySha256":"1"*64},
            {"integritySha256":"2"*64},
            {"tasks":items,"physicsControl":{"forces":"rational"}},
            {"integritySha256":"3"*64})


class OriginalSerwayItemProofTests(TestCase):
    def test_real_pinned_source_original_en_ms_zh_science_all_three(self):
        if not _ORIGINAL_SOURCE.is_file() or not _CANDIDATE.is_file():
            self.skipTest("original PDF/frozen V20 only available on owner PC")
        result=science.independently_prove_mechanics_models_items_meaning(
            source_pdf=_ORIGINAL_SOURCE,candidate_path=_CANDIDATE)
        self.assertEqual(result["taskIds"],[
            "1dd9fe3fa61fa8a74a59aff204905e201b393ecd31cb4b5495e3e51580ce2120",
            "bea9961ecb92324eebbbb655164ea1b551a45803b3eb0e6c4b95230f15e20bbd",
            "45d3377afbea6d72a4e94e4728a53e2a4dcb0b156afe3df348e510f63482e007"])
        self.assertEqual(result["sourceSha256"],science._SOURCE_SHA)
        self.assertEqual(result["candidateSha256"],science._CANDIDATE_SHA)
        self.assertEqual(result["newAcademicAdmissions"],0)
        self.assertFalse(result["publicationAuthorized"])
        self.assertEqual(result["newProviderCalls"],0)
        w=result["physicsControl"]
        self.assertEqual(w["momentum"],["6","-9/2"])
        self.assertEqual(w["netForce"],["-3","1/2"])
        self.assertEqual(w["kineticEnergy"],w["reversedKineticEnergy"])
        self.assertNotEqual(w["momentum"],w["reversedMomentum"])

    def test_wrong_language_scalar_vector_or_swapped_matching_is_denied(self):
        items,placements,targets=candidate_parts()
        science.independently_interpret_items(items,placements,targets)
        for idx,language,malformed in (
            (0,"en","Equals dp/dt for kinetic energy"),
            (0,"ms","Kadar perubahan tenaga kinetik"),
            (0,"zh","动能"),
            (1,"en","Scalar quantity mv"),
            (1,"ms","Kuantiti skalar mv"),
            (1,"zh","能量 mv"),
            (2,"en","Vector energy that cannot transform"),
            (2,"ms","Kuantiti vektor"),
            (2,"zh","矢量"),
        ):
            mutated=deepcopy(items)
            mutated[idx]["label"][language]=malformed
            with self.subTest(index=idx,language=language):
                with self.assertRaisesRegex(ValueError,"MEANING_OR_PLACEMENT"):
                    science.independently_interpret_items(
                        mutated,placements,targets)
        p=deepcopy(placements)
        p[0]["targetId"],p[1]["targetId"]=p[1]["targetId"],p[0]["targetId"]
        with self.assertRaisesRegex(ValueError,"MEANING_OR_PLACEMENT"):
            science.independently_interpret_items(items,p,targets)
        mutated=deepcopy(items)
        mutated[1]["label"].pop("zh")
        with self.assertRaisesRegex(ValueError,"MEANING_OR_PLACEMENT"):
            science.independently_interpret_items(mutated,placements,targets)

    def test_unpinned_source_or_candidate_rejected_without_provider(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            bad=root/"wrong.pdf"
            bad.write_bytes(b"not original Serway")
            with self.assertRaisesRegex(ValueError,"ORIGINAL_SELECTED_PDF"):
                science.independently_prove_mechanics_models_items_meaning(
                    source_pdf=bad,candidate_path=_CANDIDATE)

    def test_item_93_94_95_are_distinct_independent_source_receipts(self):
        for index in range(3):
            src=list(fake_source(index))
            prev=fake_previous(index)
            # Fake source target IDs mirror signed A90-92 predecessor records.
            src[3]=deepcopy(src[3])
            src[3]["tasks"][index]["reusedSourceTargetProofId"]=prev[
                "acceptedAcademicTaskIds"][89+index]
            for previous_item in range(index):
                src[3]["tasks"][previous_item]["taskId"]=prev[
                    "acceptedAcademicTaskIds"][92+previous_item]
            body=owner._body(
                index=index,ready={"gitHead":H,"proposalSha256":"4"*64},
                previous=prev,source=tuple(src))
            self.assertEqual(body["totalAcademicTaskAcceptances"],93+index)
            self.assertEqual(body["fullAcademicTasksStillOpen"],336-index)
            self.assertEqual(body["newIndependentlyAdmittedAcademicTasks"],1)
            self.assertFalse(body["publicationAuthorized"])
            self.assertEqual(body["newProviderCalls"],0)
            self.assertEqual(json.loads(json.dumps(body)),body)
            self.assertEqual(body["newOriginalItemMeaningProof"]["taskId"],
                             src[3]["tasks"][index]["taskId"])

    def test_corrupted_previous_or_false_target_science_rejected(self):
        for index in range(3):
            source=list(fake_source(index))
            prev=fake_previous(index)
            source[3]=deepcopy(source[3])
            for i in range(index):
                source[3]["tasks"][i]["taskId"]=prev[
                    "acceptedAcademicTaskIds"][92+i]
            source[3]["tasks"][index]["reusedSourceTargetProofId"]=prev[
                "acceptedAcademicTaskIds"][89+index]
            def body(previous=prev,src=source):
                return owner._body(index=index,ready={"gitHead":H,
                    "proposalSha256":"4"*64},previous=previous,source=tuple(src))
            body()
            for fake in (prev["acceptedAcademicTaskIds"][:-1],
                         prev["acceptedAcademicTaskIds"][:-1]+
                         [prev["acceptedAcademicTaskIds"][-2]]):
                with self.assertRaisesRegex(ValueError,"PREDECESSOR"):
                    body(previous={**prev,"acceptedAcademicTaskIds":fake})
            for key,bad in (("reusedSourceTargetProofId","f"*64),
                            ("surfacePath","interaction/targets/2/label"),
                            ("kind","SOURCE_FIDELITY"),
                            ("academicTaskAccepted",True)):
                src=deepcopy(source)
                src[3]["tasks"][index][key]=bad
                with self.subTest(index=index,key=key):
                    with self.assertRaisesRegex(ValueError,"SOURCE_ITEM"):
                        body(src=src)

    def test_missing_or_corrupted_private_signature_never_increments(self):
        with TemporaryDirectory() as temp:
            private=Path(temp)
            for index in range(3):
                with self.assertRaises((ValueError,OSError,KeyError)):
                    owner.admit_item(private=private,index=index)
                front=private/"long-horizon-development"/owner._CONFIG[index]["frontier"]
                front.parent.mkdir(exist_ok=True)
                front.write_text("tampered",encoding="utf8")
                with self.assertRaises((ValueError,OSError,KeyError)):
                    owner.admit_item(private=private,index=index)
                self.assertEqual(front.read_text(encoding="utf8"),"tampered")

    def test_real_readback_stages_are_95_94_93_then_92(self):
        historic = [entry for entry in stages.STAGES if entry[0] <= 105]
        self.assertEqual([x[0] for x in historic[10:17]],[95,94,93,92,91,90,89])
        self.assertEqual([x[3] for x in historic[10:13]],
                         ["verify_item2","verify_item1","verify_item0"])
        self.assertEqual(len({owner._CONFIG[i]["frontier"] for i in range(3)}),3)

    def test_cli_denies_no_master_or_unreviewed_head(self):
        argv=["--master","missing","--live-sha","0"*64,
              "--live-revision","missing","--private-root","missing",
              "--admit-all"]
        with patch.object(cli.governor,"bootstrap",
                          side_effect=cli.governor.GateStop("LIVE_SOURCE_REQUIRED")):
            self.assertEqual(cli.main(argv),3)
        with patch.object(cli.governor,"bootstrap",return_value={
            "git":{"branch":"main","localSha":H,"mainSha":H}}):
            self.assertEqual(cli.main(argv),3)

    def test_finite_dispatch_drives_all_three_in_one_call(self):
        args=["--master","none","--live-sha","0"*64,
              "--live-revision","missing","--private-root","missing",
              "--admit-all"]
        count=[]
        def admit(*,private,index):
            count.append(index)
            cfg=owner._CONFIG[index]
            return {"currentGitHead":H,
                    "independentlyAcceptedAcademicTasks":cfg["count"],
                    "fullAcademicTasksStillOpen":429-cfg["count"],
                    "completeAcademicProofGatesStillOpen":90,
                    "fullAcademicActivityPASS":0,
                    "newProviderCalls":0,"publicationAuthorized":False,
                    "batchProofOriginGitHead":H,
                    cfg["key"]:"8"*64}
        with patch.object(cli.governor,"bootstrap",
            return_value={"git":{"branch":"feature/test",
                                  "localSha":H,"mainSha":"b"*40}}),\
             patch.object(cli,"exact_hosted_ci"),\
             patch.object(cli,"read_long_horizon_development",
                          return_value={"gitHead":H}),\
             patch.object(cli,"admit_item",side_effect=admit):
            self.assertEqual(cli.main(args),0)
        self.assertEqual(count,[0,1,2])
