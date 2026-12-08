"""BSA435: adversarial conversation retention, safe Archive, no Delete.

All model content, chats and native UIA actions are simulated. Historical
recovery receipts remain authoritative and no test sends a model request.
"""
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
import json

from app_generator.runtime import v3_noncodex_browser_science_worker as protocol
from app_generator.runtime import v3_noncodex_browser_format_repair as format_repair
from app_generator.runtime.v3_noncodex_existing_chrome_uia import ExistingChromeUIABrowser
from scripts import bosla_bsa435_conversation_lifecycle as c


class SafeConversationLifecycleTests(TestCase):
    def setUp(self):
        d=TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.state=Path(d.name)
        self.job=protocol.SourceBoundJob(
            task_id="1"*64,base_head="a"*40,source_sha="2"*64,
            candidate_sha="3"*64,signed_count=106,
            activity_id="act-mcq-07",kind="COMPLETE_SCIENTIFIC_MEANING",
            surface_path="accessibilityText",surface_sha="4"*64)
        self.url=c.PROJECT_CHAT+"6b177c05-d6b0-83ec-9e9b-4b4d9d79e5d5"
        self.raw='{"kind":"BOSLA_CODE_PROPOSAL","files":[{"path":"test.py","content":"yes"}]}'
        self.sha=sha256(self.raw.encode()).hexdigest()
        self.receipt={
            "schemaVersion":1,"jobIdentity":self.job.identity,
            "job":self.job.as_dict(),"status":"PROPOSAL_QUARANTINED",
            "conversationUrl":self.url,"replyConfirmed":True,
            "modelReplySha256":self.sha,
        }
        self.persist_attempt()
        self.preserve_raw()
        self.quarantine()
        self.review()

    def persist_attempt(self):
        protocol._atomic_json(
            self.state/("attempt-"+self.job.identity+".json"),self.receipt)

    def preserve_raw(self):
        protocol.archive_untrusted_rejected_reply(self.state,self.raw)

    def quarantine(self):
        protocol._atomic_json(self.state/("quarantine-"+self.job.identity+".json"),{
            "jobIdentity":self.job.identity,"modelReplySha256":self.sha,
            "status":"QUARANTINED_UNTRUSTED_CODE"})

    def review(self, repair_sha=None):
        evidence=b'{"reviewer":"external-independent","sourceEvidenceChecked":true}'
        name="independent-evidence-proof1234567890.json"
        (self.state/name).write_bytes(evidence)
        protocol._atomic_json(
            self.state/("independent-review-closed-"+self.job.identity+".json"),{
                "status":"BSA435_EXTERNAL_INDEPENDENT_REVIEW_CLOSED",
                "jobIdentity":self.job.identity,
                "originalTaskId":self.job.task_id,
                "modelReplySha256":self.sha,
                "repairReplySha256":repair_sha,
                "originalSourceSha256":self.job.source_sha,
                "frozenCandidateSha256":self.job.candidate_sha,
                "reviewDisposition":"REVIEWED_REJECTED",
                "independentReviewerIsOriginalModel":False,
                "notScientificAdmission":True,
                "reviewEvidenceArtifactName":name,
                "reviewEvidenceSha256":sha256(evidence).hexdigest()})

    def single(self):
        items=c.classify(self.state)
        self.assertEqual(len(items),1)
        return items[0]

    def test_verified_closed_review_and_all_original_bytes_allows_archive_only(self):
        x=self.single()
        self.assertEqual(x["status"],c.ARCHIVE)
        self.assertTrue(x["evidenceVerified"])
        self.assertFalse(x["remoteDeletionPerformed"])

    def test_uncertain_send_never_archive_even_with_fabricated_review(self):
        self.receipt.update(status="SEND_OUTCOME_UNCERTAIN",replyConfirmed=False)
        self.persist_attempt()
        x=self.single()
        self.assertEqual(x["status"],c.ACTIVE)
        self.assertIn("UNRESOLVED_OR_UNCONFIRMED_SEND",x["holds"])

    def test_terminal_reply_not_archivable_without_exact_raw_bytes(self):
        p=self.state/("raw-unreviewed-"+self.sha[:16]+".txt")
        p.unlink()
        x=self.single()
        self.assertEqual(x["status"],c.ACTIVE)
        self.assertIn("COMPLETE_ORIGINAL_MODEL_REPLY_NOT_PRESERVED",x["holds"])

    def test_legacy_parsed_reply_without_raw_is_protected(self):
        self.state.joinpath("raw-unreviewed-"+self.sha[:16]+".txt").write_text("altered")
        self.assertEqual(self.single()["status"],c.ACTIVE)

    def test_independent_review_still_pending_prevents_archiving(self):
        (self.state/("independent-review-closed-"+self.job.identity+".json")).unlink()
        x=self.single()
        self.assertIn("INDEPENDENT_REVIEW_NOT_VERIFIED",x["holds"])
        self.assertEqual(x["status"],c.ACTIVE)

    def test_untrusted_self_review_claim_has_no_effect(self):
        self.receipt["independentlyReviewed"]=True
        self.persist_attempt()
        (self.state/("independent-review-closed-"+self.job.identity+".json")).unlink()
        self.assertEqual(self.single()["status"],c.ACTIVE)

    def test_tampered_review_artifact_denies_archive(self):
        (self.state/"independent-evidence-proof1234567890.json").write_text("{}")
        self.assertIn("INDEPENDENT_REVIEW_NOT_VERIFIED",self.single()["holds"])

    def test_missing_quarantine_denies_archive(self):
        (self.state/("quarantine-"+self.job.identity+".json")).unlink()
        self.assertEqual(self.single()["status"],c.ACTIVE)

    def test_cross_task_same_conversation_is_blocked(self):
        second=protocol.SourceBoundJob(
            task_id="5"*64,base_head=self.job.base_head,
            source_sha=self.job.source_sha,candidate_sha=self.job.candidate_sha,
            signed_count=106,activity_id=self.job.activity_id,
            kind=self.job.kind,surface_path=self.job.surface_path,
            surface_sha=self.job.surface_sha)
        row={**self.receipt,"job":second.as_dict(),"jobIdentity":second.identity}
        protocol._atomic_json(self.state/("attempt-"+second.identity+".json"),row)
        self.assertIn("CROSS_TASK_CONVERSATION_COLLISION",self.single()["holds"])

    def test_project_boundary_rejects_external_chat(self):
        self.receipt["conversationUrl"]="https://chatgpt.com/c/user-private-chat"
        self.persist_attempt()
        with self.assertRaisesRegex(c.LifecycleHold,"NON_PROJECT_CHAT"):
            c.classify(self.state)

    def test_rejected_original_needs_format_repair(self):
        self.receipt["status"]="MODEL_REPLY_REJECTED"
        self.persist_attempt()
        self.assertIn("FORMAT_REPAIR_REQUIRED",self.single()["holds"])

    def terminal_repair(self,fresh=False):
        self.receipt["status"]="MODEL_REPLY_REJECTED"
        self.persist_attempt()
        key=format_repair.repair_id(self.job,self.sha)
        reply="BOSLA_FILE_BEGIN tests/test_bsa415_x.py\nprint('ok')\nBOSLA_FILE_END"
        rawsha=sha256(reply.encode()).hexdigest()
        protocol.archive_untrusted_rejected_reply(self.state,reply)
        row={"repairIdentity":key,"originalIdentity":self.job.identity,
             "originalReplySha256":self.sha,"originalConversationUrl":self.url,
             "originalJob":self.job.as_dict(),
             "status":"REPAIR_MODEL_CODE_REJECTED","replyConfirmed":True,
             "replySha256":rawsha}
        if fresh:
            row["repairConversationUrl"]=c.PROJECT_CHAT+"7b177c05-d6b0-83ec-9e9b-4b4d9d79e5d5"
        protocol._atomic_json(format_repair.repair_path(self.state,key),row)
        self.review(repair_sha=rawsha)
        return key

    def test_terminal_repair_can_be_archived_after_independent_review(self):
        self.terminal_repair()
        self.assertEqual(self.single()["status"],c.ARCHIVE)

    def test_terminal_repair_missing_exact_raw_is_active(self):
        self.terminal_repair()
        p=list(self.state.glob("raw-unreviewed-*.txt"))
        for item in p:
            if item.name!="raw-unreviewed-"+self.sha[:16]+".txt":
                item.unlink()
        self.assertEqual(self.single()["status"],c.ACTIVE)

    def test_fresh_separate_repair_conversation_never_bulk_archives(self):
        self.terminal_repair(fresh=True)
        self.assertIn("CROSS_CONVERSATION_REPAIR_LINK_ACTIVE",self.single()["holds"])

    def test_active_draft_or_generation_holds_no_archive_attempt(self):
        class Browser:
            def __init__(self,url):self.url=url;self.n=0
            def _url(self):return self.url
            def preflight_archive_exact_current_chat(self,url):
                raise protocol.AuthorHold("ACTIVE_GENERATION")
            def archive_exact_current_chat_once(self,url):
                self.n+=1;return True
        b=Browser(self.url)
        report=c.reconcile(state=self.state,browser=b,archive_allowed=True)
        self.assertEqual(report["archiveClicksAttempted"],0)
        self.assertEqual(b.n,0)
        self.assertEqual(report["archived"],0)

    def test_different_current_chat_never_archived_or_navigated(self):
        class Browser:
            def __init__(self):self.n=0
            def _url(self):return c.PROJECT_CHAT+"another-chat"
            def preflight_archive_exact_current_chat(self,url):self.n+=1
            def archive_exact_current_chat_once(self,url):self.n+=1
        b=Browser()
        r=c.reconcile(state=self.state,browser=b,archive_allowed=True)
        self.assertEqual(r["archiveClicksAttempted"],0)
        self.assertEqual(b.n,0)

    def test_safe_blank_project_draft_may_revisit_exact_reviewed_chat(self):
        class Browser:
            def __init__(self):
                self.url=c.PROJECT_CHAT.rsplit("/c/",1)[0]+"/project"
                self.n=0
                self.visited=[]
            def _url(self):return self.url
            def ensure_original_repair_conversation(self,target):
                self.visited.append(target)
                self.url=target
                return True
            def preflight_archive_exact_current_chat(self,target):
                assert self.url==target
            def archive_exact_current_chat_once(self,target):
                self.n+=1
                return True
        b=Browser()
        r=c.reconcile(state=self.state,browser=b,archive_allowed=True)
        self.assertEqual(r["archiveActionsVerified"],1)
        self.assertEqual(b.visited,[self.url])
        self.assertEqual(b.n,1)

    def test_unrelated_chat_never_revisited_for_cleanup(self):
        class Browser:
            def _url(self):
                return c.PROJECT_CHAT+"7b177c05-d6b0-83ec-9e9b-4b4d9d79e5d5"
            def ensure_original_repair_conversation(self,url):
                raise AssertionError("USER_CHAT_MUST_NOT_NAVIGATE")
            def preflight_archive_exact_current_chat(self,url):
                raise AssertionError("USER_CHAT_MUST_NOT_ARCHIVE")
            def archive_exact_current_chat_once(self,url):
                raise AssertionError("USER_CHAT_MUST_NOT_ARCHIVE")
        r=c.reconcile(state=self.state,browser=Browser(),archive_allowed=True)
        self.assertEqual(r["archiveClicksAttempted"],0)

    def test_archive_exactly_once_after_verified_preflight(self):
        class Browser:
            def __init__(self,url):self.url=url;self.n=0
            def _url(self):return self.url
            def preflight_archive_exact_current_chat(self,url):
                assert url==self.url
            def archive_exact_current_chat_once(self,url):
                self.n+=1;return True
        b=Browser(self.url)
        r=c.reconcile(state=self.state,browser=b,archive_allowed=True)
        self.assertEqual(r["archiveActionsVerified"],1)
        self.assertEqual(r["archived"],1)
        self.assertEqual(b.n,1)
        r=c.reconcile(state=self.state,browser=b,archive_allowed=True)
        self.assertEqual(r["archiveClicksAttempted"],0)
        self.assertEqual(b.n,1)

    def test_ambiguous_click_is_never_retried(self):
        class Browser:
            def __init__(self,url):self.url=url;self.n=0
            def _url(self):return self.url
            def preflight_archive_exact_current_chat(self,url):pass
            def archive_exact_current_chat_once(self,url):
                self.n+=1
                raise protocol.AuthorHold("AMBIGUOUS_CLICK")
        b=Browser(self.url)
        r=c.reconcile(state=self.state,browser=b,archive_allowed=True)
        self.assertEqual(r["archiveClicksAttempted"],1)
        self.assertEqual(r["archived"],0)
        self.assertIn("AMBIGUOUS_CLICK",r["archiveHold"])
        c.reconcile(state=self.state,browser=b,archive_allowed=True)
        self.assertEqual(b.n,1)

    def test_disabled_archive_never_clicks(self):
        class Browser:
            def _url(self):raise AssertionError("SHOULD_NOT_INSPECT_BROWSER")
        r=c.reconcile(state=self.state,browser=Browser(),archive_allowed=False)
        self.assertEqual(r["archiveClicksAttempted"],0)
        self.assertEqual(r["archiveEligible"],1)

    def test_explicit_delete_approval_and_90_days_only_reports_never_deletes(self):
        archive=self.state/("archive-once-"+sha256(self.url.encode()).hexdigest()+".json")
        old=(datetime.now(timezone.utc)-timedelta(days=91)).isoformat()
        protocol._atomic_json(archive,{
            "status":"BSA435_ARCHIVE_VERIFIED","conversationUrl":self.url,
            "verifiedAtUtc":old})
        x=self.single()
        self.assertEqual(x["status"],"ARCHIVED")
        protocol._atomic_json(self.state/("delete-approval-"+sha256(self.url.encode()).hexdigest()+".json"),{
            "conversationUrl":self.url,"explicitOwnerDeletionApproved":True,
            "approvalScope":"EXACT_ONE_ARCHIVED_CONVERSATION",
            "archiveReceiptSha256":sha256(archive.read_bytes()).hexdigest()})
        x=self.single()
        self.assertEqual(x["status"],c.DELETE)
        r=c.reconcile(state=self.state,archive_allowed=True)
        self.assertEqual(r["deleteEligible"],1)
        self.assertFalse(r["remoteDeletionPerformed"])

    def test_corrupt_archive_receipt_does_not_mean_deleted(self):
        archive=self.state/("archive-once-"+sha256(self.url.encode()).hexdigest()+".json")
        protocol._atomic_json(archive,{"status":"BSA435_ARCHIVE_INTENT_RECORDED",
                                       "conversationUrl":self.url})
        self.assertEqual(self.single()["status"],c.ARCHIVE)
        # Intent exists; cannot retry even if outcome was ambiguous.
        class Browser:
            def _url(self):return self.url
            def preflight_archive_exact_current_chat(self,u):pass
            def archive_exact_current_chat_once(self,u):raise AssertionError("REPLAY")
        b=Browser()
        b.url=self.url
        r=c.reconcile(state=self.state,browser=b,archive_allowed=True)
        self.assertEqual(r["archiveClicksAttempted"],0)

    def test_uncertain_attempt_without_url_not_targeted(self):
        self.receipt["conversationUrl"]=None
        self.persist_attempt()
        self.assertEqual(c.classify(self.state),[])

    def test_symlinked_review_receipt_does_not_archive(self):
        path=self.state/("independent-review-closed-"+self.job.identity+".json")
        path.unlink()
        try:
            path.symlink_to(self.state/"independent-evidence-proof1234567890.json")
        except OSError:
            self.skipTest("Windows requires symlink privilege")
        self.assertEqual(self.single()["status"],c.ACTIVE)


class OwnerScopedArchivePolicyTests(TestCase):
    def test_archive_opt_in_requires_owner_policy_and_delete_stays_off(self):
        with TemporaryDirectory() as d:
            root=Path(d)
            folder=root/"docs"
            folder.mkdir()
            self.assertFalse(c.owner_scope_allows_archive(root))
            required={
                "schemaVersion":1,
                "taskName":"BoslaBSA400-NoCodex-Dell115",
                "existingWindowsTaskOnly":True,
                "nonCodexChromeProposalWorkerAllowed":True,
                "automatedConversationArchiveAfterVerifiedEvidenceAllowed":True,
                "automatedConversationDeletionAuthorized":False,
                "paidModelApiCallsAllowed":False,
                "codexAllowed":False,
                "scientificHmacAdmissionAuthorized":False,
                "publicCoursePublicationAuthorized":False}
            target=folder/"bosla_bsa431_existing_task_authorization.json"
            protocol._atomic_json(target,required)
            self.assertTrue(c.owner_scope_allows_archive(root))
            required["automatedConversationDeletionAuthorized"]=True
            protocol._atomic_json(target,required)
            self.assertFalse(c.owner_scope_allows_archive(root))
            required["automatedConversationDeletionAuthorized"]=False
            required["automatedConversationArchiveAfterVerifiedEvidenceAllowed"]=False
            protocol._atomic_json(target,required)
            self.assertFalse(c.owner_scope_allows_archive(root))


class FullRawEvidenceTests(TestCase):
    def setUp(self):
        folder=TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.state=Path(folder.name)
        self.job=protocol.SourceBoundJob(
            task_id="1"*64,base_head="a"*40,source_sha="2"*64,
            candidate_sha="3"*64,signed_count=106,
            activity_id="act-mcq-07",kind="COMPLETE_SCIENTIFIC_MEANING",
            surface_path="accessibilityText",surface_sha="4"*64)
        self.reply="test complete original code text, not just extracted files"
        self.sha=sha256(self.reply.encode()).hexdigest()

    def test_valid_json_proposal_archives_original_exact_untrusted_bytes(self):
        protocol.record_send_intent(self.state,self.job,"source bound prompt")
        files=[{"path":"tests/test_bsa415_demo.py","content":"pass","sha256":"a"*64}]
        with patch.object(protocol,"parse_untrusted_proposal",
                          return_value=(files,self.sha)):
            result=protocol.record_reply(
                self.state,self.job,self.reply,self.state,
                c.PROJECT_CHAT+"6b177c05-d6b0-83ec-9e9b-4b4d9d79e5d5")
        self.assertEqual(result["status"],"PROPOSAL_QUARANTINED")
        path=self.state/("raw-unreviewed-"+self.sha[:16]+".txt")
        self.assertEqual(path.read_bytes(),self.reply.encode())

    def test_successful_repair_response_also_preserves_exact_raw(self):
        original={
            "status":"MODEL_REPLY_REJECTED","modelReplySha256":"b"*64,
            "conversationUrl":c.PROJECT_CHAT+"6b177c05-d6b0-83ec-9e9b-4b4d9d79e5d5"}
        key=format_repair.repair_id(self.job,"b"*64)
        format_repair.create_repair_intent(
            self.state,original=self.job,prior=original,
            prompt="source-bound repair prompt",key=key)
        with patch.object(format_repair,"extract_repaired_files",
                          return_value=([{"path":"tests/test_bsa415_demo.py",
                                          "content":"pass","sha256":"f"*64}],"c"*64)):
            result=format_repair.record_repair_reply(
                self.state,original=self.job,key=key,reply=self.reply,
                paths=("tests/test_bsa415_demo.py",),
                repo=self.state,live_url=original["conversationUrl"])
        self.assertEqual(result["status"],"REPAIR_CODE_QUARANTINED")
        self.assertEqual(
            (self.state/("raw-unreviewed-"+self.sha[:16]+".txt")).read_text(),
            self.reply)


class RealBrowserArchiveGuardTests(TestCase):
    def test_archive_preflight_fails_closed_if_menu_unverified(self):
        browser=ExistingChromeUIABrowser(hwnd=111,expected_pid=222)
        with patch.object(browser,"_items",return_value=[]):
            with self.assertRaisesRegex(protocol.AuthorHold,"MENU_UNVERIFIED"):
                browser._archive_menu_button_for_current_chat()

    def test_no_delete_action_exposed_by_adapter(self):
        browser=ExistingChromeUIABrowser(hwnd=111,expected_pid=222)
        self.assertFalse(hasattr(browser,"delete_chat"))
        self.assertTrue(hasattr(browser,"archive_exact_current_chat_once"))


if __name__=="__main__":
    import unittest
    unittest.main()
