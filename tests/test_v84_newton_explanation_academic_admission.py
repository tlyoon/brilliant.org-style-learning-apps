"""BSA297 owner admission and independent historical/current-head controls."""
from hashlib import sha256
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless
from unittest.mock import patch

from app_generator.runtime import v3_newton_explanation_academic_admission as a
from app_generator.validation import section91_newton_explanation_proof as science
from app_generator.validation import section91_semantic_task_executor as executor

_PACKAGE = Path(__file__).resolve().parents[1] / "content/chapter-9/section-9-1/package.json"


class NewtonExplanationAdmission(TestCase):
    def test_prior_signed_twenty_nine_is_mandatory(self):
        good = {"independentlyAcceptedAcademicTasks": 29, "fullAcademicTasksStillOpen": 400,
                "pendingMcqDistractorScienceTasks": 0,
                "acceptedAcademicTaskIds": [str(i) for i in range(29)],
                "completeAcademicProofGatesStillOpen": 90, "fullAcademicActivityPASS": 0,
                "publicationAuthorized": False}
        with patch.object(a, "verify_si_explanation_across_git_heads", return_value=good):
            self.assertEqual(a._prior(None), good)
        for field, value in (("independentlyAcceptedAcademicTasks", 24),
                             ("fullAcademicActivityPASS", 1), ("publicationAuthorized", True)):
            with self.subTest(field=field), patch.object(
                a, "verify_si_explanation_across_git_heads", return_value={**good, field:value}
            ), self.assertRaisesRegex(ValueError, "A1_A29_CHAIN"):
                a._prior(None)

    def test_partition_task_and_science_are_independently_rechecked(self):
        ready = {"gitHead":"a"*40, "proposalSha256":"b"*64}
        v36 = {"signedPartitionHashes":[{} for _ in range(18)],
               "semanticTasksAutomaticallyDispatched":429, "fullAcademicProofTasksAccepted":0,
               "completeAcademicProofGatesStillOpen":90, "sourceSha256":a._SOURCE_SHA,
               "publicationAuthorized":False}
        v36["signedPartitionHashes"][2] = {"activityId":"act-mcq-03-net-force-definition",
                                              "signedEvidenceSha256":"signed-third"}
        row = {"taskId":"t"*64, "kind":"COMPLETE_SCIENTIFIC_MEANING",
               "evidenceClass":"SOURCE_DERIVED_FORMAL_ANSWER_MODEL_NOT_FULL_CLAUSE_TRUTH",
               "status":"BOUNDED_SUPPORT_ONLY_REVIEW_REQUIRED",
               "surfaceSha256":"surface"}
        partition = {"integritySha256":"signed-third",
                     "activity":{"activityId":"act-mcq-03-net-force-definition", "evidenceRows":[row]},
                     "sourceSha256":a._SOURCE_SHA,"candidateSha256":a._CANDIDATE_SHA,
                     "academicPASS":0,"publicationAuthorized":False}
        proof = {"taskId":"t"*64, "surfaceSha256":"surface", "newProviderCalls":0,"publicationAuthorized":False}
        def run(part):
            with (patch.object(a,"_bound_inputs",return_value=(None,v36,None,"source","candidate")),
                  patch.object(a,"_signed",return_value=part),
                  patch.object(a,"independently_prove_newton_explanation",return_value=proof),
                  patch.object(a,"independently_check_newton_explanation_witness")):
                return a._original_proof(private=Path("."),ready=ready,historical=False)
        self.assertEqual(run(partition)[2],proof)
        for field in ("taskId","kind","surfaceSha256","status"):
            bad = {**partition,"activity":{**partition["activity"],"evidenceRows":[{**row,field:"forged"}]}}
            with self.subTest(field=field),self.assertRaisesRegex(ValueError,"SCIENCE_NOT_REPROVEN"):
                run(bad)
        duplicate = {**partition, "activity": {**partition["activity"], "evidenceRows": [row, row]}}
        with self.assertRaisesRegex(ValueError, "SCIENCE_NOT_REPROVEN"):
            run(duplicate)
        with self.assertRaisesRegex(ValueError,"PARTITION_CHANGED"):
            run({**partition,"integritySha256":"forged"})

    def test_executor_rows_admit_and_restart_across_heads(self):
        origin = {"gitHead": "a" * 40, "proposalSha256": "b" * 64}
        successor = {"gitHead": "c" * 40, "proposalSha256": "d" * 64}
        prior = {"acceptedAcademicTaskIds": [f"{i:064x}" for i in range(29)],
                 "siExplanationReceiptSha256": "e" * 64}
        with TemporaryDirectory() as temp:
            private = Path(temp)
            (private / "long-horizon-development").mkdir()
            source = private / "source-fixture"
            source.write_bytes(b"test fixture")
            source_sha = sha256(source.read_bytes()).hexdigest()
            candidate_sha = sha256(_PACKAGE.read_bytes()).hexdigest()
            bindings = {"sourceSha256": source_sha, "candidateSha256": candidate_sha,
                        "publicationAuthorized": False}
            pins = {"_SOURCE_SHA": source_sha, "_CANDIDATE_SHA": candidate_sha}
            axioms = {f"fixture-{i}": 1 for i in range(8)}
            axioms["time rate of change of the linear momentum"] = 1
            anchors = [{"uniquePagePassageLocated": True} for _ in range(18)]
            anchors[2].update(activityId=science._ACTIVITY, physicalPage=3, passageSha256="f" * 64)
            extraction = {"_source_axioms": lambda *_: axioms,
                          "extract_pages": lambda *_: [],
                          "_source_activity_anchors": lambda **_: anchors}
            with (patch.multiple(executor, **pins, **extraction),
                  patch.multiple(science, **pins, **extraction), patch.multiple(a, **pins)):
                audited = executor.audit_semantic_backlog(source_pdf=source, candidate_path=_PACKAGE)
                activity_rows = audited["activityEvidenceRows"][2]
                self.assertTrue(all("surfacePath" not in row for row in activity_rows["evidenceRows"]))
                v36_by_head = {}
                for head in (origin, successor):
                    folder = a._folder(private, head)
                    folder.mkdir(parents=True)
                    partition = a._v6_checkpoint(folder / "V36_PARTITION_03.json", {
                        **head, **bindings, "academicPASS": 0, "activity": activity_rows,
                    })
                    partitions = [{} for _ in range(18)]
                    partitions[2] = {"activityId": science._ACTIVITY,
                                     "signedEvidenceSha256": partition["integritySha256"]}
                    v36_by_head[head["gitHead"]] = a._v6_checkpoint(folder / "v36-fixture.json", {
                        **head, **bindings, "signedPartitionHashes": partitions,
                        "semanticTasksAutomaticallyDispatched": 429,
                        "fullAcademicProofTasksAccepted": 0, "completeAcademicProofGatesStillOpen": 90,
                    })
                origin_folder = a._folder(private, origin)
                audit = a._v6_checkpoint(origin_folder / a._REGISTRY_RECEIPT, {
                    **origin, **bindings, "independentlyPreviouslyAcceptedAcademicTasks": 2,
                    "sourceBoundRegistryAudit": {"acceptedMcqDistractorTaskCount": 2},
                })
                verified_audit = {"gitHead": origin["gitHead"], "independentlyAcceptedAcademicTasks": 2,
                                  "signedV36Sha256": v36_by_head[origin["gitHead"]]["integritySha256"],
                                  "registryReceiptSha256": audit["integritySha256"]}

                def bound_inputs(root, ready, *, allow_historical):
                    folder = a._folder(root, ready)
                    v36 = a._signed(folder, "v36-fixture.json", ready)
                    return folder, v36, None, source, _PACKAGE

                with (patch.object(a, "_bound_inputs", side_effect=bound_inputs) as bind,
                      patch.object(a, "_prior", return_value=prior),
                      patch.object(a, "verify_registry_audit", return_value=verified_audit),
                      patch.object(a, "read_long_horizon_development", return_value={**origin, **bindings}) as latest):
                    admitted = a.admit_newton_explanation(private=private)
                    receipt_path = origin_folder / a._RECEIPT
                    receipt_bytes = receipt_path.read_bytes()
                    latest.return_value = {**successor, **bindings}
                    bind.reset_mock()
                    with (patch.object(a, "_v6_checkpoint", side_effect=AssertionError("restart signed a receipt")),
                          patch.object(a, "_write_latest", side_effect=AssertionError("restart changed frontier"))):
                        reopened = a.admit_newton_explanation(private=private)
                    self.assertEqual(bind.call_count, 2)
                    self.assertEqual(bind.call_args_list[0].args, (private, origin))
                    self.assertEqual(bind.call_args_list[0].kwargs, {"allow_historical": True})
                    self.assertEqual(bind.call_args_list[1].args, (private, successor))
                    self.assertEqual(bind.call_args_list[1].kwargs, {"allow_historical": False})
                    self.assertTrue(reopened["carriedAcrossGitHead"])
                    self.assertEqual(reopened["independentlyAcceptedAcademicTasks"], 30)
                    self.assertEqual(reopened["acceptedAcademicTaskIds"], admitted["acceptedAcademicTaskIds"])
                    self.assertEqual(reopened["newtonExplanationReceiptSha256"], admitted["newtonExplanationReceiptSha256"])
                    self.assertEqual(receipt_path.read_bytes(), receipt_bytes)

    def test_cross_head_readback_rejects_changed_science_and_duplicate(self):
        prior = {"acceptedAcademicTaskIds":[str(i) for i in range(29)],
                 "siExplanationReceiptSha256":"prior"}
        proof = {"taskId":"t"*64,"models":[{"mass":"2"}]}
        frontier = {"gitHead":"a"*40,"proposalSha256":"b"*64,
                    "status":a._FRONTIER_STATUS,"sourceSha256":a._SOURCE_SHA,
                    "candidateSha256":a._CANDIDATE_SHA,"cumulativeAcademicTasksAccepted":30,
                    "fullAcademicTasksStillOpen":399,"completeAcademicProofGatesStillOpen":90,
                    "fullAcademicActivityPASS":0,"publicationAuthorized":False,
                    "newScientificReceiptSha256":"signed",
                    "previousAcademicTaskIds":prior["acceptedAcademicTaskIds"],
                    "newAcceptedTaskId":"t"*64}
        now = {"gitHead":"c"*40,"proposalSha256":"d"*64,
               "sourceSha256":a._SOURCE_SHA,"candidateSha256":a._CANDIDATE_SHA}
        receipt = {"integritySha256":"signed","previousSiExplanationReceiptSha256":"prior"}
        def check(recomputed,old=prior):
            with (patch.object(a,"_read_signed",return_value=frontier),
                  patch.object(a,"read_long_horizon_development",return_value=now),
                  patch.object(a,"_verify_receipt",return_value=(receipt,proof)),
                  patch.object(a,"_original_proof",return_value=({}, {}, recomputed)),
                  patch.object(a,"_prior",return_value=old)):
                return a.verify_newton_explanation_across_git_heads(private=Path("."))
        self.assertTrue(check(proof)["carriedAcrossGitHead"])
        with self.assertRaisesRegex(ValueError,"SCIENCE_CHANGED_ACROSS_CODE_HEADS"):
            check({"taskId":"t"*64,"models":[{"mass":"3"}]})
        duplicate = {**prior,"acceptedAcademicTaskIds":[*prior["acceptedAcademicTaskIds"][:-1],"t"*64]}
        with self.assertRaisesRegex(ValueError,"SCIENCE_CHANGED_ACROSS_CODE_HEADS"):
            check(proof,old=duplicate)

    def test_signed_receipt_requires_exact_prior_and_recomputed_proof(self):
        ready={"gitHead":"a"*40,"proposalSha256":"b"*64}
        old={"acceptedAcademicTaskIds":[str(i) for i in range(29)],
             "siExplanationReceiptSha256":"previous"}
        proof={"taskId":"t"*64,"models":[{"massKg":"2"}]}
        v36={"integritySha256":"v36"}
        part={"integritySha256":"partition"}
        audit={"integritySha256":"audit","sourceBoundRegistryAudit":{
            "acceptedMcqDistractorTaskCount":2},
            "independentlyPreviouslyAcceptedAcademicTasks":2}
        receipt={"status":a._STATUS,"sourceSha256":a._SOURCE_SHA,
                 "candidateSha256":a._CANDIDATE_SHA,"signedV36Sha256":"v36",
                 "thirdSignedV36PartitionSha256":"partition",
                 "signedRegistryAuditSha256":"audit",
                 "previousAcademicTaskIds":old["acceptedAcademicTaskIds"],
                 "previousSiExplanationReceiptSha256":"previous",
                 "newScientificProof":proof,"newIndependentlyAdmittedAcademicTasks":1,
                 "totalAcademicTaskAcceptances":30,"fullAcademicTasksStillOpen":399,
                 "completeAcademicProofGatesStillOpen":90,"fullAcademicActivityPASS":0,
                 "newProviderCalls":0,"publicationAuthorized":False}
        def check(candidate):
            with (patch.object(a,"_original_proof",return_value=(v36,part,proof)),
                  patch.object(a,"_prior",return_value=old),
                  patch.object(a,"_signed",side_effect=[candidate,audit])):
                return a._verify_receipt(private=Path("."),ready=ready,historical=False)
        self.assertEqual(check(receipt)[0],receipt)
        for field,value in (("signedV36Sha256","forged"),
                            ("previousSiExplanationReceiptSha256","forged"),
                            ("newScientificProof",{"taskId":"t"*64,"models":[]})):
            with self.subTest(field=field),self.assertRaisesRegex(ValueError,"IMMUTABLE_RECEIPT_CHANGED"):
                check({**receipt,field:value})


@skipUnless(os.name == "nt" and os.environ.get("BOSLA_OWNER_ACADEMIC_TESTS") == "1",
            "Original selected Serway PDF and signed V36 are owner-only")
class OwnerNewtonExplanationAdmission(TestCase):
    def test_original_serway_and_signed_third_partition(self):
        private = Path(os.environ["LOCALAPPDATA"]) / "Microvid" / "BoslaV3ReviewYoga6"
        state = a.read_long_horizon_development(private)
        ready = {key: state[key] for key in ("gitHead", "proposalSha256")}
        _, partition, proof = a._original_proof(private=private, ready=ready, historical=False)
        signed_rows = [row for row in partition["activity"]["evidenceRows"]
                       if row["taskId"] == proof["taskId"]]
        self.assertEqual(len(signed_rows), 1)
        self.assertNotIn("surfacePath", signed_rows[0])
        self.assertEqual(signed_rows[0]["surfaceSha256"], proof["surfaceSha256"])
        self.assertIs(proof["academicTaskAccepted"], False)

        _, _, _, source, candidate = a._bound_inputs(private, ready)
        read_bytes = Path.read_bytes

        def changed_candidate(path):
            original = read_bytes(path)
            return original + b" " if path == candidate else original

        with patch.object(Path, "read_bytes", changed_candidate), self.assertRaisesRegex(
                ValueError, "BSA297_AUTHENTIC_SERWAY_SOURCE_AND_CANDIDATE_REQUIRED"):
            science.independently_prove_newton_explanation(source_pdf=source, candidate_path=candidate)
