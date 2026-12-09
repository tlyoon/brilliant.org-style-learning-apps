"""BSA437: negative controls for owner-attested 23-hour Drive lease handoff.

Pure local fixtures; no Google credentials, browser, model Send, scientific
signature, GitHub mutation, or Windows Task Scheduler side effects.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from scripts import bosla_bsa437_operator_attested_lease_renewal as renewal
from scripts import bosla_bsa400_continuation_supervisor as controller
from scripts import bosla_portable_development_governor as governor

NOW = datetime(2026, 12, 9, 8, 26, tzinfo=timezone.utc)
HEAD = "a" * 40
SHA = "2b71855d5a8d606c7249c1852ee8352b89601e01338b3bcd9c34ecc516e3abe8"
REV = "2026-12-04T06:47:37.971Z"


class OperatorVerifiedLeaseTests(TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name) / "repo"
        self.root.mkdir()
        self.master = Path(folder.name) / "master.md"
        self.master.write_text("reviewed source bytes", encoding="utf-8")
        self.lease = Path(folder.name) / "state" / "lease.json"
        self.lease.parent.mkdir()
        self.metadata = {
            "verifiedVia": renewal.REQUIRED_SOURCE,
            "observedAtUtc": (NOW - timedelta(seconds=30)).isoformat(),
            "masterFileId": governor.MASTER_ID,
            "masterSha256": SHA,
            "masterRevision": REV,
        }
        self.owner = {
            "newAIProviderCallsAllowed": False,
            "publicCoursePublicationAuthorized": False,
        }
        self.scope = {
            "codexAllowed": False,
            "existingTaskCreativeBrokerAuthorized": True,
        }
        self.git = {"localSha": HEAD, "mainSha": HEAD, "branch": ""}
        self.pin = {"verifiedSourceSha256": SHA, "liveSourceVerifiedAt": REV}
        self.patches = [
            patch.object(renewal.governor, "_load_json",
                         side_effect=lambda root, name: self.pin),
            patch.object(renewal.governor, "validate_master",
                         return_value={"status": "BSA396_LIVE_MASTER_MATCHED_REVIEWED_PIN"}),
            patch.object(renewal.governor, "validate_project_policy",
                         side_effect=lambda root: self.scope),
            patch.object(renewal.governor, "git_reconcile",
                         side_effect=lambda root, fetch=False: self.git),
            patch.object(renewal.controller, "_authorization",
                         side_effect=lambda root: self.owner),
        ]
        for p in self.patches:
            p.start()
            self.addCleanup(p.stop)
        old = {
            "taskName": controller.TASK_NAME,
            "masterFileId": governor.MASTER_ID,
            "verifiedVia": renewal.REQUIRED_SOURCE,
            "masterSha256": SHA,
            "masterRevision": REV,
            "authenticatedAtUtc": (NOW - timedelta(hours=25)).isoformat(),
            "validUntilUtc": (NOW - timedelta(hours=2)).isoformat(),
        }
        controller._write(self.lease, {
            **old, "integritySha256": controller._digest(old)})
        self.before = self.lease.read_bytes()

    def attempt(self):
        return renewal.renew(
            root=self.root, master=self.master, lease=self.lease,
            metadata=self.metadata, now=NOW)

    def blocked(self, marker):
        with self.assertRaisesRegex(renewal.RenewalHold, marker):
            self.attempt()
        self.assertEqual(self.lease.read_bytes(), self.before)

    def test_valid_fresh_source_bound_observation_replaces_expired_lease(self):
        result = self.attempt()
        self.assertEqual(result["status"], "BSA437_OPERATOR_ATTESTED_LEASE_RENEWED")
        self.assertFalse(result["workerStarted"])
        self.assertEqual(result["newAcademicAdmissions"], 0)
        self.assertFalse(result["automaticCodeMerge"])
        self.assertFalse(result["publicationAuthorized"])
        receipt = json.loads(self.lease.read_text(encoding="utf-8"))
        self.assertEqual(receipt["masterRevision"], REV)
        self.assertEqual(receipt["masterSha256"], SHA)
        self.assertEqual(receipt["validUntilUtc"],
                         (NOW + timedelta(hours=23)).isoformat())
        self.assertEqual(receipt["integritySha256"], controller._digest(
            {k: v for k, v in receipt.items() if k != "integritySha256"}))
        self.assertEqual(controller._live_lease(
            self.root, self.lease, NOW)["contractVerificationMode"],
            "WITHIN_RECENT_LIVE_ATTESTATION_WINDOW")

    def test_stale_observation_does_not_become_new_fresh_lease(self):
        self.metadata["observedAtUtc"] = (NOW - timedelta(minutes=6)).isoformat()
        self.blocked("STALE_OR_FUTURE")

    def test_future_observation_is_not_trusted(self):
        self.metadata["observedAtUtc"] = (NOW + timedelta(seconds=1)).isoformat()
        self.blocked("STALE_OR_FUTURE")

    def test_absent_operator_connector_provenance_holds(self):
        self.metadata.pop("verifiedVia")
        self.blocked("AUTHENTICATED_CONNECTOR_REQUIRED")

    def test_local_time_must_be_utc_aware(self):
        with self.assertRaisesRegex(renewal.RenewalHold, "UNZONED_LOCAL_CLOCK"):
            renewal.prepare_receipt(
                root=self.root, master=self.master, metadata=self.metadata,
                now=NOW.replace(tzinfo=None))

    def test_remote_sha_change_requires_reviewed_rotation(self):
        self.metadata["masterSha256"] = "f" * 64
        self.blocked("DOES_NOT_MATCH_REVIEWED_PIN")

    def test_remote_revision_change_requires_reviewed_rotation(self):
        self.metadata["masterRevision"] = "2026-12-09T08:15:00.000Z"
        self.blocked("DOES_NOT_MATCH_REVIEWED_PIN")

    def test_wrong_file_id_is_not_a_master_attestation(self):
        self.metadata["masterFileId"] = "arbitrary-unrelated-file"
        self.blocked("DOES_NOT_MATCH_REVIEWED_PIN")

    def test_source_byte_mismatch_holds_without_writing(self):
        with patch.object(renewal.governor, "validate_master",
                          side_effect=governor.GateStop(
                              "BSA396_LOCAL_MASTER_NOT_CURRENT_DRIVE_REVISION")):
            with self.assertRaisesRegex(governor.GateStop, "LOCAL_MASTER"):
                self.attempt()
        self.assertEqual(self.lease.read_bytes(), self.before)

    def test_owner_policy_revocation_does_not_renew(self):
        self.owner["newAIProviderCallsAllowed"] = True
        self.blocked("OWNER_SCOPE_NOT_VERIFIED")

    def test_creative_dispatch_policy_revocation_does_not_renew(self):
        self.scope["existingTaskCreativeBrokerAuthorized"] = False
        self.blocked("OWNER_SCOPE_NOT_VERIFIED")

    def test_dirty_or_outdated_main_does_not_renew(self):
        self.git["localSha"] = "b" * 40
        self.blocked("CLEAN_PROTECTED_MAIN_REQUIRED")

    def test_corrupt_preexisting_receipt_is_not_overwritten(self):
        self.lease.write_text('{"tampered": true}', encoding="utf-8")
        corrupt = self.lease.read_bytes()
        with self.assertRaises(controller.Hold):
            self.attempt()
        self.assertEqual(self.lease.read_bytes(), corrupt)

    def test_missing_previous_owner_receipt_does_not_bootstrap_one(self):
        self.lease.unlink()
        with self.assertRaisesRegex(renewal.RenewalHold,
                                    "EXISTING_OWNER_LEASE_REQUIRED"):
            self.attempt()

    def test_unrelated_new_lease_is_not_accepted(self):
        prev = json.loads(self.lease.read_text())
        prev["masterSha256"] = "f" * 64
        body = {k: v for k, v in prev.items() if k != "integritySha256"}
        controller._write(self.lease, {
            **body, "integritySha256": controller._digest(body)})
        original = self.lease.read_bytes()
        with self.assertRaises((controller.Hold, governor.GateStop, renewal.RenewalHold)):
            self.attempt()
        self.assertEqual(self.lease.read_bytes(), original)
