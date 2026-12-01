"""BSA316 new explanation producer and owner receipt chain negative controls."""
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless
from unittest.mock import patch

from app_generator.validation import section91_third_law_explanation_proof as p
from app_generator.validation import section91_semantic_task_executor as executor
from app_generator.validation.full_semantic_proof_queue import plan_full_semantic_proofs
from app_generator.validation.malay_conservation_lexicon import ROOTS, _replace_in_malay
from app_generator.runtime import v3_third_law_explanation_academic_admission as a

_PACKAGE = Path(__file__).resolve().parents[1] / "content/chapter-9/section-9-1/package.json"
_ORIGIN = {"gitHead": "a" * 40, "proposalSha256": "b" * 64}
_CURRENT = {"gitHead": "c" * 40, "proposalSha256": "d" * 64}
_AXIOMS = {
    "third law": 3,
    "time rate of change of the linear momentum": 1,
    "defined to be the product of the mass and velocity": 1,
}
_EXTRACTED_FIXTURE = ["equal in magnitude opposite in direction"]


def _candidate_bytes() -> bytes:
    package = json.loads(_PACKAGE.read_bytes())
    revised = _replace_in_malay(package, "", [], {root: 0 for root, _, _ in ROOTS})
    return (json.dumps(revised, ensure_ascii=False, indent=2) + "\n").encode("utf8")


def _explanation_task(package: dict, source_sha: str) -> dict:
    queue = plan_full_semantic_proofs(package=package, source_sha256=source_sha)
    task, = (row for row in queue["tasks"] if row["activityId"] == p._ACTIVITY
             and row["kind"] == "COMPLETE_SCIENTIFIC_MEANING"
             and row["surfacePath"] == "explanation")
    return task


class ThirdLawExplanation(TestCase):
    def test_exact_models_and_mutation(self):
        for row in p._pair_models():
            p._reparse_physics(row)
            self.assertEqual(row["totalMomentumBefore"], row["totalMomentumAfter"])
            self.assertNotEqual(row["particle1MomentumBefore"], row["particle1MomentumAfter"])
        bad = deepcopy(p._pair_models()[0])
        bad["forceOn1"] = "0"
        with self.assertRaises(ValueError):
            p._reparse_physics(bad)

    def test_source_bound_restart_falsification(self):
        with TemporaryDirectory() as folder:
            source = Path(folder)/"source.pdf"
            candidate = Path(folder)/"candidate.json"
            source.write_bytes(b"test-only source digest sentinel")
            candidate.write_bytes(_candidate_bytes())
            self.assertEqual(sha256(candidate.read_bytes()).hexdigest(), a._CANDIDATE_SHA)
            with patch.object(p, "extract_pages", side_effect=AssertionError("unpinned extraction")):
                with self.assertRaisesRegex(ValueError, "AUTHENTIC_SERWAY"):
                    p.independently_prove_third_law_explanation(source_pdf=source, candidate_path=candidate)
            anchors = [{} for _ in range(5)]
            anchors[4] = {"activityId":p._ACTIVITY,"uniquePagePassageLocated":True,
                          "physicalPage":1,"passageSha256":"a"*64}
            source_sha = sha256(source.read_bytes()).hexdigest()
            with (patch.object(p, "_SOURCE_SHA", source_sha),
                  patch.object(p, "_source_axioms", return_value=_AXIOMS),
                  patch.object(p, "extract_pages", return_value=_EXTRACTED_FIXTURE) as extract,
                  patch.object(p, "_source_activity_anchors", return_value=anchors)):
                proof = p.independently_prove_third_law_explanation(source_pdf=source, candidate_path=candidate)
                task = _explanation_task(json.loads(candidate.read_bytes()), source_sha)
                self.assertEqual(proof["taskId"], task["taskId"])
                self.assertEqual(proof["surfaceSha256"], task["surfaceSha256"])
                self.assertEqual(proof,p.independently_prove_third_law_explanation(source_pdf=source,candidate_path=candidate))
                forged=deepcopy(proof)
                forged["models"][0]["forceOn1"]="0"
                forged["witnessSha256"]=p._digest({k:v for k,v in forged.items() if k!="witnessSha256"})
                with self.assertRaises(ValueError):
                    p.independently_check_third_law_explanation_witness(forged)
                candidate.write_bytes(candidate.read_bytes()+b" ")
                with self.assertRaisesRegex(ValueError,"AUTHENTIC_SERWAY"):
                    p.independently_prove_third_law_explanation(source_pdf=source,candidate_path=candidate)

                candidate.write_bytes(_candidate_bytes())

                def mutate_source(_):
                    source.write_bytes(b"changed while extracting")
                    return _EXTRACTED_FIXTURE

                extract.side_effect = mutate_source
                with self.assertRaisesRegex(ValueError, "SOURCE_CHANGED_DURING_EXTRACTION"):
                    p.independently_prove_third_law_explanation(source_pdf=source, candidate_path=candidate)

    def test_frozen_v20_trilingual_surface(self):
        raw = _candidate_bytes()
        self.assertEqual(sha256(raw).hexdigest(), a._CANDIDATE_SHA)
        revised = json.loads(raw)
        original = json.loads(_PACKAGE.read_bytes())
        activity = revised["activities"][4]
        self.assertEqual(p._locales(activity["prompt"],p._PROMPT),p._PROMPT)
        self.assertEqual(p._locales(activity["explanation"],p._EXPLANATION),p._EXPLANATION)
        self.assertNotEqual(_explanation_task(original, a._SOURCE_SHA)["taskId"],
                            _explanation_task(revised, a._SOURCE_SHA)["taskId"])
        with self.assertRaisesRegex(ValueError, "FROZEN_THIRD_LAW_EXPLANATION_CHANGED"):
            p._locales(original["activities"][4]["explanation"], p._EXPLANATION)
        for locale in ("en", "ms", "zh"):
            changed = {**activity["explanation"], locale: activity["explanation"][locale] + "!"}
            with self.subTest(locale=locale), self.assertRaisesRegex(
                    ValueError, "FROZEN_THIRD_LAW_EXPLANATION_CHANGED"):
                p._locales(changed, p._EXPLANATION)

    def test_prior_chain_and_cross_head_restart(self):
        prior={"independentlyAcceptedAcademicTasks":31,"fullAcademicTasksStillOpen":398,
               "acceptedAcademicTaskIds":[str(i) for i in range(31)],
               "completeAcademicProofGatesStillOpen":90,"fullAcademicActivityPASS":0,
               "publicationAuthorized":False,"gliderExplanationReceiptSha256":"prior"}
        with patch.object(a,"verify_glider_explanation_across_git_heads",return_value=prior):
            self.assertEqual(a._prior(Path(".")),prior)
        with patch.object(a,"verify_glider_explanation_across_git_heads",return_value={**prior,"fullAcademicTasksStillOpen":399}):
            with self.assertRaisesRegex(ValueError,"A1_A31_CHAIN"):
                a._prior(Path("."))
        proof={"taskId":"t"*64,"models":p._pair_models()}
        frontier={"gitHead":"a"*40,"proposalSha256":"b"*64,"status":a._FRONTIER_STATUS,
                  "sourceSha256":a._SOURCE_SHA,"candidateSha256":a._CANDIDATE_SHA,
                  "cumulativeAcademicTasksAccepted":32,"fullAcademicTasksStillOpen":397,
                  "completeAcademicProofGatesStillOpen":90,"fullAcademicActivityPASS":0,
                  "publicationAuthorized":False,"newScientificReceiptSha256":"signed",
                  "previousAcademicTaskIds":prior["acceptedAcademicTaskIds"],"newAcceptedTaskId":"t"*64}
        now={"gitHead":"c"*40,"proposalSha256":"d"*64,"sourceSha256":a._SOURCE_SHA,"candidateSha256":a._CANDIDATE_SHA}
        receipt={"integritySha256":"signed","previousGliderExplanationReceiptSha256":"prior"}
        def check(fresh):
            with (patch.object(a,"_read_signed",return_value=frontier),
                  patch.object(a,"read_long_horizon_development",return_value=now),
                  patch.object(a,"_verify_receipt",return_value=(receipt,proof)),
                  patch.object(a,"_original_proof",return_value=({}, {}, fresh)),
                  patch.object(a,"_prior",return_value=prior)):
                return a.verify_third_law_explanation_across_git_heads(private=Path("."))
        self.assertTrue(check(proof)["carriedAcrossGitHead"])
        with self.assertRaisesRegex(ValueError,"SCIENCE_CHANGED_ACROSS_CODE_HEADS"):
            check({**proof,"models":[]})

    def test_signed_fifth_partition_requires_exact_canonical_row(self):
        ready={"gitHead":"a"*40,"proposalSha256":"b"*64}
        proof={"taskId":"t"*64,"surfaceSha256":"s"*64,"newProviderCalls":0,
               "publicationAuthorized":False}
        partition={"integritySha256":"signed","sourceSha256":a._SOURCE_SHA,
                   "candidateSha256":a._CANDIDATE_SHA,"academicPASS":0,
                   "publicationAuthorized":False,"activity":{"activityId":p._ACTIVITY,
                   "evidenceRows":[{"taskId":proof["taskId"],"kind":"COMPLETE_SCIENTIFIC_MEANING",
                                    "status":"BOUNDED_SUPPORT_ONLY_REVIEW_REQUIRED",
                                    "surfaceSha256":proof["surfaceSha256"]}]}}
        v36={"signedPartitionHashes":[{} for _ in range(18)],
             "semanticTasksAutomaticallyDispatched":429,"fullAcademicProofTasksAccepted":0,
             "completeAcademicProofGatesStillOpen":90,"sourceSha256":a._SOURCE_SHA,
             "publicationAuthorized":False}
        v36["signedPartitionHashes"][4]={"activityId":p._ACTIVITY,"signedEvidenceSha256":"signed"}
        def run(part):
            with (patch.object(a,"_bound_inputs",return_value=(None,v36,None,Path("source.pdf"),Path("candidate.json"))),
                  patch.object(a,"_signed",return_value=part),
                  patch.object(a,"independently_prove_third_law_explanation",return_value=proof),
                  patch.object(a,"independently_check_third_law_explanation_witness")):
                return a._original_proof(private=Path("."),ready=ready,historical=False)
        self.assertEqual(run(partition)[2],proof)
        for field in ("taskId","kind","status","surfaceSha256"):
            changed=deepcopy(partition)
            changed["activity"]["evidenceRows"][0][field]="forged"
            with self.subTest(field=field),self.assertRaisesRegex(ValueError,"SCIENCE_NOT_REPROVEN"):
                run(changed)
        duplicate=deepcopy(partition)
        duplicate["activity"]["evidenceRows"].append(deepcopy(duplicate["activity"]["evidenceRows"][0]))
        with self.assertRaisesRegex(ValueError,"SCIENCE_NOT_REPROVEN"):
            run(duplicate)

    def test_v20_executor_rows_admit_and_restart_across_heads(self):
        private = Path(self.enterContext(TemporaryDirectory()))
        (private / "long-horizon-development").mkdir()
        source = private / "source-fixture"
        source.write_bytes(b"test-only source digest sentinel")
        source_sha = sha256(source.read_bytes()).hexdigest()
        candidate = private / "candidate.json"
        candidate.write_bytes(_candidate_bytes())
        self.assertEqual(sha256(candidate.read_bytes()).hexdigest(), a._CANDIDATE_SHA)
        task = _explanation_task(json.loads(candidate.read_bytes()), source_sha)
        bindings = {"sourceSha256": source_sha, "candidateSha256": a._CANDIDATE_SHA,
                    "publicationAuthorized": False}
        anchors = [{"uniquePagePassageLocated": True} for _ in range(18)]
        anchors[4].update(activityId=p._ACTIVITY, physicalPage=1, passageSha256="e" * 64)
        axioms = {**_AXIOMS, **{f"fixture-{i}": 1 for i in range(6)}}
        for module in (p, executor):
            self.enterContext(patch.multiple(
                module, _SOURCE_SHA=source_sha, _source_axioms=lambda *_: axioms,
                extract_pages=lambda *_: _EXTRACTED_FIXTURE, _source_activity_anchors=lambda **_: anchors,
            ))
        self.enterContext(patch.object(a, "_SOURCE_SHA", source_sha))
        activity = executor.audit_semantic_backlog(
            source_pdf=source, candidate_path=candidate,
        )["activityEvidenceRows"][4]
        row, = (row for row in activity["evidenceRows"] if row["taskId"] == task["taskId"])
        self.assertNotIn("surfacePath", row)
        v36_by_head = {}
        for ready in (_ORIGIN, _CURRENT):
            folder = a._folder(private, ready)
            folder.mkdir(parents=True)
            part = a._v6_checkpoint(folder / "V36_PARTITION_05.json", {
                **ready, **bindings, "activity": activity, "academicPASS": 0,
            })
            partitions = [{} for _ in range(18)]
            partitions[4] = {"activityId": p._ACTIVITY, "signedEvidenceSha256": part["integritySha256"]}
            v36_by_head[ready["gitHead"]] = {
                "sourceSha256": source_sha, "publicationAuthorized": False,
                "signedPartitionHashes": partitions, "integritySha256": part["integritySha256"],
                "semanticTasksAutomaticallyDispatched": 429, "fullAcademicProofTasksAccepted": 0,
                "completeAcademicProofGatesStillOpen": 90,
            }

        origin_folder = a._folder(private, _ORIGIN)
        audit = a._v6_checkpoint(origin_folder / a._REGISTRY_RECEIPT, {
            **_ORIGIN, **bindings, "independentlyPreviouslyAcceptedAcademicTasks": 2,
            "sourceBoundRegistryAudit": {"acceptedMcqDistractorTaskCount": 2},
        })
        prior = {"acceptedAcademicTaskIds": [f"{i:064x}" for i in range(31)],
                 "gliderExplanationReceiptSha256": "f" * 64}
        verified_audit = {
            "gitHead": _ORIGIN["gitHead"], "independentlyAcceptedAcademicTasks": 2,
            "signedV36Sha256": v36_by_head[_ORIGIN["gitHead"]]["integritySha256"],
            "registryReceiptSha256": audit["integritySha256"],
        }

        def bound_inputs(root, ready, *, allow_historical):
            return a._folder(root, ready), v36_by_head[ready["gitHead"]], None, source, candidate

        with (patch.object(a, "_bound_inputs", side_effect=bound_inputs) as bind,
              patch.object(a, "_prior", return_value=prior),
              patch.object(a, "verify_registry_audit", return_value=verified_audit),
              patch.object(a, "read_long_horizon_development", return_value={**_ORIGIN, **bindings}) as latest):
            admitted = a.admit_third_law_explanation(private=private)
            receipt = origin_folder / a._RECEIPT
            before = receipt.read_bytes()
            self.assertEqual(admitted["acceptedAcademicTaskIds"], [*prior["acceptedAcademicTaskIds"], task["taskId"]])
            latest.return_value = {**_CURRENT, **bindings}
            bind.reset_mock()
            with (patch.object(a, "_v6_checkpoint", side_effect=AssertionError("restart signed a receipt")),
                  patch.object(a, "_write_latest", side_effect=AssertionError("restart changed frontier"))):
                reopened = a.admit_third_law_explanation(private=private)
            self.assertEqual([(call.args[1], call.kwargs["allow_historical"]) for call in bind.call_args_list],
                             [(_ORIGIN, True), (_CURRENT, False)])
            self.assertTrue(reopened["carriedAcrossGitHead"])
            self.assertEqual(reopened["thirdLawExplanationReceiptSha256"], admitted["thirdLawExplanationReceiptSha256"])
            self.assertEqual(reopened["completeAcademicProofGatesStillOpen"], 90)
            self.assertEqual(receipt.read_bytes(), before)


@skipUnless(os.name == "nt" and os.environ.get("BOSLA_OWNER_ACADEMIC_TESTS") == "1",
            "Original selected Serway source and signed V36 are owner-only")
class OwnerThirdLawExplanation(TestCase):
    def test_original_serway_and_signed_fifth_partition(self):
        private = Path(os.environ["LOCALAPPDATA"]) / "Microvid" / "BoslaV3ReviewYoga6"
        state = a.read_long_horizon_development(private)
        ready = {key: state[key] for key in ("gitHead", "proposalSha256")}
        _, partition, proof = a._original_proof(private=private, ready=ready, historical=False)
        _, _, _, source, candidate = a._bound_inputs(private, ready)
        task = _explanation_task(json.loads(candidate.read_bytes()), a._SOURCE_SHA)
        row, = (row for row in partition["activity"]["evidenceRows"] if row["taskId"] == task["taskId"])
        self.assertEqual(proof["taskId"], row["taskId"])
        self.assertEqual(proof["surfaceSha256"], row["surfaceSha256"])
        self.assertIs(proof["academicTaskAccepted"], False)

        read_bytes = Path.read_bytes
        for path in (source, candidate):
            def changed_bytes(target):
                raw = read_bytes(target)
                return raw + b" " if target == path else raw

            with (self.subTest(binding="source" if path == source else "candidate"),
                  patch.object(Path, "read_bytes", changed_bytes),
                  self.assertRaisesRegex(ValueError, "BSA316_AUTHENTIC_SERWAY_SOURCE_AND_CANDIDATE_REQUIRED")):
                p.independently_prove_third_law_explanation(source_pdf=source, candidate_path=candidate)
