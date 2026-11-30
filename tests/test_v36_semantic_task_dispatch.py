"""BSA264 independent task-queue dispatch, negative source and fault isolation."""
from __future__ import annotations
from contextlib import redirect_stderr, redirect_stdout
from hashlib import sha256
from io import StringIO
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless
from unittest.mock import patch

from app_generator.validation import section91_semantic_task_executor as runner
from app_generator.runtime import v3_post_v35_semantic_task_dispatch as v36
from app_generator.runtime import v3_auto_development_handoff as chain
from app_generator.runtime import v3_long_horizon_development as horizon
from app_generator.runtime import v3_persistent_academic_failure_recovery as recovery
from scripts import run_v3_yoga6_recovery_worker as worker

ROOT=Path(__file__).resolve().parents[1]
PKG=ROOT/"content"/"chapter-9"/"section-9-1"/"package.json"

class SemanticTasks(TestCase):
    def synthetic(self,mutate=None,inject=None,drift=None):
        with TemporaryDirectory() as td:
            source=Path(td)/"source.pdf"
            source.write_bytes(b"synthetic negative-test-only source")
            candidate=Path(td)/"candidate.json"
            data=json.loads(PKG.read_text(encoding="utf8"))
            if mutate:
                mutate(data)
            candidate.write_text(json.dumps(data,ensure_ascii=False),encoding="utf8")
            hashes=(sha256(source.read_bytes()).hexdigest(),
                    sha256(candidate.read_bytes()).hexdigest())

            def extract(_source):
                if drift == "source":
                    source.write_bytes(b"changed identity")
                if drift == "candidate":
                    candidate.write_bytes(b"changed identity")
                return ("", "", "")

            with (patch.object(runner,"_SOURCE_SHA",hashes[0]),
                  patch.object(runner,"_CANDIDATE_SHA",hashes[1]),
                  patch.object(runner,"_source_axioms",return_value={
                      "law"+str(i):1 for i in range(9)}),
                  patch.object(runner,"extract_pages",side_effect=extract),
                  patch.object(runner,"_source_activity_anchors",
                      return_value=[{"uniquePagePassageLocated":True}]*18)):
                return runner.audit_semantic_backlog(
                    source_pdf=source,candidate_path=candidate,
                    _injected_activity_failure=inject)

    def test_all_429_tasks_receive_independent_evidence_disposition(self):
        e=self.synthetic()
        self.assertEqual(e["totalTaskCount"],429)
        self.assertEqual(sum(e["taskDispositionCounts"].values()),429)
        self.assertEqual(len(e["activityEvidenceRows"]),18)
        self.assertEqual(e["sourceAnchorsRechecked"],18)
        self.assertEqual(e["formalModelsRecomputed"],18)
        self.assertEqual(e["visualNecessityUndecided"],18)
        self.assertEqual(e["fullAcademicProofTasksAccepted"],0)
        self.assertEqual(e["fullAcademicProofTasksStillOpen"],429)
        self.assertEqual(e["fullAcademicPASS"],0)
        self.assertFalse(e["publicationAuthorized"])

    def test_private_signed_partitions_fit_bounded_restart_limit(self):
        result=self.synthetic()
        for row in result["activityEvidenceRows"]:
            encoded=json.dumps(row,ensure_ascii=False,sort_keys=True)
            self.assertLess(len(encoded.encode("utf8")),9500)

    def test_one_broken_activity_quarantined_without_stranding_17(self):
        base=self.synthetic()
        aid=base["activityEvidenceRows"][3]["activityId"]
        e=self.synthetic(inject=aid)
        self.assertGreater(e["quarantinedTaskCount"],0)
        self.assertLess(e["quarantinedTaskCount"],429)
        self.assertEqual(e["totalTaskCount"],429)
        for row in e["activityEvidenceRows"]:
            if row["activityId"]!=aid:
                self.assertEqual(
                    row["evidenceRows"],
                    next(x for x in base["activityEvidenceRows"]
                         if x["activityId"]==row["activityId"])["evidenceRows"])

    def test_wrong_formal_answer_not_promoted_to_proof(self):
        def wrong(data):
            data["activities"][13]["interaction"]["correctOrder"].reverse()
        with self.assertRaisesRegex(ValueError,"ANSWER_KEY_DEFECT"):
            self.synthetic(wrong)

    def test_bad_single_source_denied(self):
        with TemporaryDirectory() as td:
            pdf=Path(td)/"source.pdf";pdf.write_bytes(b"wrong source")
            can=Path(td)/"package.json";can.write_text("{}")
            with self.assertRaisesRegex(ValueError,"INTEGRITY"):
                runner.audit_semantic_backlog(
                    source_pdf=pdf,candidate_path=can)

    def test_v36_audit_rejects_input_drift_during_extraction(self):
        for drift, error in (("source", "SOURCE_HASH_MISMATCH_AFTER_EXTRACTION"),
                             ("candidate", "CANDIDATE_HASH_MISMATCH_AFTER_AUDIT")):
            with self.subTest(drift=drift), self.assertRaisesRegex(ValueError, error):
                self.synthetic(drift=drift)

    def test_signed_predecessor_refusal(self):
        with TemporaryDirectory() as td:
            bad={"status":"UNVERIFIED"}
            with (patch.object(v36,"_preflight",return_value=(
                    Path(td),None,None,None,None)),
                  patch.object(v36,"_signed",return_value=bad)):
                with self.assertRaisesRegex(ValueError,"SIGNED_V35"):
                    v36.run_post_v35_semantic_task_dispatch(
                        ROOT,Path(td),
                        {"gitHead":"a"*40,"proposalSha256":"b"*64},
                        {},{},{},bad)

    def test_real_dispatcher_requires_seven_stages(self):
        statuses=[chain._STATUS29,chain._STATUS30,chain._STATUS31,
                  chain._STATUS32,chain._STATUS34,chain._STATUS35,chain._STATUS36]
        transitions={}
        state=chain._STATUS28
        for i,new in enumerate(statuses):
            def handler(*args, expected=new):
                return {"status":expected,
                        "fullAcademicPASS":0,"newModelCalls":0,
                        "completeAcademicProofGatesStillOpen":90,
                        "publicationAuthorized":False}
            transitions[state]=(new,f"stage{i}",handler)
            state=new
        with patch.dict(chain._TRANSITIONS,transitions,clear=True):
            out=chain.advance_eligible_verified_development_stages(
                repo=ROOT,private=ROOT,ready={},v9={},v11={},v12={},
                prior_stage={"status":chain._STATUS28,
                             "newProviderCalls":0,
                             "publicationAuthorized":False,
                             "formalAcademicPASS":0,
                             "completeAcademicProofGatesStillOpen":90})
        self.assertEqual(out["stagesExecutedThisRun"],7)
        self.assertEqual(out["academicPASS"],0)

    def test_normal_worker_exit_gate_requires_real_task_dispatch(self):
        src=(ROOT/"scripts"/"run_v3_yoga6_recovery_worker.py").read_text(encoding="utf8")
        self.assertIn("privateSemanticTaskDispatch",src)
        self.assertIn("semanticTasksAutomaticallyDispatched",src)
        self.assertIn("activitySignedPartitionCount",src)

    def test_v36_quarantined_lane_or_failed_readback_never_advances_horizon(self):
        record = {
            "status": chain._STATUS36, "publicationAuthorized": False, "fullAcademicPASS": 0,
            "completeAcademicProofGatesStillOpen": 90, "newModelCalls": 0,
        }
        prior = {**record, "status": chain._STATUS28, "newProviderCalls": 0, "formalAcademicPASS": 0}
        args = dict(repo=ROOT, private=ROOT, ready={}, v9={}, v11={}, v12={}, prior_stage=prior,
                    run_independent_lanes=True, persist_long_horizon=True)
        transitions = {chain._STATUS28: (chain._STATUS36, "privateSemanticTaskDispatch", lambda *args: record)}
        with (patch.dict(chain._TRANSITIONS, transitions, clear=True),
              patch.object(chain, "run_safe_isolated_development_lanes") as lanes,
              patch.object(chain, "verify_signed_semantic_dispatch") as verify,
              patch.object(horizon, "persist_long_horizon_development") as persist):
            lanes.return_value = {"status": "INDEPENDENT_SAFE_LANES_ADVANCED_WITH_QUARANTINE"}
            with self.assertRaisesRegex(ValueError, "OWNER_V36_INDEPENDENT_LANES_UNVERIFIED"):
                chain.advance_eligible_verified_development_stages(**args)
            verify.assert_not_called()
            persist.assert_not_called()

            lanes.return_value = {"status": "INDEPENDENT_SAFE_LANES_ALL_VERIFIED"}
            verify.return_value = {**record, "integritySha256": "mismatch"}
            with self.assertRaisesRegex(ValueError, "OWNER_V36_INDEPENDENT_READBACK_MISMATCH"):
                chain.advance_eligible_verified_development_stages(**args)
            persist.assert_not_called()

            verify.return_value = record
            chain.advance_eligible_verified_development_stages(**args)
            persist.assert_called_once()
            self.assertEqual(lanes.call_count, 3)

    def test_normal_worker_propagates_precise_v36_failure_through_wrapper(self):
        parent = json.dumps({
            "status": "BSA276_ELIGIBLE_ACADEMIC_STEP_UNVERIFIED", "errorClass": "ValueError",
            "errorCode": recovery.OWNER_V36_WRAPPER_CODE,
        })
        for error, exact in (
            ("BSA264_PRIVATE_SIGNED_PARTITION_INTEGRITY", "BSA264_PRIVATE_SIGNED_PARTITION_INTEGRITY"),
            ("private source path secret.pdf", "BSA355_OWNER_V36_CHILD_EXCEPTION_REDACTED"),
        ):
            with (self.subTest(exact=exact), patch.dict(os.environ, {"LOCALAPPDATA": str(ROOT)}),
                  patch.object(worker, "checked_private_root", return_value=ROOT),
                  patch.object(worker, "require_authorized_native_review_host"),
                  patch.object(worker, "advance_source_free_until_boundary", side_effect=ValueError(error)),
                  redirect_stdout(StringIO()), redirect_stderr(StringIO()) as stderr):
                self.assertEqual(worker._main_unlocked(["--source-free-advance"]), 3)
                event = stderr.getvalue()
                self.assertNotIn("secret.pdf", event)
                self.assertEqual(recovery.exact_owner_failure_code(event + "x" * 30000 + "\n" + parent), exact)
                self.assertEqual(recovery.exact_owner_failure_code(parent), recovery.OWNER_V36_WRAPPER_CODE)
                if exact == error:
                    self.assertEqual(recovery.classify_owner_failure(exit_code=2, log_excerpt=event + parent),
                                     "SOURCE_OR_SIGNATURE_UNTRUSTED")


@skipUnless(os.name == "nt" and os.environ.get("BOSLA_OWNER_ACADEMIC_TESTS") == "1",
            "Original source and the owner V36 roster are private")
class OwnerSignedSemanticTasks(TestCase):
    def test_original_serway_rechecks_signed_429_task_roster_and_rejects_mutated_partition(self):
        private = Path(os.environ["LOCALAPPDATA"]) / "Microvid" / "BoslaV3ReviewYoga6"
        checkpoint = horizon.read_long_horizon_development(private)
        ready = {key: checkpoint[key] for key in ("gitHead", "proposalSha256")}
        read = v36._signed

        def mutated(folder, name, identity):
            signed = read(folder, name, identity)
            if name == f"{v36._PREFIX}10.json":
                signed["activity"]["evidenceRows"][0]["taskId"] = "0" * 64
            return signed

        with patch.object(v36, "_v6_checkpoint", side_effect=AssertionError("readback attempted a write")):
            verified = v36.verify_signed_semantic_dispatch(private=private, ready=ready)
            self.assertEqual(verified["integritySha256"], checkpoint["signedV36ReceiptSha256"])
            self.assertEqual(verified["semanticTasksAutomaticallyDispatched"], 429)
            self.assertEqual(verified["fullAcademicPASS"], 0)
            with (patch.object(v36, "_signed", side_effect=mutated),
                  self.assertRaisesRegex(ValueError, "PRIVATE_SIGNED_PARTITION_INTEGRITY")):
                v36.verify_signed_semantic_dispatch(private=private, ready=ready)
