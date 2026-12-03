"""BSA389 Dell source-free V36 owner permission isolation.

The normal native Gemini workstations and all paid execution gates remain
unchanged. No provider SDK call occurs in these tests.
"""
from __future__ import annotations

from types import SimpleNamespace
import unittest
from unittest.mock import patch

from scripts import run_v3_yoga6_recovery_worker as worker


class DellSourceFreeOwnerGuardTests(unittest.TestCase):
    def test_dell_source_free_uses_original_no_codex_controller_guard(self):
        mock_os=SimpleNamespace(name="nt",environ={"COMPUTERNAME":"DELL-115"})
        with patch.object(worker,"os",mock_os),patch(
            "scripts.bosla_dell115_no_codex_controller._host_guard") as dell,patch.object(
            worker,"require_authorized_native_review_host") as native:
            worker._require_authorized_source_free_owner_host()
        dell.assert_called_once_with()
        native.assert_not_called()

    def test_dell_source_free_rejects_invalid_main_owner(self):
        mock_os=SimpleNamespace(name="nt",environ={"COMPUTERNAME":"DELL-115"})
        with patch.object(worker,"os",mock_os),patch(
            "scripts.bosla_dell115_no_codex_controller._host_guard",
            side_effect=RuntimeError("UNAUTHORIZED_DELL_OWNER")):
            with self.assertRaisesRegex(RuntimeError,"UNAUTHORIZED_DELL_OWNER"):
                worker._require_authorized_source_free_owner_host()

    def test_non_dell_keeps_native_review_host_authority(self):
        for name in ("yoga6","HP","OTHER"):
            mock_os=SimpleNamespace(name="nt",environ={"COMPUTERNAME":name})
            with self.subTest(name=name),patch.object(worker,"os",mock_os),patch.object(
                 worker,"require_authorized_native_review_host") as native,patch(
                 "scripts.bosla_dell115_no_codex_controller._host_guard") as dell:
                worker._require_authorized_source_free_owner_host()
                native.assert_called_once_with(worker.AUTHORITY)
                dell.assert_not_called()

    def test_provider_submission_flags_cannot_enter_sourcefree_owner(self):
        with patch.object(worker,"_require_authorized_source_free_owner_host") as guard,patch.object(worker,"_print") as output:
            self.assertEqual(worker.main([
                "--source-free-advance","--execute",
                "--allow-generated-text-transfer",
            ]),2)
        guard.assert_not_called()
        self.assertEqual(
            output.call_args.args[0]["status"],
            "STOP_SOURCE_FREE_MODE_MUST_NOT_REQUEST_PROVIDER",
        )
        with patch.object(worker,"_require_authorized_source_free_owner_host") as guard,patch.object(worker,"_print"):
            self.assertEqual(worker.main([
                "--source-free-advance","--allow-generated-text-transfer",
            ]),2)
        guard.assert_not_called()

    def test_non_windows_cannot_claim_dell_source_free(self):
        mock_os=SimpleNamespace(name="posix",environ={"COMPUTERNAME":"DELL-115"})
        with patch.object(worker,"os",mock_os),patch.object(
             worker,"require_authorized_native_review_host") as native,patch(
             "scripts.bosla_dell115_no_codex_controller._host_guard") as dell:
            worker._require_authorized_source_free_owner_host()
        native.assert_called_once_with(worker.AUTHORITY)
        dell.assert_not_called()


if __name__=="__main__":
    unittest.main()
