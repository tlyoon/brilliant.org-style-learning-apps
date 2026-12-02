"""BSA382 Dell-115 no-Codex unattended controller fault injection."""
from __future__ import annotations

from contextlib import nullcontext
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
import json
import subprocess
import sys

from scripts import bosla_dell115_no_codex_controller as owner


class GuardedDellNoCodex(TestCase):
    def setUp(self):
        self.temp=Path(self.enterContext(TemporaryDirectory()))
    def test_argv_rejects_codex_and_unapproved_commands(self):
        for argv in (
            ["codex.exe","exec","prompt"], ["powershell.exe","-Command","irm"],
            [sys.executable,"codex","exec"],
            [sys.executable,"-c","codex exec arbitrary"],
            [sys.executable,"--merge-to-main"],
        ):
            with self.subTest(argv=argv),self.assertRaises(owner.SafetyStop):
                owner._run(argv)
    def test_no_shell_and_bounded_child_timeout(self):
        with patch.object(owner.subprocess,"run") as call:
            call.return_value=type("X",(),{"returncode":0,"stdout":"done"})()
            self.assertEqual(owner._run([sys.executable,"-V"],timeout=15),"done")
            self.assertIs(call.call_args.kwargs["shell"],False)
            self.assertEqual(call.call_args.kwargs["timeout"],15)
        with self.assertRaises(owner.SafetyStop):
            owner._run([sys.executable,"-V"],timeout=99999)
    def test_refuse_host_that_is_not_dell115(self):
        with patch.dict(owner.os.environ, {"COMPUTERNAME":"YOGA6"}):
            with self.assertRaisesRegex(owner.SafetyStop,"NOT_AUTHORIZED_DELL115"):
                owner._host_guard()
    def test_changed_files_never_include_public_or_secret_paths(self):
        for f in (
            "app_generator/validation/new_science.py",
            "tests/test_science.py","docs/recurrence_registry.json",
            "app_generator/runtime/v3_new_adapter.py",
        ):
            self.assertTrue(owner._safe_changed_path(f))
        for f in (
            ".github/workflows/validate.yml", "app/index.html", "AGENTS.md",
            "docs/secret.key", "tests/.env", "docs/source.pdf",
            "../private/secret.json", "tests/../../private/secret",
            "tests\\bad.py","/root/evil.py",
        ):
            self.assertFalse(owner._safe_changed_path(f),f)
    def test_reviewed_code_requires_explicit_applied_approval(self):
        with patch.object(owner,"STATUS_DIR",self.temp):
            self.assertIsNone(owner._review_record())
            (self.temp/"reviewed-pr.json").write_text(json.dumps({
                "intent":"OWNER_REVIEWED_CODE_INTEGRATION",
                "approvedBy":"PENDING",
                "prNumber":228,
                "headSha":"a"*40,"baseSha":"b"*40
            }))
            with self.assertRaisesRegex(owner.SafetyStop,"LACKS_EXPLICIT_APPROVAL"):
                owner._review_record()
            data=json.loads((self.temp/"reviewed-pr.json").read_text())
            data["approvedBy"]="EXPLICIT_USER_AUTHORIZATION"
            (self.temp/"reviewed-pr.json").write_text(json.dumps(data))
            self.assertEqual(owner._review_record()["prNumber"],228)
    def test_only_exact_green_push_and_pr_are_admissible(self):
        sha="a"*40
        with patch.object(owner,"_gh",return_value=json.dumps([
            {"event":"push","headSha":sha,"status":"completed","conclusion":"success"},
            {"event":"pull_request","headSha":sha,"status":"completed","conclusion":"success"},
        ])):
            self.assertEqual(owner._ci_state(sha),"BSA382_EXACT_HOSTED_CI_PASSED")
        for rows,code in [
            ([{"event":"push","headSha":sha,"status":"completed","conclusion":"success"}],
             "BSA382_BOTH_HOSTED_CI_RESULTS_REQUIRED"),
            ([{"event":"push","headSha":sha,"status":"in_progress","conclusion":""},
              {"event":"pull_request","headSha":sha,"status":"completed","conclusion":"success"}],
             "BSA382_EXACT_HOSTED_CI_RUNNING"),
            ([{"event":"push","headSha":sha,"status":"completed","conclusion":"failure"},
              {"event":"pull_request","headSha":sha,"status":"completed","conclusion":"success"}],
             "BSA382_EXACT_HOSTED_CI_FAILED"),
        ]:
            with patch.object(owner,"_gh",return_value=json.dumps(rows)):
                self.assertEqual(owner._ci_state(sha),code)
    def test_no_automatic_remote_fast_forward_until_ci_passes(self):
        old="b"*40
        new="c"*40
        with (patch.object(owner,"_git",return_value=new+"\trefs/heads/"+owner.DEV_BRANCH),
              patch.object(owner,"_ci_state",return_value="BSA382_EXACT_HOSTED_CI_RUNNING"),
              self.assertRaisesRegex(owner.SafetyStop,"REMOTE_CODE_NOT_VERIFIED")):
            owner._maybe_fast_forward(old)
    def test_dirty_worktree_must_be_quarantined_not_reset(self):
        with (patch.object(owner,"_git",side_effect=[
            owner.DEV_BRANCH,owner.REMOTE," M app_generator/validation/altered.py",
        ]),self.assertRaisesRegex(owner.SafetyStop,"DIRTY_DEVELOPMENT_WORKTREE")):
            owner._repo_guard()
    def test_source_sha_never_accepts_mismatched_candidate(self):
        with (patch.object(owner,"SOURCE",self.temp/"source.pdf"),
              patch.object(owner,"CANDIDATE",self.temp/"candidate.json")):
            (self.temp/"source.pdf").write_bytes(b"incorrect")
            (self.temp/"candidate.json").write_bytes(b"incorrect")
            self.assertEqual(owner._source_preflight(),"BSA382_SELECTED_SOURCE_HASH_MISMATCH")
    def test_restart_state_preserves_monotonic_guard(self):
        with patch.object(owner,"STATUS_DIR",self.temp):
            current=owner._load_state()
            self.assertEqual(current["cycle"],0)
            owner._atomic_json(self.temp/"state.json",current)
            self.assertEqual(owner._load_state(),current)
            current["codexAllowed"]=True
            owner._atomic_json(self.temp/"state.json",current)
            with self.assertRaisesRegex(owner.SafetyStop,"PRIOR_STATE_IDENTITY_CHANGED"):
                owner._load_state()
    def test_controller_does_not_fake_academic_pass_during_migration(self):
        with (patch.object(owner,"STATUS_DIR",self.temp),
              patch.object(owner,"_host_guard"),
              patch.object(owner,"SingleFlight",return_value=nullcontext()),
              patch.object(owner,"_repo_guard",return_value="b"*40),
              patch.object(owner,"_maybe_fast_forward",return_value="b"*40),
              patch.object(owner,"_ci_state",return_value="BSA382_EXACT_HOSTED_CI_PASSED"),
              patch.object(owner,"_run_code_regressions",return_value="BSA382_EXACT_HEAD_CODE_REGRESSION_PASSED"),
              patch.object(owner,"_source_preflight",return_value="BSA382_ORIGINAL_SOURCE_VERIFIED"),
              patch.object(owner,"_owner_evidence_preflight",return_value="BSA382_SIGNED_OWNER_EVIDENCE_MIGRATION_REQUIRED"),
              patch.object(owner,"_process_reviewed_pr",return_value="BSA382_NO_REVIEWED_CODE_INTEGRATION_PENDING")):
            one=owner._one_cycle()
            two=owner._one_cycle()
            self.assertEqual(two["cycle"],2)
            self.assertEqual(one["state"],"BSA382_ACTIVE_DETERMINISTIC_ENGINEERING_NO_CODEX")
            self.assertIsNone(one["academicCountConfirmedOnDell"])
            self.assertFalse(one["unattendedModelCodingActive"])
            self.assertEqual(two["nextAction"],"TRANSFER_AND_INDEPENDENTLY_VERIFY_86_SIGNED_RECEIPTS")
            self.assertEqual(len((self.temp/"history.jsonl").read_text().splitlines()),2)


    def test_ci_running_is_normal_zero_exit_status(self):
        with patch.object(owner,"_one_cycle",return_value={
            "state":"BSA382_EXACT_HOSTED_CI_RUNNING",
            "codexAllowed":False
        }):
            self.assertEqual(owner.main(["--once"]),0)
    def test_verified_legacy_head_is_not_relabelled_as_current(self):
        previous="a"*40
        current="b"*40
        with (patch.object(owner,"STATUS_DIR",self.temp),
              patch.object(owner,"_host_guard"),
              patch.object(owner,"SingleFlight",return_value=nullcontext()),
              patch.object(owner,"_repo_guard",return_value=current),
              patch.object(owner,"_maybe_fast_forward",return_value=current),
              patch.object(owner,"_ci_state",return_value="BSA382_EXACT_HOSTED_CI_PASSED"),
              patch.object(owner,"_run_code_regressions",return_value="BSA382_EXACT_HEAD_CODE_REGRESSION_PASSED"),
              patch.object(owner,"_source_preflight",return_value="BSA382_ORIGINAL_SOURCE_VERIFIED"),
              patch.object(owner,"_owner_evidence_preflight",return_value="BSA382_SIGNED_OWNER_HISTORY_PRESENT"),
              patch.object(owner,"_history_fingerprint",return_value="c"*64),
              patch.object(owner,"_process_reviewed_pr",return_value="BSA382_NO_REVIEWED_CODE_INTEGRATION_PENDING"),
              patch.object(owner,"_run_science_readback",
                return_value=("BSA382_INDEPENDENT_OWNER_SCIENCE_READBACK_PASS",86,previous)) as readback):
            first=owner._one_cycle()
            second=owner._one_cycle()
            self.assertEqual(readback.call_count,1)
            self.assertEqual(first["academicCountConfirmedOnDell"],86)
            self.assertEqual(first["lastSignedHead"],previous)
            self.assertEqual(first["lastSignedReadbackForCodeHead"],current)
            self.assertEqual(second["lastScience"],"BSA383_PREVIOUS_INDEPENDENT_READBACK_UNCHANGED")
            self.assertEqual(second["nextAction"],"REBUILD_ORIGINAL_SOURCE_OWNER_AT_CURRENT_GIT_HEAD_FOR_A88")
    def test_valid_71_signed_frontier_inventory_and_precise_error_code(self):
        h = self.temp / "long-horizon-development"
        h.mkdir()
        for i in range(71):
            (h / f"historical-{i:03}.json").write_text("{}")
        with patch.object(owner, "PRIVATE", self.temp):
            self.assertEqual(len(owner._history_fingerprint()), 64)
            for f in sorted(h.glob("*.json"))[:12]:
                f.unlink()
            with self.assertRaisesRegex(owner.SafetyStop, "BSA383_SIGNED_FRONTIER_INVENTORY_INCOMPLETE"):
                owner._history_fingerprint()

    def test_history_digest_changes_when_any_receipt_changes(self):
        h=self.temp/"long-horizon-development"
        h.mkdir()
        for i in range(110):
            (h/f"proof-{i:03}.json").write_text('{"count":86}')
        with patch.object(owner,"PRIVATE",self.temp):
            first=owner._history_fingerprint()
            (h/"proof-091.json").write_text('{"count":85}')
            self.assertNotEqual(first,owner._history_fingerprint())
            (h/"proof-091.json").unlink()
            self.assertNotEqual(first,owner._history_fingerprint())


if __name__ == "__main__":
    import unittest
    unittest.main()
