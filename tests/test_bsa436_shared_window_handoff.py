"""BSA436: no-touch worker exit, opt-in one-shot contaminated-HWND recovery."""
from __future__ import annotations

from pathlib import Path
from datetime import timedelta
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
import json

from scripts import bosla_bsa436_shared_window_recovery as r
from scripts import bosla_bsa434_dedicated_chrome_window_recovery as old
from scripts import bosla_bsa431_existing_task_author_broker as broker
from scripts import bosla_bsa415_browser_noncodex_author as author
from tests.test_bsa415_noncodex_browser_author import job, FakeBrowser
from tests.test_bsa431_persistent_existing_task_author_broker import (
    ExistingSchedulerCreativeDispatchTests,
)


class Clock:
    def __init__(self):self.t=0
    def monotonic(self):return self.t
    def sleep(self,t):self.t+=t


class ExactSharedWindowRecoveryTests(TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.state=Path(tmp.name)
        self.pid=14076
        self.old=92539112
        self.session=1
        self.new=742118
        self.existing={self.old,131484}
        self.requests=[]
        self.validations=[]
        self.clock=Clock()
        old._write_browser_binding(
            self.state,self.pid,self.old,self.session)

    def inventory(self,pid):
        self.assertEqual(pid,self.pid)
        return set(self.existing)

    def verify(self,pid,hwnd):
        self.validations.append((pid,hwnd))
        if hwnd!=self.new:
            raise r.SharedWindowHold("NO_MATCHING_ONE_TAB")

    def launch(self,path,url):
        self.requests.append((path,url))
        self.existing.add(self.new)

    def restore(self,**changes):
        kwargs=dict(
            state=self.state, chrome_pid=self.pid,old_hwnd=self.old,
            session_id=self.session,owner_authorized=True,
            inventory=self.inventory,verify=self.verify,
            launch=self.launch,
            chrome_session=lambda *_:r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            prove_shared=lambda *_:True,zero_workers=lambda:True,
            monotonic=self.clock.monotonic,sleep=self.clock.sleep,timeout=3,
        )
        kwargs.update(changes)
        return r.restore_shared_dedicated_window(**kwargs)

    def test_scope_opt_in_required_before_any_browser_action(self):
        with self.assertRaisesRegex(r.SharedWindowHold,"SCOPE_NOT_APPROVED"):
            self.restore(owner_authorized=False)
        self.assertFalse(self.requests)
        self.assertEqual(broker._binding(self.state),
                         (self.pid,self.old,self.session))

    def test_unique_new_window_preserves_all_user_hwnds_and_rebinds(self):
        before=set(self.existing)
        self.assertEqual(self.restore(),(self.pid,self.new,self.session))
        self.assertTrue(before.issubset(self.existing))
        self.assertEqual(len(self.requests),1)
        self.assertEqual(self.requests[0][1],old.NEW_WINDOW_URL)
        self.assertEqual(self.validations,[(self.pid,self.new)]*2)
        self.assertEqual(broker._binding(self.state),
                         (self.pid,self.new,self.session))
        records=list(self.state.glob(r.INTENT_PREFIX+"*.json"))
        self.assertEqual(len(records),1)
        self.assertEqual(r._read_intent(records[0])["status"],
                         "BSA436_WINDOW_VERIFIED_AND_REBOUND")

    def test_unknown_chrome_request_never_relaunched(self):
        def ambiguous(path,url):
            self.requests.append((path,url))
        with self.assertRaisesRegex(r.SharedWindowHold,"PENDING_NO_RETRY"):
            self.restore(launch=ambiguous,timeout=2)
        with self.assertRaisesRegex(r.SharedWindowHold,"PENDING_NO_RETRY"):
            self.restore(launch=ambiguous,timeout=2)
        self.assertEqual(len(self.requests),1)
        self.existing.add(self.new)
        self.assertEqual(self.restore(launch=ambiguous),
                         (self.pid,self.new,self.session))
        self.assertEqual(len(self.requests),1)

    def test_worker_alive_fails_before_window_request(self):
        with self.assertRaisesRegex(r.SharedWindowHold,"WORKER_MUST_EXIT"):
            self.restore(zero_workers=lambda:False)
        self.assertFalse(self.requests)

    def test_original_one_tab_not_misclassified_as_shared(self):
        with self.assertRaisesRegex(r.SharedWindowHold,"MULTI_TAB_NOT_PROVED"):
            self.restore(prove_shared=lambda *_:False)
        self.assertFalse(self.requests)

    def test_original_hwnd_disappeared_uses_existing_bsa434_not_this_mode(self):
        self.existing.remove(self.old)
        with self.assertRaisesRegex(r.SharedWindowHold,"OLD_HWND_NOT_PRESENT"):
            self.restore()
        self.assertFalse(self.requests)

    def test_two_new_hwnds_never_auto_selected(self):
        def two(path,url):
            self.requests.append((path,url))
            self.existing.update({self.new,self.new+1})
        with self.assertRaisesRegex(r.SharedWindowHold,"MULTIPLE_NEW_WINDOWS"):
            self.restore(launch=two)
        self.assertEqual(broker._binding(self.state),
                         (self.pid,self.old,self.session))

    def test_wrong_account_or_foreign_draft_not_bound(self):
        def blocked(pid,hwnd):
            raise old.ChromeRecoveryHold("NOT_EMPTY_OR_AUTHENTICATED")
        with self.assertRaisesRegex(r.SharedWindowHold,"PENDING_NO_RETRY"):
            self.restore(verify=blocked,timeout=2)
        self.assertEqual(broker._binding(self.state),
                         (self.pid,self.old,self.session))

    def test_existing_user_window_disappearance_forbids_rebind(self):
        def disturbed(path,url):
            self.requests.append((path,url))
            self.existing.remove(131484)
            self.existing.add(self.new)
        with self.assertRaisesRegex(r.SharedWindowHold,"USER_WINDOW_DISAPPEARED"):
            self.restore(launch=disturbed)
        self.assertEqual(broker._binding(self.state),
                         (self.pid,self.old,self.session))

    def test_second_user_window_appears_during_candidate_verification(self):
        def concurrent(pid,hwnd):
            self.validations.append((pid,hwnd))
            self.existing.add(self.new+1)
        with self.assertRaisesRegex(
                r.SharedWindowHold,
                "WINDOW_INVENTORY_CHANGED_DURING_VALIDATION"):
            self.restore(verify=concurrent)
        self.assertEqual(len(self.requests),1)
        self.assertEqual(broker._binding(self.state),
                         (self.pid,self.old,self.session))

    def test_old_user_window_closes_during_candidate_verification(self):
        def concurrent(pid,hwnd):
            self.validations.append((pid,hwnd))
            self.existing.remove(131484)
        with self.assertRaisesRegex(
                r.SharedWindowHold,
                "WINDOW_INVENTORY_CHANGED_DURING_VALIDATION"):
            self.restore(verify=concurrent)
        self.assertEqual(broker._binding(self.state),
                         (self.pid,self.old,self.session))

    def test_new_window_becomes_foreign_on_final_auth_verification(self):
        calls=[0]
        def changed(pid,hwnd):
            calls[0]+=1
            if calls[0]==2:
                raise old.ChromeRecoveryHold("FOREIGN_CHAT_OR_DRAFT")
        with self.assertRaisesRegex(
                r.SharedWindowHold,"NEW_WINDOW_CHANGED_BEFORE_REBIND"):
            self.restore(verify=changed)
        self.assertEqual(calls[0],2)
        self.assertEqual(broker._binding(self.state),
                         (self.pid,self.old,self.session))

    def test_another_window_appears_after_initial_inventory_recheck(self):
        observed=[0]
        def inventory(pid):
            observed[0]+=1
            if observed[0]==4:
                self.existing.add(self.new+1)
            return set(self.existing)
        with self.assertRaisesRegex(
                r.SharedWindowHold,"WINDOW_INVENTORY_CHANGED_BEFORE_REBIND"):
            self.restore(inventory=inventory)
        self.assertEqual(broker._binding(self.state),
                         (self.pid,self.old,self.session))

    def test_corrupted_intent_is_terminal_no_send_or_relaunch(self):
        def uncertain(path,url):self.requests.append((path,url))
        with self.assertRaisesRegex(r.SharedWindowHold,"PENDING_NO_RETRY"):
            self.restore(launch=uncertain,timeout=1)
        p=next(self.state.glob(r.INTENT_PREFIX+"*.json"))
        obj=json.loads(p.read_text(encoding="utf8"))
        obj["chromePid"]=222
        p.write_text(json.dumps(obj),encoding="utf8")
        with self.assertRaisesRegex(r.SharedWindowHold,"INTENT_TAMPERED"):
            self.restore()
        self.assertEqual(len(self.requests),1)

    def test_previous_browser_binding_cannot_be_stolen(self):
        old._write_browser_binding(self.state,self.pid,self.new,self.session)
        with self.assertRaisesRegex(r.SharedWindowHold,"BOUND_BROWSER_IDENTITY_CHANGED"):
            self.restore()
        self.assertFalse(self.requests)

    def test_new_worker_race_before_rebind_quarantines(self):
        observations=[True,False]
        def workers():
            return observations.pop(0)
        with self.assertRaisesRegex(r.SharedWindowHold,"PRE_REBIND"):
            self.restore(zero_workers=workers)
        self.assertEqual(broker._binding(self.state),
                         (self.pid,self.old,self.session))


class WorkerSelfDisengageTests(TestCase):
    def test_terminal_shared_browser_holds_preserve_send_journals(self):
        with TemporaryDirectory() as folder:
            state=Path(folder)
            attempt=state/"attempt-immutable.json"
            attempt.write_text('{"status":"SEND_OUTCOME_UNCERTAIN"}',
                               encoding="utf8")
            j=job()
            outcome={"status":"BSA415_BROWSER_OR_SOURCE_WORKER_HELD",
                     "errorCode":r.SHARED_CODE,"taskId":j.task_id}
            res=author._disengage_unusable_shared_window(state,j,outcome)
            self.assertEqual(res["status"],
                             "BSA436_SOURCE_AUTHOR_DISENGAGED_SHARED_WINDOW")
            self.assertTrue(res["nativeWorkerExiting"])
            self.assertFalse(res["modelSendsReplayed"])
            self.assertTrue(res["existingImmutableSendJournalsPreserved"])
            self.assertEqual(attempt.read_text(),
                             '{"status":"SEND_OUTCOME_UNCERTAIN"}')
            self.assertEqual(json.loads((state/"last.json").read_text())["status"],
                             "BSA436_SOURCE_AUTHOR_DISENGAGED_SHARED_WINDOW")

    def test_shared_browser_exit_precedes_all_chat_lifecycle_work(self):
        # The first cycle used to call BSA435 archival housekeeping before
        # noticing a shared foreign two-tab Chrome window. Regression: the
        # worker may only release its local handles and checkpoint the hold.
        with TemporaryDirectory() as folder:
            root=Path(folder)
            state=root/"state"
            j=job()
            browser=FakeBrowser(ready=True)
            git={"localSha":j.base_head,"mainSha":j.base_head,"branch":""}
            reply={"status":"BSA415_BROWSER_OR_SOURCE_WORKER_HELD",
                   "errorCode":r.SHARED_CODE,"taskId":j.task_id}
            with patch.object(author.g,"bootstrap",return_value={
                    "status":"BSA396_PORTABLE_FIVE_GATE_BOOTSTRAP_VERIFIED",
                    "git":git}), \
                 patch.object(author,"_verified_source_task",
                              return_value=(j,{"en":"source-bound test"})), \
                 patch.object(author,"_cycle",return_value=reply), \
                 patch.object(author.lifecycle,"reconcile") as lifecycle:
                result=author.run(
                    root=root,private=root,source=root/"source.pdf",
                    candidate=root/"candidate.json",master=root/"master.md",
                    live_sha=j.source_sha,live_revision="synthetic",
                    state=state,browser=browser,send=True,loop=True,
                    monotonic=lambda:0,sleeper=lambda _secs:None)
            self.assertEqual(
                result["status"],"BSA436_SOURCE_AUTHOR_DISENGAGED_SHARED_WINDOW")
            self.assertEqual(browser.close_count,1)
            self.assertEqual(browser.send_count,0)
            lifecycle.assert_not_called()

    def test_transient_ui_readiness_does_not_retire_worker(self):
        with TemporaryDirectory() as folder:
            s=Path(folder)
            self.assertIsNone(author._disengage_unusable_shared_window(
                s,job(),{"status":"BSA415_PRE_SEND_UI_NOT_READY",
                         "errorCode":"BSA416_PROMPT_EDIT_VERIFICATION_FAILED"}))
            self.assertFalse((s/"last.json").exists())


class BrokerSharedChromeHandoffTests(ExistingSchedulerCreativeDispatchTests):
    def test_no_unreviewed_shared_window_owner_permission(self):
        self.conf["existingUserChromeSharedWindowRecoveryAllowed"]=False
        self.save_conf()
        calls=[]
        def blocked(*args):
            raise broker.protocol.AuthorHold(r.SHARED_CODE)
        out=broker.reconcile(
            root=self.root,state=self.state,lease=self.lease,
            controller=self.controller,now=self._now(),
            processes=[],session_check=blocked,start_worker=self.start,
            recover_shared_window=lambda **k:calls.append(k))
        self.assertEqual(out["status"],
                         "BSA431_EXISTING_TASK_AUTHOR_DISPATCH_HELD")
        self.assertIn("NOT_OWNER_APPROVED",out["errorCode"])
        self.assertFalse(calls)
        self.assertFalse(self.launched)

    def _now(self):
        from tests.test_bsa431_persistent_existing_task_author_broker import NOW
        return NOW

    def test_approved_shared_window_new_binding_before_worker(self):
        self.conf["existingUserChromeSharedWindowRecoveryAllowed"]=True
        self.save_conf()
        verified=[]
        recovered=[]
        def check(pid,hwnd,session):
            verified.append((pid,hwnd,session))
            if hwnd==30017974:
                raise broker.protocol.AuthorHold(r.SHARED_CODE)
        def remedy(**args):
            recovered.append(args)
            return 14076,742118,1
        out=broker.reconcile(
            root=self.root,state=self.state,lease=self.lease,
            controller=self.controller,now=self._now(),processes=[],
            session_check=check,start_worker=self.start,
            recover_shared_window=remedy)
        self.assertEqual(out["status"],"BSA431_AUTHOR_PROCESS_LAUNCHED")
        self.assertEqual(len(recovered),1)
        self.assertTrue(recovered[0]["owner_authorized"])
        self.assertEqual(verified,
                         [(14076,30017974,1),(14076,742118,1)])
        self.assertEqual(len(self.launched),1)

    def test_worker_appears_during_window_recovery_no_second_launch(self):
        self.conf["existingUserChromeSharedWindowRecoveryAllowed"]=True
        self.save_conf()
        seen=[]
        def check(pid,hwnd,session):
            if hwnd==30017974:
                raise broker.protocol.AuthorHold(r.SHARED_CODE)
        result=broker.reconcile(
            root=self.root,state=self.state,lease=self.lease,
            controller=self.controller,now=self._now(),processes=[],
            session_check=check,start_worker=self.start,
            recover_shared_window=lambda **args:(14076,742118,1),
            post_recovery_processes=lambda:[self.process(18656)])
        self.assertEqual(result["status"],
                         "BSA431_EXISTING_TASK_AUTHOR_DISPATCH_HELD")
        self.assertIn("CREATIVE_AUTHOR_APPEARED",result["errorCode"])
        self.assertFalse(self.launched)

    def test_owner_revokes_shared_recovery_during_window_creation(self):
        self.conf["existingUserChromeSharedWindowRecoveryAllowed"]=True
        self.save_conf()
        def check(pid,hwnd,session):
            if hwnd==30017974:
                raise broker.protocol.AuthorHold(r.SHARED_CODE)
        def revoke(**kwargs):
            self.conf["existingUserChromeSharedWindowRecoveryAllowed"]=False
            self.save_conf()
            return (14076,742118,1)
        result=broker.reconcile(
            root=self.root,state=self.state,lease=self.lease,
            controller=self.controller,now=self._now(),processes=[],
            session_check=check,start_worker=self.start,
            recover_shared_window=revoke)
        self.assertEqual(result["status"],
                         "BSA431_EXISTING_TASK_AUTHOR_DISPATCH_HELD")
        self.assertIn("OWNER_SHARED_WINDOW_SCOPE_REVOKED",result["errorCode"])
        self.assertFalse(self.launched)

    def test_original_source_changes_during_window_recovery(self):
        self.conf["existingUserChromeSharedWindowRecoveryAllowed"]=True
        self.save_conf()
        def check(pid,hwnd,session):
            if hwnd==30017974:
                raise broker.protocol.AuthorHold(r.SHARED_CODE)
        with patch.object(broker.previous,"_hash_file",side_effect=[
                broker.previous.SOURCE_SHA,broker.previous.CANDIDATE_SHA,
                "f"*64,broker.previous.CANDIDATE_SHA]):
            result=broker.reconcile(
                root=self.root,state=self.state,lease=self.lease,
                controller=self.controller,now=self._now(),processes=[],
                session_check=check,start_worker=self.start,
                recover_shared_window=lambda **kwargs:(14076,742118,1))
        self.assertEqual(result["status"],
                         "BSA431_EXISTING_TASK_AUTHOR_DISPATCH_HELD")
        self.assertIn("ORIGINAL_SOURCE_OR_CANDIDATE_MISMATCH",
                      result["errorCode"])
        self.assertFalse(self.launched)

    def test_fresh_drive_lease_expires_during_window_recovery(self):
        self.conf["existingUserChromeSharedWindowRecoveryAllowed"]=True
        self.save_conf()
        def check(pid,hwnd,session):
            if hwnd==30017974:
                raise broker.protocol.AuthorHold(r.SHARED_CODE)
        def expire(**kwargs):
            self.fresh["validUntilUtc"]=(
                self._now()-timedelta(seconds=1)).isoformat()
            return (14076,742118,1)
        result=broker.reconcile(
            root=self.root,state=self.state,lease=self.lease,
            controller=self.controller,now=self._now(),processes=[],
            session_check=check,start_worker=self.start,
            recover_shared_window=expire)
        self.assertEqual(result["status"],
                         "BSA431_EXISTING_TASK_AUTHOR_DISPATCH_HELD")
        self.assertIn("EXPIRED_CREATIVE_AUTHOR_DRIVE_LEASE",
                      result["errorCode"])
        self.assertFalse(self.launched)

    def test_drive_revision_changed_while_recovery_ongoing(self):
        self.conf["existingUserChromeSharedWindowRecoveryAllowed"]=True
        self.save_conf()
        def check(pid,hwnd,session):
            if hwnd==30017974:
                raise broker.protocol.AuthorHold(r.SHARED_CODE)
        def swap_revision(**kwargs):
            # Same dict simulates a mutable credential receipt. Immutable
            # snapshot must detect even aliasing, no model launch.
            self.fresh["masterRevision"]="2026-12-08T00:00:00Z"
            return (14076,742118,1)
        result=broker.reconcile(
            root=self.root,state=self.state,lease=self.lease,
            controller=self.controller,now=self._now(),processes=[],
            session_check=check,start_worker=self.start,
            recover_shared_window=swap_revision)
        self.assertEqual(result["status"],
                         "BSA431_EXISTING_TASK_AUTHOR_DISPATCH_HELD")
        self.assertIn("DRIVE_SOURCE_CHANGED_DURING_RECOVERY",
                      result["errorCode"])
        self.assertFalse(self.launched)

    def test_no_second_author_when_old_worker_is_running(self):
        self.conf["existingUserChromeSharedWindowRecoveryAllowed"]=True
        self.save_conf()
        calls=[]
        def blocked(*args):
            raise broker.protocol.AuthorHold(r.SHARED_CODE)
        out=self.dispatch(processes=[self.process(18656)],
                          session_check=blocked,
                          recover_shared_window=lambda **k:calls.append(k))
        self.assertEqual(out["status"],
                         "BSA431_EXISTING_AUTHOR_BROWSER_UNSAFE")
        self.assertFalse(calls)
        self.assertFalse(self.launched)
