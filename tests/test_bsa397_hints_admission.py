"""BSA397: A89/A90 exact original Serway and signed trilingual hint gates."""
from __future__ import annotations

from copy import deepcopy
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless
from unittest.mock import patch

from app_generator.runtime import v3_mechanics_models_hints_meaning_academic_admission as h
from scripts import bosla_portable_hints_admission as cli


HEAD = "a"*40
ORIGIN = "b"*40
PROPOSAL = "c"*64
TASK0 = "d"*64
TASK1 = "e"*64
PART_SHA = "f"*64
V36_SHA = "1"*64
ACTIVITY = h._ACTIVITY
PRIOR_IDS = [f"{i+1:064x}" for i in range(87)]


def original_hint_proofs():
    task = {
        "activityId": ACTIVITY,
        "activitySha256": "2"*64,
        "kind": h._KIND,
        "academicTaskAccepted": False,
        "publicationAuthorized": False,
        "contextExplanationMeaningTaskId": PRIOR_IDS[86],
        "contextPromptMeaningTaskId": PRIOR_IDS[85],
        "sourceScienceTaskId": PRIOR_IDS[43],
        "surfaceSha256": "3"*64,
        "localeMeanings": {"en": {"netForceEqualsTimeDerivativeOfMomentum":True},
                           "ms": {"netForceEqualsTimeDerivativeOfMomentum":True},
                           "zh": {"netForceEqualsTimeDerivativeOfMomentum":True}},
    }
    first = {**task, "taskId": TASK0, "surfacePath": "hints/0"}
    last = {**task, "taskId": TASK1, "surfacePath": "hints/1",
            "surfaceSha256": "4"*64}
    return {
        "status": "BSA385_TWO_ORIGINAL_SERWAY_TRILINGUAL_HINT_PROOFS_REPRODUCED_NOT_ADMITTED",
        "taskCount": 2,
        "sourceSha256": h._SOURCE_SHA,
        "candidateSha256": h._CANDIDATE_SHA,
        "academicAcceptanceAdvanced": False,
        "publicationAuthorized": False,
        "tasks": [first, last],
        "sourcePhysicsControl": {"independentPhysics":True},
    }


def signed_evidence_fixture():
    full=original_hint_proofs()
    rows = [{
        "taskId": t["taskId"],
        "kind": h._KIND,
        "surfaceSha256": t["surfaceSha256"],
        "status": "BOUNDED_SUPPORT_ONLY_REVIEW_REQUIRED",
        "evidenceClass": "EXACT_TRILINGUAL_SURFACE_BOUND_NOT_TRANSLATION_EQUIVALENCE",
    } for t in full["tasks"]]
    part = {
        "integritySha256": PART_SHA,
        "status": "V36_PRIVATE_BOUNDED_ACTIVITY_TASK_EVIDENCE_NOT_ACADEMIC_PASS",
        "sourceV35ReceiptSha256": "5"*64,
        "sourceSha256": h._SOURCE_SHA,
        "candidateSha256": h._CANDIDATE_SHA,
        "academicPASS":0,
        "publicationAuthorized":False,
        "activity":{
            "activityId":ACTIVITY,"activitySha256":"2"*64,
            "taskCount":len(rows),"completeAcademicPASS":False,
            "evidenceRows":rows,
        },
    }
    v36 = {"sourceV35ReceiptSha256": "5"*64,
           "integritySha256":V36_SHA,
           "signedPartitionHashes":[{} for _ in range(18)]}
    v36["signedPartitionHashes"][h._POSITION-1] = {
        "activityId":ACTIVITY, "taskCount":len(rows),
        "signedEvidenceSha256":PART_SHA}
    return v36,part,full


class HintsSignedAdmission(TestCase):
    def setUp(self):
        holder=TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.private=Path(holder.name)
        (self.private/"long-horizon-development").mkdir()
        self.ready={"gitHead":HEAD,"proposalSha256":PROPOSAL}

    def test_separate_hints_are_two_more_tasks_but_not_two_activity_passes(self):
        self.assertEqual(h._COUNT,(88,89))
        self.assertEqual(h._PATHS,("hints/0","hints/1"))
        self.assertEqual(len(set(h._RECEIPT)),2)
        self.assertEqual(len(set(h._FRONTIER)),2)
        self.assertEqual(h.TOTAL,429)

    def test_rejects_noninteger_or_unordered_hint_index(self):
        for bad in (None,True,False,"0",-1,2):
            with self.subTest(bad=bad),self.assertRaisesRegex(
                    ValueError,"INVALID_OR_OUT_OF_ORDER"):
                h._valid_index(bad)

    def test_original_source_proofs_correspond_to_exact_signed_review_rows(self):
        v36,part,full=signed_evidence_fixture()
        def _signed(_folder,name,_ready):
            self.assertEqual(name,"V36_PARTITION_18.json")
            return part
        with patch.object(h,"_bound_inputs",return_value=(
                self.private,v36,None,Path("source.pdf"),Path("candidate.json"))), \
             patch.object(h,"_signed",side_effect=_signed), \
             patch.object(h,"independently_prove_mechanics_models_hints_meaning",
                          return_value=full):
            _,found_v36,found_part,returned=h._source_proofs(
                private=self.private,ready=self.ready,historical=False)
        self.assertEqual(found_v36,v36)
        self.assertEqual(found_part,part)
        self.assertEqual(returned["tasks"][0]["taskId"],TASK0)
        self.assertEqual(returned["tasks"][1]["taskId"],TASK1)
        self.assertFalse(returned["academicAcceptanceAdvanced"])

    def test_wrong_signed_task_or_translation_evidence_fails_closed(self):
        v36,part,full=signed_evidence_fixture()
        bad_cases=[
            ("rowWrongKind",lambda p,r: p["activity"]["evidenceRows"][0].update(kind="MCQ_DISTRACTOR_SCIENCE")),
            ("rowWrongTaskId",lambda p,r: p["activity"]["evidenceRows"][0].update(taskId="6"*64)),
            ("rowWrongSurfaceSha",lambda p,r: p["activity"]["evidenceRows"][1].update(surfaceSha256="7"*64)),
            ("rowAcceptedWithoutProof",lambda p,r: p["activity"]["evidenceRows"][0].update(status="ACCEPTED")),
            ("missingMeaningEvidenceClass",lambda p,r: p["activity"]["evidenceRows"][1].update(evidenceClass="")),
            ("publishedTask",lambda p,r: p.update(publicationAuthorized=True)),
            ("noncanonicalTaskPath",lambda p,r: r["tasks"][0].update(surfacePath="hints/1")),
            ("duplicateHint",lambda p,r: r["tasks"][1].update(taskId=TASK0)),
        ]
        for name,change in bad_cases:
            with self.subTest(name=name):
                x=deepcopy(part)
                proof=deepcopy(full)
                change(x,proof)
                with patch.object(h,"_bound_inputs",return_value=(
                        self.private,v36,None,Path("pdf"),Path("candidate"))),\
                     patch.object(h,"_signed",return_value=x),\
                     patch.object(h,"independently_prove_mechanics_models_hints_meaning",
                                  return_value=proof):
                    with self.assertRaises(ValueError):
                        h._source_proofs(private=self.private,ready=self.ready,
                                         historical=False)

    def test_each_receipt_requires_exact_a88_prompt_and_distinct_task(self):
        v36,part,full=signed_evidence_fixture()
        p0={"acceptedAcademicTaskIds":PRIOR_IDS,
            "mechanicsModelsExplanationMeaningReceiptSha256":"9"*64}
        body=h._receipt_body(ready=self.ready,v36=v36,part=part,full=full,
                             prior=p0,index=0,audit_sha="8"*64)
        self.assertEqual(body["totalAcademicTaskAcceptances"],88)
        self.assertEqual(body["fullAcademicTasksStillOpen"],341)
        self.assertEqual(body["newHintMeaningProof"]["taskId"],TASK0)
        self.assertEqual(body["fullAcademicActivityPASS"],0)
        self.assertFalse(body["publicationAuthorized"])
        self.assertEqual(body["newProviderCalls"],0)
        p1={"acceptedAcademicTaskIds":[*PRIOR_IDS,TASK0],
            "mechanicsModelsHintMeaningReceiptSha256":"7"*64}
        body1=h._receipt_body(ready=self.ready,v36=v36,part=part,full=full,
                              prior=p1,index=1,audit_sha="8"*64)
        self.assertEqual(body1["totalAcademicTaskAcceptances"],89)
        self.assertEqual(body1["fullAcademicTasksStillOpen"],340)
        self.assertEqual(body1["newHintMeaningProof"]["taskId"],TASK1)
        self.assertEqual(body1["previousAcademicTaskIds"][-1],TASK0)

    def test_predecessor_chain_and_duplicate_rejections(self):
        v36,part,full=signed_evidence_fixture()
        prior={"acceptedAcademicTaskIds":PRIOR_IDS,
               "mechanicsModelsExplanationMeaningReceiptSha256":"9"*64}
        scenarios=[
            (0,{**prior,"acceptedAcademicTaskIds":PRIOR_IDS[:-1]}),
            (0,{**prior,"acceptedAcademicTaskIds":PRIOR_IDS[:-1]+[TASK0]}),
            (1,{"acceptedAcademicTaskIds":[*PRIOR_IDS,"6"*64],
                "mechanicsModelsHintMeaningReceiptSha256":"9"*64}),
        ]
        for idx,bad in scenarios:
            with self.subTest(idx=idx),self.assertRaises(ValueError):
                h._receipt_body(ready=self.ready,v36=v36,part=part,full=full,
                                prior=bad,index=idx,audit_sha="8"*64)

    def test_missing_signatures_do_not_pass_predecessor(self):
        with patch.object(h,"verify_mechanics_models_explanation_meaning_across_git_heads",
                          return_value={
                            "status":"BSA381_MECHANICS_MODELS_EXPLANATION_MEANING_REVERIFIED",
                            "acceptedAcademicTaskIds":PRIOR_IDS,
                            "independentlyAcceptedAcademicTasks":87,
                            "fullAcademicTasksStillOpen":342,
                            "completeAcademicProofGatesStillOpen":90,
                            "fullAcademicActivityPASS":0,
                            "publicationAuthorized":False,
                            "newProviderCalls":0,
                            "currentGitHead":HEAD,
                            "mechanicsModelsExplanationMeaningReceiptSha256":"forged",
                          }):
            with self.assertRaisesRegex(ValueError,"PREDECESSOR_RECEIPT_REQUIRED"):
                h._prior(self.private,HEAD,0)

    def test_no_new_receipt_signed_when_registry_audit_mismatches(self):
        v36,part,full=signed_evidence_fixture()
        state={**self.ready,"signedV36ReceiptSha256":V36_SHA}
        prior={"acceptedAcademicTaskIds":PRIOR_IDS,
               "mechanicsModelsExplanationMeaningReceiptSha256":"9"*64}
        with patch.object(h,"read_long_horizon_development",return_value=state),\
             patch.object(h,"_prior",return_value=prior),\
             patch.object(h,"verify_registry_audit",return_value={
                "gitHead":HEAD,"signedV36Sha256":"bad","independentlyAcceptedAcademicTasks":2}),\
             patch.object(h,"_source_proofs",return_value=(self.private,v36,part,full)),\
             patch.object(h,"_v6_checkpoint") as sign:
            with self.assertRaisesRegex(ValueError,"REGISTRY_OR_SIGNED_V36_CHANGED"):
                h.admit_hint_meaning(private=self.private,index=0)
            sign.assert_not_called()

    def test_source_recheck_failures_never_write_hint_receipt(self):
        state={**self.ready,"signedV36ReceiptSha256":V36_SHA}
        with patch.object(h,"read_long_horizon_development",return_value=state),\
             patch.object(h,"_prior",return_value={"acceptedAcademicTaskIds":PRIOR_IDS}),\
             patch.object(h,"verify_registry_audit",return_value={}),\
             patch.object(h,"_source_proofs",side_effect=ValueError(
                 "BSA397_ORIGINAL_SIGNED_HINT_ROW_NOT_REPROVEN")),\
             patch.object(h,"_v6_checkpoint") as sign:
            with self.assertRaisesRegex(ValueError,"ORIGINAL_SIGNED_HINT_ROW"):
                h.admit_hint_meaning(private=self.private,index=0)
            sign.assert_not_called()

    def test_frontier_current_head_mutation_rejected(self):
        v36,part,full=signed_evidence_fixture()
        receipt={"integritySha256":"a"*64,"newHintMeaningProof":full["tasks"][0],
                 "signedV36Sha256":V36_SHA}
        frontier={**h._frontier_body(self.ready,receipt,0)}
        frontier["integritySha256"]=h._digest(frontier)
        state={**self.ready,"sourceSha256":h._SOURCE_SHA,
               "candidateSha256":h._CANDIDATE_SHA,
               "signedV36ReceiptSha256":V36_SHA}
        prior={"acceptedAcademicTaskIds":PRIOR_IDS}
        with patch.object(h,"_read_signed",return_value=frontier),\
             patch.object(h,"read_long_horizon_development",return_value=state),\
             patch.object(h,"_prior",return_value=prior),\
             patch.object(h,"_verify_receipt",return_value=(receipt,full)):
            ok=h.verify_hint_across_git_heads(private=self.private,index=0)
            self.assertEqual(ok["independentlyAcceptedAcademicTasks"],88)
            self.assertEqual(ok["acceptedAcademicTaskIds"][-1],TASK0)
            self.assertFalse(ok["carriedAcrossGitHead"])
            state["signedV36ReceiptSha256"]="different"
            with self.assertRaisesRegex(ValueError,"SIGNED_FRONTIER_CHANGED"):
                h.verify_hint_across_git_heads(private=self.private,index=0)

    def test_cross_git_head_false_reproof_rejected(self):
        v36,part,full=signed_evidence_fixture()
        original={**self.ready}
        now={"gitHead":ORIGIN,"proposalSha256":PROPOSAL,
             "sourceSha256":h._SOURCE_SHA,
             "candidateSha256":h._CANDIDATE_SHA,
             "signedV36ReceiptSha256":"4"*64}
        receipt={"integritySha256":"9"*64,"newHintMeaningProof":full["tasks"][0],
                 "signedV36Sha256":V36_SHA}
        frontier={**h._frontier_body(original,receipt,0)}
        frontier["integritySha256"]=h._digest(frontier)
        modified=deepcopy(full)
        modified["tasks"][0]["verifiedMeaning"]={"altered":True}
        with patch.object(h,"_read_signed",return_value=frontier),\
             patch.object(h,"read_long_horizon_development",return_value=now),\
             patch.object(h,"_prior",return_value={"acceptedAcademicTaskIds":PRIOR_IDS}),\
             patch.object(h,"_verify_receipt",return_value=(receipt,full)),\
             patch.object(h,"_source_proofs",return_value=(
                self.private,{"integritySha256":"4"*64},part,modified)):
            with self.assertRaisesRegex(ValueError,"CHANGED_ACROSS_GIT_HEADS"):
                h.verify_hint_across_git_heads(private=self.private,index=0)

    def test_controller_requires_clean_exact_head_source_and_ci(self):
        project={"codexAllowed":False,"hostRestricted":False}
        git={"localSha":HEAD,"branch":"feature/bsa397"}
        with patch.object(cli,"exact_hosted_ci") as ci,\
             patch.object(cli,"read_long_horizon_development",
                          return_value={"gitHead":ORIGIN}),\
             patch.object(cli,"verify_mechanics_models_explanation_meaning_across_git_heads") as verify:
            with self.assertRaisesRegex(cli.GateStop,"CURRENT_HEAD_SOURCE_BOUND_V36_REQUIRED"):
                cli.eligible_source_bound_hints(
                    root=self.private,private=self.private,project=project,git=git)
            ci.assert_called_once()
            verify.assert_not_called()
        with patch.object(cli,"exact_hosted_ci") as ci:
            with self.assertRaisesRegex(cli.GateStop,"TWO_HOSTED_CI_FEATURE_BRANCH"):
                cli.eligible_source_bound_hints(
                    root=self.private,private=self.private,project=project,
                    git={"localSha":HEAD,"branch":"main"})
            ci.assert_not_called()

    def test_controller_dispatches_sign_then_independent_readback(self):
        project={"codexAllowed":False,"hostRestricted":False}
        git={"localSha":HEAD,"branch":"feature/bsa397"}
        prev={"status":"BSA397_EXACT_HEAD_A88_PREDECESSOR_REVERIFIED",
              "currentCodeHead":HEAD,"confirmedPreviousAcademicCount":87}
        def output(index):
            return {"currentGitHead":HEAD,
                "status":"BSA397_ORIGINAL_HINT_MEANING_REVERIFIED",
                "acceptedAcademicTaskIds":[
                    *PRIOR_IDS, TASK0, *([TASK1] if index==1 else [])],
                "independentlyAcceptedAcademicTasks":h._COUNT[index],
                "fullAcademicTasksStillOpen":429-h._COUNT[index],
                "completeAcademicProofGatesStillOpen":90,
                "fullAcademicActivityPASS":0,
                "publicationAuthorized":False,
                "newProviderCalls":0,
                "mechanicsModelsHintMeaningReceiptSha256":"9"*64}
        with patch.object(cli,"eligible_source_bound_hints",return_value=prev),\
             patch.object(cli,"ensure_current_head_registry",return_value={"missingRegistryRebuilt":False}) as registry,\
             patch.object(cli,"admit_hint_meaning",side_effect=lambda private,index:output(index)) as admit,\
             patch.object(cli,"verify_hint_across_git_heads",side_effect=lambda private,index:output(index)) as check:
            result=cli.advance_hints(root=self.private,private=self.private,
                                     project=project,git=git,max_steps=2)
            self.assertEqual(result["independentlyAcceptedAcademicTasks"],89)
            self.assertEqual(result["newAdmissions"],2)
            self.assertFalse(result["publicationAuthorized"])
            self.assertEqual(admit.call_count,2)
            self.assertEqual(check.call_count,2)

    @skipUnless(os.environ.get("BOSLA_BSA397_REAL_SOURCE")=="1",
                "requires locally authorized original Serway and signed V36")
    def test_actual_serway_18th_signed_partition_for_two_hints(self):
        private = Path(os.environ["LOCALAPPDATA"]) / "Microvid" / "BoslaV3ReviewYoga6"
        state = h.read_long_horizon_development(private)
        ready = {k:state[k] for k in ("gitHead","proposalSha256")}
        _,v36,part,proof=h._source_proofs(
            private=private,ready=ready,historical=False)
        self.assertEqual(proof["taskCount"],2)
        self.assertEqual(
            proof["taskIds"],[
                "13769f68f675611511ec61f68c74b8a3d798fd08618bbd7dd4c051d5b2b356bd",
                "4f4c1a4f4093b9cf91155be1c00e11878aea7954f4d717dbf0bb8300737c9575",
            ])
        self.assertEqual(part["sourceSha256"],h._SOURCE_SHA)
        self.assertEqual(v36["integritySha256"],state["signedV36ReceiptSha256"])

    def test_historical_87_readback_survives_new_chat_without_claiming_main_pass(self):
        import json
        from scripts import bosla_portable_development_governor as governor
        source=Path(__file__).resolve().parents[1]/"docs"/"bosla_historical_signed_science_20261204.json"
        payload=json.loads(source.read_text(encoding="utf8"))
        (self.private/"docs").mkdir(exist_ok=True)
        (self.private/"docs"/source.name).write_text(json.dumps(payload),encoding="utf8")
        reported=governor.recorded_science_high_water(self.private)
        self.assertEqual(reported["historicalAccepted"],87)
        self.assertFalse(reported["currentHeadSigned"])
        self.assertFalse(reported["sourceReprovenInThisBootstrap"])
        result=governor.create_handoff(
            self.private,
            {"sha256":"a"*64,"attestedRemoteRevision":"2026-12-04"},
            {"policyHashes":{}},
            {"mainSha":"b"*40,"localSha":"c"*40},
            [],state_dir=self.private/"handoff")
        self.assertEqual(result["nextAction"],
                         "REBUILD_CURRENT_HEAD_SIGNED_V36_THEN_A89_A90_HINTS")
        actual=json.loads(Path(result["session"]).read_text())
        self.assertFalse(actual["scientificAcceptanceAdvanced"])
        self.assertFalse(actual["currentGitHeadAcademicAcceptanceConfirmed"])
        self.assertEqual(actual["historicalSignedScience"]["historicalAccepted"],87)

    def test_forged_science_high_water_cannot_be_promoted_by_handoff(self):
        import json
        from scripts import bosla_portable_development_governor as governor
        source=Path(__file__).resolve().parents[1]/"docs"/"bosla_historical_signed_science_20261204.json"
        payload=json.loads(source.read_text(encoding="utf8"))
        (self.private/"docs").mkdir(exist_ok=True)
        target=self.private/"docs"/source.name
        for label,mutation in [
            ("wrongCount",{"sourceBoundAcceptedTaskCount":89}),
            ("forgedMain",{"currentMainSignedFrontierEstablished":True}),
            ("fakeAcceptedHint",{"nextTasks":[
                {**payload["nextTasks"][0],"formallyAdmitted":True},
                payload["nextTasks"][1]]}),
            ("fakePublished",{"publicationAuthorized":True}),
        ]:
            with self.subTest(label=label):
                target.write_text(json.dumps({**payload,**mutation}),encoding="utf8")
                with self.assertRaisesRegex(governor.GateStop,
                                           "UNTRUSTED_HISTORICAL_SIGNED_FRONTIER"):
                    governor.recorded_science_high_water(self.private)
