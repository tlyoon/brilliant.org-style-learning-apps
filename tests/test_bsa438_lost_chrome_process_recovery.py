"""BSA438: adversarial dead-Chrome-PID recovery and broker integration.

No Chrome, scheduler, model Send, credentials or scientific admission occurs:
all recovery launch/inventory/UIA paths are injected non-network fakes.
"""
from __future__ import annotations

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
import json
import os

from scripts import bosla_bsa438_lost_chrome_process_recovery as lost
from scripts import bosla_bsa434_dedicated_chrome_window_recovery as old
from scripts import bosla_bsa431_existing_task_author_broker as broker
from tests.test_bsa431_persistent_existing_task_author_broker import (
    ExistingSchedulerCreativeDispatchTests,
)


class FakeClock:
    def __init__(self):
        self.t = 0

    def monotonic(self):
        return self.t

    def sleep(self, duration):
        self.t += duration


class LostChromePidRecoveryTests(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.state = Path(tmp.name)
        self.old_pid = 14076
        self.old_hwnd = 92539112
        self.session = 1
        self.new_pid = 13688
        self.new_hwnd = 742118
        self.root = {"pid": self.new_pid,
                     "exe": r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                     "birth": 12345.25}
        self.windows = {(13688, 263814), (13688, 328458), (16156, 853692)}
        self.original_windows = set(self.windows)
        self.launches = []
        self.verifications = []
        self.clock = FakeClock()
        self.original_missing = True
        self.workers_absent = True
        self.root_current = dict(self.root)
        old._write_browser_binding(
            self.state, self.old_pid, self.old_hwnd, self.session)

    def inventory(self, session):
        self.assertEqual(session, self.session)
        return set(self.windows)

    def roots(self, session):
        self.assertEqual(session, self.session)
        return dict(self.root_current)

    def verify(self, pid, hwnd):
        self.verifications.append((pid, hwnd))
        if (pid, hwnd) != (self.new_pid, self.new_hwnd):
            raise lost.LostProcessHold("TEST_WRONG_WINDOW")

    def launch(self, exe, url):
        self.launches.append((exe, url))
        self.windows.add((self.new_pid, self.new_hwnd))

    def recover(self, **changes):
        options = {
            "state": self.state, "chrome_pid": self.old_pid,
            "old_hwnd": self.old_hwnd, "session_id": self.session,
            "owner_authorized": True, "inventory": self.inventory,
            "verify": self.verify, "launch": self.launch,
            "roots": self.roots,
            "old_absent": lambda pid: self.original_missing,
            "zero_workers": lambda: self.workers_absent,
            "monotonic": self.clock.monotonic,
            "sleep": self.clock.sleep, "timeout": 3,
        }
        options.update(changes)
        return lost.restore_lost_process_window(**options)

    def original_binding(self):
        return broker._binding(self.state) == (
            self.old_pid, self.old_hwnd, self.session)

    def test_exact_unique_authenticated_window_rebinds_only_new_window(self):
        result = self.recover()
        self.assertEqual(result, (self.new_pid, self.new_hwnd, self.session))
        self.assertEqual(self.launches, [(self.root["exe"], old.NEW_WINDOW_URL)])
        self.assertEqual(self.verifications,
                         [(self.new_pid, self.new_hwnd)] * 2)
        self.assertTrue(self.original_windows.issubset(self.windows))
        self.assertEqual(broker._binding(self.state), result)
        path = next(self.state.glob(lost.INTENT_PREFIX + "*.json"))
        self.assertEqual(lost._read(path)["status"], lost.VERIFIED)
        self.assertEqual(lost._read(path)["requestCount"], 1)

    def test_owner_permission_required_before_any_inventory_or_launch(self):
        with self.assertRaisesRegex(lost.LostProcessHold, "SCOPE_NOT_APPROVED"):
            self.recover(owner_authorized=False)
        self.assertFalse(self.launches)
        self.assertTrue(self.original_binding())

    def test_original_pid_still_alive_denies_recovery(self):
        self.original_missing = False
        with self.assertRaisesRegex(lost.LostProcessHold, "NOT_PROVEN_GONE"):
            self.recover()
        self.assertFalse(self.launches)
        self.assertTrue(self.original_binding())

    def test_alive_worker_fails_before_any_launch(self):
        self.workers_absent = False
        with self.assertRaisesRegex(lost.LostProcessHold, "WORKER_ALREADY_PRESENT"):
            self.recover()
        self.assertFalse(self.launches)

    def test_corrupt_old_binding_cannot_rebind(self):
        self.state.joinpath(broker.BINDING).write_text(
            '{"tampered":true}', encoding="utf8")
        with self.assertRaises(broker.DispatchHold):
            self.recover()
        self.assertFalse(self.launches)

    def test_one_shot_unknown_outcome_never_relaunches(self):
        def uncertain(exe, url):
            self.launches.append((exe, url))
        with self.assertRaisesRegex(lost.LostProcessHold, "PENDING_NO_RETRY"):
            self.recover(launch=uncertain, timeout=2)
        with self.assertRaisesRegex(lost.LostProcessHold, "PENDING_NO_RETRY"):
            self.recover(launch=uncertain, timeout=2)
        self.assertEqual(len(self.launches), 1)
        self.assertTrue(self.original_binding())
        self.windows.add((self.new_pid, self.new_hwnd))
        self.assertEqual(self.recover(launch=uncertain),
                         (self.new_pid, self.new_hwnd, self.session))
        self.assertEqual(len(self.launches), 1)

    def test_corrupted_one_shot_journal_is_not_reset(self):
        def uncertain(exe, url):
            self.launches.append((exe, url))
        with self.assertRaisesRegex(lost.LostProcessHold, "PENDING_NO_RETRY"):
            self.recover(launch=uncertain, timeout=1)
        path = next(self.state.glob(lost.INTENT_PREFIX + "*.json"))
        row = json.loads(path.read_text())
        row["sourceRoot"]["pid"] = 123
        path.write_text(json.dumps(row), encoding="utf8")
        with self.assertRaisesRegex(lost.LostProcessHold, "INTENT_TAMPERED"):
            self.recover()
        self.assertEqual(len(self.launches), 1)

    def test_unrelated_moodle_selenium_profile_never_selected(self):
        def other(exe, url):
            self.launches.append((exe, url))
            self.windows.add((16156, self.new_hwnd))
        with self.assertRaisesRegex(lost.LostProcessHold, "UNEXPECTED_BROWSER_PROFILE"):
            self.recover(launch=other)
        self.assertTrue(self.original_binding())

    def test_two_new_windows_never_autoselected(self):
        def two(exe, url):
            self.launches.append((exe, url))
            self.windows.update({(self.new_pid, self.new_hwnd),
                                 (self.new_pid, self.new_hwnd + 5)})
        with self.assertRaisesRegex(lost.LostProcessHold, "MULTIPLE_NEW_WINDOWS"):
            self.recover(launch=two)
        self.assertTrue(self.original_binding())

    def test_preexisting_user_window_disappears_no_rebind(self):
        def changed(exe, url):
            self.launches.append((exe, url))
            self.windows.remove((16156, 853692))
            self.windows.add((self.new_pid, self.new_hwnd))
        with self.assertRaisesRegex(lost.LostProcessHold, "USER_WINDOW_DISAPPEARED"):
            self.recover(launch=changed)
        self.assertTrue(self.original_binding())

    def test_racing_user_window_after_first_ui_verification(self):
        def racing(pid, hwnd):
            self.verifications.append((pid, hwnd))
            self.windows.add((13688, self.new_hwnd + 2))
        with self.assertRaisesRegex(lost.LostProcessHold, "WINDOW_INVENTORY_RACED"):
            self.recover(verify=racing)
        self.assertTrue(self.original_binding())

    def test_racing_user_window_after_second_ui_verification(self):
        def racing(pid, hwnd):
            self.verifications.append((pid, hwnd))
            if len(self.verifications) == 2:
                self.windows.add((13688, self.new_hwnd + 2))
        with self.assertRaisesRegex(lost.LostProcessHold, "FINAL_BROWSER_INVENTORY_RACED"):
            self.recover(verify=racing)
        self.assertTrue(self.original_binding())

    def test_new_window_not_signed_in_or_has_draft_never_rebinds(self):
        def blocked(pid, hwnd):
            raise old.ChromeRecoveryHold("NOT_SIGNED_IN_OR_FOREIGN_DRAFT")
        with self.assertRaisesRegex(lost.LostProcessHold, "PENDING_NO_RETRY"):
            self.recover(verify=blocked, timeout=2)
        self.assertTrue(self.original_binding())

    def test_chrome_root_changed_or_pid_reused_before_rebind(self):
        def root_changed(pid, hwnd):
            self.root_current["birth"] = 999.0
        with self.assertRaisesRegex(lost.LostProcessHold, "IDENTITY_OR_WORKER_CHANGED"):
            self.recover(verify=root_changed)
        self.assertTrue(self.original_binding())

    def test_old_chrome_pid_reappears_during_validation(self):
        def pid_reused(pid, hwnd):
            self.original_missing = False
        with self.assertRaisesRegex(lost.LostProcessHold, "IDENTITY_OR_WORKER_CHANGED"):
            self.recover(verify=pid_reused)
        self.assertTrue(self.original_binding())

    def test_old_worker_started_during_ui_verification(self):
        def new_worker(pid, hwnd):
            self.workers_absent = False
        with self.assertRaisesRegex(lost.LostProcessHold, "IDENTITY_OR_WORKER_CHANGED"):
            self.recover(verify=new_worker)
        self.assertTrue(self.original_binding())

    def test_wrong_url_is_not_forged_into_bosla_window(self):
        with self.assertRaisesRegex(lost.LostProcessHold, "PENDING_NO_RETRY"):
            self.recover(verify=lambda *_: (_ for _ in ()).throw(
                old.ChromeRecoveryHold("BSA434_NEW_WINDOW_NOT_BOSLA_PROJECT_DRAFT")),
                timeout=2)
        self.assertTrue(self.original_binding())

    def test_pending_journal_different_root_identity_stops(self):
        def uncertain(*_):
            pass
        with self.assertRaisesRegex(lost.LostProcessHold, "PENDING_NO_RETRY"):
            self.recover(launch=uncertain, timeout=1)
        self.root_current["birth"] = 888.0
        with self.assertRaisesRegex(lost.LostProcessHold, "INTENT_IDENTITY_CHANGED"):
            self.recover(launch=uncertain)
        self.assertTrue(self.original_binding())

    def test_not_standard_unique_root_never_launches(self):
        self.root_current["pid"] = self.old_pid
        with self.assertRaisesRegex(lost.LostProcessHold, "UNTRUSTED_DEFAULT_PROFILE_ROOT"):
            self.recover()
        self.assertFalse(self.launches)

    def test_chrome_provenance_not_auto_claimed_by_adapter(self):
        source = Path(lost.__file__).read_text(encoding="utf8")
        self.assertNotIn("--user-data-dir", source.split("subprocess.Popen(", 1)[1])
        self.assertNotIn("--remote-debugging-port", source.split("subprocess.Popen(", 1)[1])
        self.assertNotIn("os.system(", source)
        self.assertNotIn("shell=True", source)


class BrokerLostPidDispatchTests(TestCase):
    def setUp(self):
        self.fixture = ExistingSchedulerCreativeDispatchTests(
            methodName="test_actual_author_process_started_not_just_next_action_identified")
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.fixture.conf["existingUserChromeLostProcessRecoveryAllowed"] = True
        self.fixture.conf["ownerLostProcessRecoveryDirectiveDate"] = "2026-12-10"
        self.fixture.save_conf()
        # Repeated post-browser-swap rechecks need original source and
        # frozen-candidate hashes independently read twice, not a two-value
        # one-shot fake from the BSA431 base test.
        self.hash_patch = patch.object(
            broker.previous, "_hash_file",
            side_effect=lambda p: (broker.previous.SOURCE_SHA
                                   if p == broker.previous.SOURCE
                                   else broker.previous.CANDIDATE_SHA))
        self.hash_patch.start()
        self.addCleanup(self.hash_patch.stop)
        self.newpid = 13688
        self.newhwnd = 742118
        self.restores = []

    def session(self, pid, hwnd, sid):
        if pid == 14076:
            raise broker.DispatchHold(
                "BSA431_CHROME_PROCESS_NO_LONGER_AVAILABLE")
        if (pid, hwnd, sid) != (self.newpid, self.newhwnd, 1):
            raise AssertionError("wrong browser handed to creative worker")

    def restore(self, **kwargs):
        self.restores.append(kwargs)
        old._write_browser_binding(
            self.fixture.state, self.newpid, self.newhwnd, 1)
        return self.newpid, self.newhwnd, 1

    def test_real_broker_routes_only_dead_pid_and_revalidates_before_launch(self):
        result = self.fixture.dispatch(
            session_check=self.session,
            recover_lost_process=self.restore,
            post_recovery_processes=lambda: [])
        self.assertTrue(result["workerStarted"])
        self.assertEqual(result["status"], "BSA431_AUTHOR_PROCESS_LAUNCHED")
        self.assertEqual(len(self.restores), 1)
        self.assertTrue(self.restores[0]["owner_authorized"])
        self.assertEqual(self.restores[0]["chrome_pid"], 14076)
        argv, _ = self.fixture.launched[0]
        self.assertEqual(argv[argv.index("--existing-chrome-pid") + 1],
                         str(self.newpid))
        self.assertEqual(argv[argv.index("--existing-chrome-hwnd") + 1],
                         str(self.newhwnd))

    def test_no_owner_scope_refuses_without_recovery_or_launch(self):
        self.fixture.conf["existingUserChromeLostProcessRecoveryAllowed"] = False
        self.fixture.save_conf()
        result = self.fixture.dispatch(
            session_check=self.session,
            recover_lost_process=self.restore)
        self.assertIn("NOT_OWNER_APPROVED", result["errorCode"])
        self.assertFalse(self.restores)
        self.assertFalse(self.fixture.launched)

    def test_revoked_scope_after_browser_creation_blocks_writer(self):
        def revoked(**args):
            r = self.restore(**args)
            self.fixture.conf["existingUserChromeLostProcessRecoveryAllowed"] = False
            self.fixture.save_conf()
            return r
        result = self.fixture.dispatch(
            session_check=self.session, recover_lost_process=revoked,
            post_recovery_processes=lambda: [])
        self.assertIn("OWNER_LOST_PROCESS_SCOPE_REVOKED", result["errorCode"])
        self.assertFalse(result["workerStarted"])
        self.assertFalse(self.fixture.launched)

    def test_author_appeared_while_recovering_no_duplicate_dispatch(self):
        result = self.fixture.dispatch(
            session_check=self.session, recover_lost_process=self.restore,
            post_recovery_processes=lambda: [object()])
        self.assertIn("CREATIVE_AUTHOR_APPEARED", result["errorCode"])
        self.assertFalse(self.fixture.launched)

    def test_other_non_lost_pid_error_cannot_trigger_recovery(self):
        def unsafe(*_):
            raise broker.DispatchHold("BSA431_BOUND_CHROME_WINDOW_PID_CHANGED")
        result = self.fixture.dispatch(
            session_check=unsafe, recover_lost_process=self.restore)
        self.assertIn("PID_CHANGED", result["errorCode"])
        self.assertFalse(self.restores)
        self.assertFalse(self.fixture.launched)

    def test_expired_lease_blocks_before_any_new_chrome_action(self):
        self.fixture.fresh["validUntilUtc"] = "2026-12-07T00:00:00+00:00"
        result = self.fixture.dispatch(
            session_check=self.session, recover_lost_process=self.restore)
        self.assertIn("EXPIRED_CREATIVE_AUTHOR_DRIVE_LEASE", result["errorCode"])
        self.assertFalse(self.restores)
        self.assertFalse(self.fixture.launched)
