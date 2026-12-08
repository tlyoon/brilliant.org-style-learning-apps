"""BSA434 fault injection: never take a user's shared Chrome window.

No real Chrome/AI/network/Task Scheduler calls. The recovery is a narrowly
authorized new one-tab window in the existing signed-in Chrome PID/session,
with a write-ahead once-only creation request.
"""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch
import json

from scripts import bosla_bsa434_dedicated_chrome_window_recovery as recovery
from scripts import bosla_bsa431_existing_task_author_broker as broker
from tests.test_bsa431_persistent_existing_task_author_broker import (
    ExistingSchedulerCreativeDispatchTests,
)


class Clock:
    def __init__(self):
        self.now=0
    def monotonic(self):
        return float(self.now)
    def sleep(self,secs):
        self.now+=secs


class OneTabRecoveryTests(TestCase):
    def setUp(self):
        self.t=TemporaryDirectory()
        self.addCleanup(self.t.cleanup)
        self.state=Path(self.t.name)
        self.clock=Clock()
        self.pid=14076
        self.old=30017974
        self.session=1
        # This is the user's SHARED window. Never inspect its tabs, navigate
        # its URL, close it, or rewrite its draft.
        self.existing={131484}
        self.launches=[]
        self.validations=[]
        self.chrome_binary=r"C:\Program Files\Google\Chrome\Application\chrome.exe"

    def inventory(self,pid):
        self.assertEqual(pid,self.pid)
        return set(self.existing)

    def launch(self,path,url):
        self.launches.append((path,url))
        self.existing.add(742118)

    def verify(self,pid,hwnd):
        self.validations.append((pid,hwnd))
        if hwnd != 742118 or pid != self.pid:
            raise recovery.ChromeRecoveryHold("WRONG_OR_SHARED_CHROME_WINDOW")

    def recover(self,**changes):
        options={
            "state":self.state,"chrome_pid":self.pid,"old_hwnd":self.old,
            "session_id":self.session,
            "inventory":self.inventory,
            "verify":self.verify,
            "launch":self.launch,
            "chrome_session":lambda *_:self.chrome_binary,
            "monotonic":self.clock.monotonic,
            "sleep":self.clock.sleep,"timeout":5,
        }
        options.update(changes)
        return recovery.restore_missing_dedicated_window(**options)

    def test_one_new_window_only_exact_project_and_atomic_binding(self):
        ret=self.recover()
        self.assertEqual(ret,(14076,742118,1))
        self.assertEqual(self.launches,[(self.chrome_binary,recovery.NEW_WINDOW_URL)])
        self.assertEqual(self.validations,[(14076,742118)])
        self.assertIn(131484,self.existing)
        binding=broker._binding(self.state)
        self.assertEqual(binding,ret)
        record=broker._read(self.state/(
            recovery.INTENT_PREFIX+str(self.old)+".json"))
        self.assertEqual(record["status"],"BSA434_WINDOW_VERIFIED_AND_REBOUND")
        self.assertEqual(record["newHwnd"],742118)
        self.assertEqual(record["newProfiles"],0)
        self.assertEqual(record["modelSends"],0)
        self.assertEqual(record["newAcademicAdmissions"],0)

    def test_already_recovered_is_idempotent_and_does_not_launch_again(self):
        self.assertEqual(self.recover(),(14076,742118,1))
        self.assertEqual(self.recover(),(14076,742118,1))
        self.assertEqual(len(self.launches),1)

    def test_ambiguous_request_never_replays_chrome_launch(self):
        def uncertain(_,_url):
            self.launches.append("native request possibly succeeded")
        with self.assertRaisesRegex(recovery.ChromeRecoveryHold,"PENDING_NO_RETRY"):
            self.recover(launch=uncertain,timeout=2)
        with self.assertRaisesRegex(recovery.ChromeRecoveryHold,"PENDING_NO_RETRY"):
            self.recover(launch=uncertain,timeout=2)
        self.assertEqual(len(self.launches),1)
        self.existing.add(742118)
        self.assertEqual(self.recover(launch=uncertain),(14076,742118,1))
        self.assertEqual(len(self.launches),1)

    def test_multiple_new_windows_are_ambiguous_and_never_bind(self):
        def two_windows(path,url):
            self.existing.update({742118,742119})
        with self.assertRaisesRegex(recovery.ChromeRecoveryHold,
                                    "MULTIPLE_NEW_WINDOWS"):
            self.recover(launch=two_windows)
        self.assertFalse((self.state/recovery.BINDING_NAME).exists())

    def test_original_window_still_present_cannot_create_new_one(self):
        self.existing.add(self.old)
        with self.assertRaisesRegex(recovery.ChromeRecoveryHold,
                                    "ORIGINAL_HWND_STILL_PRESENT"):
            self.recover()
        self.assertFalse(self.launches)

    def test_wrong_user_or_unverified_window_never_bind(self):
        def refuse(pid,hwnd):
            raise recovery.ChromeRecoveryHold("AUTHENTICATED_ONE_TAB_REQUIRED")
        with self.assertRaisesRegex(recovery.ChromeRecoveryHold,"PENDING_NO_RETRY"):
            self.recover(verify=refuse,timeout=2)
        self.assertFalse((self.state/recovery.BINDING_NAME).exists())
        self.assertEqual(len(self.launches),1)

    def test_tampered_journal_rejects_replay_or_rebind(self):
        self.recover()
        path=self.state/(recovery.INTENT_PREFIX+str(self.old)+".json")
        record=broker._read(path)
        record["chromePid"]=4444
        path.write_text(json.dumps(record),encoding="utf8")
        with self.assertRaisesRegex(recovery.ChromeRecoveryHold,
                                    "WINDOW_INTENT_IDENTITY_CHANGED"):
            self.recover()
        self.assertEqual(len(self.launches),1)

    def test_future_recovery_after_new_window_disappears_has_new_intent(self):
        self.recover()
        self.existing.remove(742118)
        self.old=742118
        self.launches.clear()
        def later(path,url):
            self.launches.append((path,url))
            self.existing.add(811219)
        self.verify=lambda p,h: self.validations.append((p,h))
        result=self.recover(launch=later)
        self.assertEqual(result,(14076,811219,1))
        self.assertEqual(len(self.launches),1)
        self.assertEqual(len(list(self.state.glob(
            recovery.INTENT_PREFIX+"*.json"))),2)

    def test_bad_session_fails_before_native_launch(self):
        with self.assertRaisesRegex(recovery.ChromeRecoveryHold,
                                    "BAD_ORIGINAL_BROWSER_IDENTITY"):
            self.recover(session_id=0)
        self.assertFalse(self.launches)

    def test_no_authorized_chrome_path_fails_before_native_launch(self):
        def refuse(pid,session):
            raise recovery.ChromeRecoveryHold("NO_ORIGINAL_CHROME")
        with self.assertRaisesRegex(recovery.ChromeRecoveryHold,
                                    "NO_ORIGINAL_CHROME"):
            self.recover(chrome_session=refuse)
        self.assertFalse(self.launches)


class BrokerRecoverMissingWindow(ExistingSchedulerCreativeDispatchTests):
    def test_window_recovery_permission_is_explicit_and_revocable(self):
        self.conf["existingUserChromeNewWindowRecoveryAllowed"]=False
        self.save_conf()
        r=self.dispatch()
        self.assertEqual(r["status"],"BSA431_EXISTING_TASK_AUTHOR_DISPATCH_HELD")
        self.assertIn("OWNER_SCOPE_NOT_AUTHORIZED",r["errorCode"])
        self.assertFalse(self.launched)

    def test_broker_recovers_only_real_missing_hwnd_then_launches_worker(self):
        calls=[]
        def validator(pid,hwnd,session):
            calls.append((pid,hwnd,session))
            if hwnd==30017974:
                raise broker.DispatchHold("BSA431_BOUND_CHROME_WINDOW_GONE")
        recovered=[]
        def replacement(**args):
            recovered.append(args)
            return (14076,742118,1)
        r=broker.reconcile(
            root=self.root,state=self.state,lease=self.lease,
            controller=self.controller,now=self.fresh_now(),
            processes=[],session_check=validator,
            recover_window=replacement,start_worker=self.start)
        self.assertEqual(r["status"],"BSA431_AUTHOR_PROCESS_LAUNCHED")
        self.assertEqual(calls,[(14076,30017974,1),(14076,742118,1)])
        self.assertEqual(len(recovered),1)
        self.assertEqual(self.launched[0][0][
            self.launched[0][0].index("--existing-chrome-hwnd")+1],"742118")
        self.assertEqual(r["newScheduledTasks"],0)

    def fresh_now(self):
        from tests.test_bsa431_persistent_existing_task_author_broker import NOW
        return NOW

    def test_unchanged_shared_tab_guard_does_not_trigger_new_window(self):
        attempts=[]
        def shared(*args):
            raise broker.DispatchHold("BSA416_REFUSE_SHARED_MULTI_TAB_BROWSER_WINDOW")
        r=broker.reconcile(
            root=self.root,state=self.state,lease=self.lease,
            controller=self.controller,now=self.fresh_now(),
            processes=[],session_check=shared,start_worker=self.start,
            recover_window=lambda **_:attempts.append(True))
        self.assertEqual(r["status"],"BSA431_EXISTING_TASK_AUTHOR_DISPATCH_HELD")
        self.assertFalse(attempts)
        self.assertFalse(self.launched)

    def test_browser_recovery_error_still_fails_closed(self):
        def gone(*args):
            raise broker.DispatchHold("BSA431_BOUND_CHROME_WINDOW_GONE")
        def blocked(**args):
            raise recovery.ChromeRecoveryHold("BSA434_USER_PROFILE_NOT_VERIFIED")
        r=broker.reconcile(
            root=self.root,state=self.state,lease=self.lease,
            controller=self.controller,now=self.fresh_now(),
            processes=[],session_check=gone,start_worker=self.start,
            recover_window=blocked)
        self.assertEqual(r["status"],"BSA431_EXISTING_TASK_AUTHOR_DISPATCH_HELD")
        self.assertIn("USER_PROFILE_NOT_VERIFIED",r["errorCode"])
        self.assertFalse(self.launched)


class ExactWindowValidationTests(TestCase):
    def test_different_url_denied(self):
        class Browser:
            def __init__(self,**kwargs): pass
            def attach(self): pass
            def _url(self): return "https://chatgpt.com/c/private-chat"
        with patch.object(recovery,"ExistingChromeUIABrowser",Browser):
            with self.assertRaisesRegex(recovery.ChromeRecoveryHold,
                                        "NOT_BOSLA_PROJECT"):
                recovery._verify_new_dedicated_window(14076,742118)

    def test_authentication_absent_denied(self):
        class Browser:
            def __init__(self,**kwargs): pass
            def attach(self): pass
            def _url(self): return recovery.NEW_WINDOW_URL
            def _auth(self): return SimpleNamespace(authenticated=False)
        with patch.object(recovery,"ExistingChromeUIABrowser",Browser):
            with self.assertRaisesRegex(recovery.ChromeRecoveryHold,
                                        "NOT_SIGNED_IN"):
                recovery._verify_new_dedicated_window(14076,742118)

    def test_active_generation_denied(self):
        class Item:
            def window_text(self):return "Stop generating"
        class Editor:
            def window_text(self):return ""
        class Browser:
            def __init__(self,**kwargs): pass
            def attach(self): pass
            def _url(self): return recovery.NEW_WINDOW_URL
            def _auth(self): return SimpleNamespace(authenticated=True)
            def _composer(self): return Editor()
            def _items(self,x): return [Item()]
        with patch.object(recovery,"ExistingChromeUIABrowser",Browser):
            with self.assertRaisesRegex(recovery.ChromeRecoveryHold,
                                        "ACTIVE_RESPONSE_NOT_SAFE"):
                recovery._verify_new_dedicated_window(14076,742118)


if __name__=="__main__":
    import unittest
    unittest.main()
