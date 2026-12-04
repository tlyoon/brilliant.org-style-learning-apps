"""BSA391 immutable historical archive and one-head V36 recovery regression."""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from scripts import bosla_dell115_c3_archive_recovery as bsa
from scripts import bosla_dell115_no_codex_controller as owner


class DellC3ArchiveRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / "source"
        self.target = self.root / "target"
        self.source.mkdir()
        self.target.mkdir()
        self.inputs = {
            "old.json": b'{"old":"verified campaign"}',
            "frozen/worktree/package.json": b'{"activities":[]}',
        }
        self.files = {
            name: sha256(blob).hexdigest()
            for name, blob in self.inputs.items()
        }
        for name, blob in self.inputs.items():
            p = self.source / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(blob)

    def test_exact_missing_archive_restored_and_idempotently_rechecked(self):
        self.assertEqual(bsa._restore_files(self.source, self.target, self.files),2)
        self.assertEqual(bsa._restore_files(self.source, self.target, self.files),0)
        for name, original in self.inputs.items():
            self.assertEqual((self.target/name).read_bytes(),original)

    def test_existing_corrupt_evidence_cannot_be_overwritten(self):
        dst = self.target / "old.json"
        dst.write_bytes(b"tampered")
        with self.assertRaisesRegex(bsa.ArchiveStop, "HASH_MISMATCH"):
            bsa._restore_files(self.source,self.target,self.files)
        self.assertEqual(dst.read_bytes(),b"tampered")

    def test_poisoned_source_refused_before_copy(self):
        (self.source/"old.json").write_bytes(b"fabricated")
        with self.assertRaisesRegex(bsa.ArchiveStop, "HASH_MISMATCH"):
            bsa._restore_files(self.source,self.target,self.files)
        self.assertFalse((self.target/"old.json").exists())

    def test_valid_target_can_survive_missing_cloud_mount(self):
        for name, blob in self.inputs.items():
            p=self.target/name
            p.parent.mkdir(parents=True,exist_ok=True)
            p.write_bytes(blob)
        self.assertEqual(
            bsa._restore_files(self.root/"offline",self.target,self.files),0
        )

    def test_traversal_and_wrong_sha_are_rejected(self):
        for names in ({"../escape.json":"a"*64},{"old.json":"NOT_SHA"}):
            with self.assertRaisesRegex(bsa.ArchiveStop, "UNSAFE_RESTORATION"):
                bsa._restore_files(self.source,self.target,names)

    def test_missing_cloud_source_fails_closed_without_new_claim(self):
        with self.assertRaisesRegex(bsa.ArchiveStop,"MISSING_OR_UNSAFE"):
            bsa._restore_files(self.root/"offline",self.target,self.files)
        self.assertFalse((self.target/"old.json").exists())

    def test_original_archive_production_manifest_is_exact_and_seven(self):
        self.assertEqual(len(bsa.FILES),7)
        self.assertTrue(all(len(x)==64 for x in bsa.FILES.values()))
        self.assertNotIn("source.pdf"," ".join(bsa.FILES))
        self.assertEqual(
            bsa.FILES["C3_round2_worktree_92_1_20261104/content/chapter-92/section-92-1/package.json"],
            "f7d3687fb26a6ddc5f895a5a992e3f949d9c38b82c2a7d76229dd0a81610829f"
        )

    def test_owner_dispatch_once_for_same_verified_signed_evidence(self):
        head="a"*40
        archive={
            "filesVerified":7,
            "historicalC3":"FAILED_LIMITED_CAMPAIGN",
            "archiveFingerprint":"d"*64,
        }
        state={
            "lastHead":head,"lastSignedHead":"b"*40,
            "academicCountConfirmedOnDell":86,
        }
        response=SimpleNamespace(
            returncode=3,
            stderr='{"errorCode": "V3_NATIVE_ADAPTER_V6_CHECKPOINT_CHANGED"}',
            stdout='{"status":"STOP_YOGA6_RECOVERY_WORKER"}',
        )
        with (
            patch.object(owner,"_host_guard"),
            patch.object(owner,"_load_state",return_value=state),
            patch.object(owner,"_repo_guard",return_value=head),
            patch.object(owner,"_ci_state",return_value="BSA382_EXACT_HOSTED_CI_PASSED"),
            patch.object(owner,"_source_preflight",return_value="BSA382_ORIGINAL_SOURCE_VERIFIED"),
            patch.object(owner,"_history_fingerprint",return_value="f"*64),
            patch.object(owner,"STATUS_DIR",self.root),
            patch.object(bsa.subprocess,"run",return_value=response) as child,
        ):
            first=bsa.bounded_sourcefree_owner(archive)
            self.assertEqual(first["status"],"BSA391_SOURCEFREE_OWNER_REPORTED_STOP")
            self.assertFalse(first["academicAcceptanceAdvanced"])
            self.assertEqual(first["lastStopCode"],"V3_NATIVE_ADAPTER_V6_CHECKPOINT_CHANGED")
            second=bsa.bounded_sourcefree_owner(archive)
            self.assertEqual(second["status"],"BSA391_PREVIOUS_ATTEMPT_SAME_EVIDENCE_NOT_REPLAYED")
            child.assert_called_once()
            args=child.call_args.args[0]
            self.assertEqual(args[-1],"--source-free-advance")
            self.assertFalse(any("codex" in x.lower() for x in args))
            self.assertNotIn("--execute",args)
            self.assertNotIn("--allow-generated-text-transfer",args)

    def test_owner_wont_attempt_without_two_green_ci(self):
        with (
            patch.object(owner,"_host_guard"),
            patch.object(owner,"_load_state",return_value={"lastHead":"a"*40,"lastSignedHead":"b"*40}),
            patch.object(owner,"_repo_guard",return_value="a"*40),
            patch.object(owner,"_ci_state",return_value="BSA382_EXACT_HOSTED_CI_RUNNING"),
            patch.object(bsa.subprocess,"run") as child,
        ):
            result=bsa.bounded_sourcefree_owner({
                "filesVerified":7,"historicalC3":"FAILED_LIMITED_CAMPAIGN"
            })
            self.assertEqual(result["status"],"BSA391_WAIT_CURRENT_HEAD_TWO_GREEN_CI")
            child.assert_not_called()


if __name__ == "__main__":
    unittest.main()
