"""BSA415 non-Codex browser author: real state-machine and hostile tests."""
from __future__ import annotations
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
import json

from app_generator.runtime import v3_noncodex_browser_science_worker as p
from app_generator.runtime.v3_noncodex_browser_adapter import (
    NonCodexChromeBrowser, BrowserAuth,
)
from scripts import bosla_bsa415_browser_noncodex_author as ctl


def job(count=105, task_id="a"*64, head="b"*40):
    return p.SourceBoundJob(
        task_id=task_id, base_head=head,
        source_sha="c"*64, candidate_sha="d"*64,
        signed_count=count, activity_id="act-int-01-scalar-vs-vector-class",
        kind="COMPLETE_SCIENTIFIC_MEANING", surface_path="answerLogic",
        surface_sha="e"*64)


def queue(j=None):
    j = j or job()
    return dict(
        status="BSA411_VERIFIED_SIGNED_EXCLUSION_PENDING_SCIENCE_PROOF",
        sourceSha256=j.source_sha, independentScienceProofStillRequired=True,
        academicAcceptanceAdvanced=False, newAcademicAdmissions=0,
        signedAcademicCount=j.signed_count,
        pendingAcademicCount=429-j.signed_count,
        firstEligible=[dict(
            taskId=j.task_id, activityId=j.activity_id, kind=j.kind,
            surfacePath=j.surface_path, surfaceSha256=j.surface_sha)])


def response(j=None, overrides=None):
    j=j or job()
    obj = dict(
        kind="BOSLA_CODE_PROPOSAL", taskId=j.task_id,
        baseHead=j.base_head, sourceSha256=j.source_sha,
        files=[
            {"path":"app_generator/validation/bsa415_classification_proof.py",
             "content":"from fractions import Fraction\n\ndef is_vector(name):\n    return name in ('velocity','momentum')\n"},
            {"path":"tests/test_bsa415_classification_proof.py",
             "content":"import unittest\n\nclass TestModel(unittest.TestCase):\n    def test_placeholder(self):\n        self.assertTrue(True)\n"},
        ])
    if overrides:
        obj.update(overrides)
    return json.dumps(obj)


class FakeBrowser:
    def __init__(self, ready=False, reply=None):
        self.ready = ready
        self.reply = reply
        self.send_count = 0
        self.close_count = 0
        self.check_count = 0
        self.reconcile_count = 0
        self.prepare_count = 0
        self.ui_send_ready = True

    def prepare_send(self, key, prompt):
        self.prepare_count += 1
        if not self.ui_send_ready:
            raise p.AuthorHold("BSA415_UI_NOT_READY_BEFORE_SEND_NO_JOURNAL")

    def check_ready(self, key):
        self.check_count += 1
        return BrowserAuth(
            authenticated=self.ready, visible_login=not self.ready,
            account_control=self.ready, composer_ready=True)

    def send_once(self, key, prompt, *, journal_written):
        self.send_count += 1
        assert journal_written
        reply = self.reply.get(key) if isinstance(self.reply, dict) else self.reply
        return reply, "https://chatgpt.com/c/test-proposal"

    def reconcile(self, key):
        self.reconcile_count += 1
        reply = self.reply.get(key) if isinstance(self.reply, dict) else self.reply
        return reply, "https://chatgpt.com/c/test-proposal"

    def close(self):
        self.close_count += 1


class BrowserScienceAuthorProtocol(TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.state=self.root/"private"
        self.repo=self.root/"repo"
        self.repo.mkdir()
        self.j=job()
        self.surface={"en":"Momentum and velocity vectors; mass and energy scalars",
                      "ms":"Momentum dan halaju vektor",
                      "zh":"中文向量与标量"}

    def test_signed_queue_exclusion_is_mandatory_and_no_duplicate(self):
        selected=p.select_job(queue(self.j),head=self.j.base_head,
                              source_sha=self.j.source_sha,candidate_sha=self.j.candidate_sha)
        self.assertEqual(selected.task_id,self.j.task_id)
        for change in (
            {"academicAcceptanceAdvanced":True},
            {"status":"CLAIMED_FINISHED"},
            {"newAcademicAdmissions":1},
            {"pendingAcademicCount":325},
            {"sourceSha256":"f"*64},
            {"firstEligible":[]},
        ):
            q={**queue(self.j),**change}
            with self.subTest(change=change), self.assertRaises(p.AuthorHold):
                p.select_job(q,head=self.j.base_head,
                             source_sha=self.j.source_sha,candidate_sha=self.j.candidate_sha)

    def test_unauthenticated_browser_never_writes_send_journal(self):
        backend=FakeBrowser(ready=False)
        out=ctl._cycle(browser=backend,job=self.j,surface=self.surface,
                       state=self.state,source_repo=self.repo,send=True)
        self.assertEqual(out["status"],"BSA415_BROWSER_AUTH_REQUIRED")
        self.assertFalse(out["workerStarted"])
        self.assertEqual(backend.send_count,0)
        self.assertFalse(p.attempt_path(self.state,self.j).exists())

    def test_write_ahead_one_send_quarantine_and_no_execution(self):
        backend=FakeBrowser(ready=True,reply=response(self.j))
        first=ctl._cycle(browser=backend,job=self.j,surface=self.surface,
                         state=self.state,source_repo=self.repo,send=True)
        self.assertEqual(first["status"],"BSA415_MODEL_PROPOSAL_QUARANTINED")
        self.assertEqual(backend.send_count,1)
        self.assertFalse(first["academicAcceptanceAdvanced"])
        artifact=self.state/("quarantine-"+self.j.identity+".json")
        obj=json.loads(artifact.read_text())
        self.assertEqual(obj["status"],"QUARANTINED_UNTRUSTED_CODE")
        self.assertFalse(obj["independentSourceVerified"])
        self.assertFalse((self.repo/"app_generator/validation/bsa415_classification_proof.py").exists())
        second=ctl._cycle(browser=backend,job=self.j,surface=self.surface,
                          state=self.state,source_repo=self.repo,send=True)
        self.assertEqual(second["status"],"BSA415_PREVIOUS_PROPOSAL_REVIEW_REQUIRED")
        self.assertEqual(backend.send_count,1)

    def test_missing_send_control_does_not_poison_write_ahead_journal(self):
        browser=FakeBrowser(ready=True,reply=response(self.j))
        browser.ui_send_ready=False
        outcome=ctl._cycle(
            browser=browser,job=self.j,surface=self.surface,
            state=self.state,source_repo=self.repo,send=True)
        self.assertEqual(outcome["status"],"BSA415_PRE_SEND_UI_NOT_READY")
        self.assertEqual(browser.send_count,0)
        self.assertFalse(p.attempt_path(self.state,self.j).exists())
        # A repaired UI can safely perform its FIRST actual Send.
        browser.ui_send_ready=True
        restored=ctl._cycle(
            browser=browser,job=self.j,surface=self.surface,
            state=self.state,source_repo=self.repo,send=True)
        self.assertEqual(restored["status"],"BSA415_MODEL_PROPOSAL_QUARANTINED")
        self.assertEqual(browser.send_count,1)

    def test_crashed_or_ambiguous_send_is_never_replayed(self):
        prompt=p.build_prompt(self.j,self.surface)
        p.record_send_intent(self.state,self.j,prompt)
        backend=FakeBrowser(ready=True,reply=None)
        out=ctl._cycle(browser=backend,job=self.j,surface=self.surface,
                       state=self.state,source_repo=self.repo,send=True)
        self.assertEqual(out["status"],"BSA415_AMBIGUOUS_ONE_SEND_NO_REPLAY")
        self.assertEqual(backend.reconcile_count,1)
        self.assertEqual(backend.send_count,0)
        self.assertEqual(p._read_json(p.attempt_path(self.state,self.j))["status"],
                         "SEND_OUTCOME_UNCERTAIN")
        backend.reply=response(self.j)
        recovered=ctl._cycle(browser=backend,job=self.j,surface=self.surface,
                             state=self.state,source_repo=self.repo,send=True)
        self.assertEqual(recovered["status"],"BSA415_MODEL_PROPOSAL_QUARANTINED")
        self.assertEqual(backend.send_count,0)

    def test_mutated_model_or_risky_code_cannot_be_staged(self):
        invalid=[
            {"taskId":"f"*64},
            {"baseHead":"f"*40},
            {"sourceSha256":"f"*64},
            {"files":[
                {"path":"../repo/evil.py","content":"import unittest\n"},
                {"path":"tests/test_bsa415_stuff.py","content":"import unittest\n"}]},
            {"files":[
                {"path":"app_generator/validation/bsa415_unsafe.py",
                 "content":"import subprocess\n"},
                {"path":"tests/test_bsa415_dummy.py",
                 "content":"import unittest\n"}]},
            {"files":[
                {"path":"app_generator/validation/bsa415_bad.py",
                 "content":"def failed(:\n"},
                {"path":"tests/test_bsa415_dummy.py",
                 "content":"import unittest\n"}]},
        ]
        for replacement in invalid:
            with self.subTest(change=replacement),self.assertRaises(p.AuthorHold):
                p.parse_untrusted_proposal(response(self.j,replacement),self.j,self.repo)
        self.assertFalse((self.state/("quarantine-"+self.j.identity+".json")).exists())

    def test_existing_source_file_or_symlink_cannot_be_overwritten(self):
        target=self.repo/"app_generator/validation/bsa415_classification_proof.py"
        target.parent.mkdir(parents=True)
        target.write_text("permanent real source")
        with self.assertRaisesRegex(p.AuthorHold,"EXISTING_SOURCE"):
            p.parse_untrusted_proposal(response(self.j),self.j,self.repo)
        self.assertEqual(target.read_text(),"permanent real source")

    def test_no_false_model_response_success(self):
        b=FakeBrowser(ready=True,reply="The answer is good and passed")
        out=ctl._cycle(browser=b,job=self.j,surface=self.surface,
                       state=self.state,source_repo=self.repo,send=True)
        self.assertEqual(out["journalStatus"],"MODEL_REPLY_REJECTED")
        self.assertFalse(out["academicAcceptanceAdvanced"])
        self.assertFalse(any(self.state.glob("quarantine-*")))

    def test_next_task_requires_genuinely_new_signed_owner_head(self):
        old=self.j
        good=job(count=106,task_id="f"*64,head="1"*40)
        out=p.dispatch_after_signed_acceptance(old,good,106)
        self.assertEqual(out["newId"],good.task_id)
        self.assertFalse(out["academicAcceptanceAdvancedByThisFunction"])
        for new,count in [(good,105),(old,106),(job(count=106,head=old.base_head),106)]:
            with self.subTest(count=count,new=new.task_id),self.assertRaises(p.AuthorHold):
                p.dispatch_after_signed_acceptance(old,new,count)

    def test_loop_advances_from_login_gate_to_one_quarantined_proposal(self):
        backend=FakeBrowser(ready=False,reply=response(self.j))
        def enable_after_first_wait(secs):
            backend.ready=True
        ticks=[0]
        def ticking():
            ticks[0] += 10
            return ticks[0]
        def bootstrap(*args,**kwargs):
            return {"status":"BSA396_PORTABLE_FIVE_GATE_BOOTSTRAP_VERIFIED",
                    "git":{"localSha":self.j.base_head,"mainSha":self.j.base_head,
                           "branch":""}}
        with patch.object(ctl.g,"bootstrap",side_effect=bootstrap),\
             patch.object(ctl,"_verified_source_task",
                          return_value=(self.j,self.surface)):
            result=ctl.run(
                root=self.repo,private=self.root,source=self.root/"source.pdf",
                candidate=self.root/"candidate.json",master=self.root/"master.md",
                live_sha=self.j.source_sha,live_revision="rev",
                state=self.state,browser=backend,send=True,loop=True,
                sleeper=enable_after_first_wait,
                monotonic=ticking,max_lease_seconds=31)
        self.assertEqual(result["status"],"BSA415_FRESH_DRIVE_SESSION_LEASE_EXPIRED")
        self.assertEqual(backend.check_count,2)
        self.assertEqual(backend.send_count,1)
        self.assertEqual(backend.close_count,1)
        self.assertEqual(p._read_json(p.attempt_path(self.state,self.j))["status"],
                         "PROPOSAL_QUARANTINED")

    def test_browser_send_without_durable_journal_is_denied(self):
        browser=NonCodexChromeBrowser(
            debugger_port=9222,
            webdriver_factory=lambda *_: object())
        with self.assertRaisesRegex(p.AuthorHold,"DURABLE_PRECALL"):
            browser.send_once(self.j.identity,"proposal",journal_written=False)

    def test_source_job_rejects_bool_count_and_bad_hash(self):
        with self.assertRaises(p.AuthorHold):
            job(count=True)
        with self.assertRaises(p.AuthorHold):
            job(task_id="not-a-digest")

    def test_independently_accepted_a106_dispatches_a107_without_new_prompt(self):
        # A fully independent owner/gitreconcile boundary is injected, not
        # faked by model replies. A model response alone cannot advance tasks.
        old=self.j
        nxt=job(count=106,task_id="f"*64,head="1"*40)
        backend=FakeBrowser(ready=True,
                            reply={old.identity:response(old),nxt.identity:response(nxt)})
        old_surface=self.surface
        next_surface={"en":"Vector and scalar source-bound explanation"}
        prior_dispatch=0
        ticks=[0]
        def ticking():
            ticks[0] += 10
            return ticks[0]
        def after_wait(secs):
            nonlocal prior_dispatch
            prior_dispatch += 1
            if prior_dispatch == 1:
                flag=self.state.parent/"BoslaBSA400"/"last-completed.json"
                flag.parent.mkdir(parents=True)
                flag.write_text(json.dumps({"scientificAccepted":106}),encoding="utf8")
        def bootstrap(*args,**kwargs):
            return {"status":"BSA396_PORTABLE_FIVE_GATE_BOOTSTRAP_VERIFIED",
                    "git":{"localSha":old.base_head,
                           "mainSha":old.base_head,"branch":""}}
        with patch.object(ctl.g,"bootstrap",side_effect=bootstrap),\
             patch.object(ctl.g,"git_reconcile",
                          return_value={"localSha":nxt.base_head,
                                        "mainSha":nxt.base_head,"branch":""}),\
             patch.object(ctl,"_verified_source_task",
                          side_effect=[(old,old_surface),(nxt,next_surface)]):
            result=ctl.run(
                root=self.repo,private=self.root,source=self.root/"source.pdf",
                candidate=self.root/"candidate.json",master=self.root/"master.md",
                live_sha=old.source_sha,live_revision="rev",
                state=self.state,browser=backend,send=True,loop=True,
                sleeper=after_wait,monotonic=ticking,
                max_lease_seconds=41)
        self.assertEqual(result["status"],"BSA415_FRESH_DRIVE_SESSION_LEASE_EXPIRED")
        self.assertEqual(backend.send_count,2)
        self.assertEqual(backend.close_count,1)
        dispatch=json.loads((self.state/("dispatch-"+old.identity+".json")).read_text())
        self.assertEqual(dispatch["newId"],nxt.task_id)
        self.assertEqual(dispatch["verifiedCount"],106)
        self.assertFalse(dispatch["academicAcceptanceAdvancedByThisFunction"])

    def test_incomplete_model_stream_is_not_accepted(self):
        # Parsing cannot allow an incomplete streamed reply to be quarantined.
        with self.assertRaises(p.AuthorHold):
            p.parse_untrusted_proposal('{"kind":"BOSLA_CODE_PROPOSAL","files":[',self.j,self.repo)

    def test_prior_journal_crash_never_sends_if_new_browser_is_ready(self):
        p.record_send_intent(self.state,self.j,p.build_prompt(self.j,self.surface))
        backend=FakeBrowser(ready=True,reply=None)
        for _ in range(3):
            result=ctl._cycle(browser=backend,job=self.j,surface=self.surface,
                              state=self.state,source_repo=self.repo,send=True)
            self.assertEqual(result["status"],"BSA415_AMBIGUOUS_ONE_SEND_NO_REPLAY")
        self.assertEqual(backend.send_count,0)
        self.assertEqual(backend.reconcile_count,3)


if __name__=="__main__":
    import unittest
    unittest.main()
