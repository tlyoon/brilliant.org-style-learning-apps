"""Adversarial tests for authenticated, race-checked BSA485 Drive evidence."""
from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts import bosla_bsa485_authenticated_master_transport as drive


TEXT = (
    "# Current Universal Contract\n"
    "## 23. Platform-Neutral Development\n"
    "Reviewed protected main is required.\n"
    f"Google Drive file ID " + drive.MASTER_ID + "\n"
).encode("utf-8")


class Reader:
    def __init__(self, body=TEXT, meta=None, after=None):
        self.body = body
        self.meta = meta or {
            "id": drive.MASTER_ID,
            "version": "7",
            "modifiedTime": "2026-12-11T15:00:48.304Z",
            "mimeType": "text/markdown",
        }
        self.after = after or self.meta
        self.calls = []

    def metadata(self, file_id):
        self.calls.append(("metadata", file_id))
        return self.meta if sum(x[0] == "metadata" for x in self.calls) == 1 else self.after

    def media(self, file_id, byte_limit):
        self.calls.append(("media", file_id))
        return self.body


class BSA485MasterTransportTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        p = self.root / drive.PIN_REL
        p.parent.mkdir()
        p.write_text(json.dumps({
            "sourceFileId": drive.MASTER_ID,
            "verifiedSourceSha256": sha256(TEXT).hexdigest(),
        }), encoding="utf-8")

    def test_pinned_api_exchange_does_not_self_attest_authentication(self):
        reader = Reader()
        result = drive.verify_remote_exchange(self.root, reader)
        self.assertEqual(result["sha256"], sha256(TEXT).hexdigest())
        self.assertEqual([x[0] for x in reader.calls],
                         ["metadata", "media", "metadata"])
        self.assertFalse(result["transportAuthenticated"])
        self.assertFalse(result["remoteFreshnessVerifiedThisCycle"])

    def test_only_trusted_google_adc_reader_grants_current_evidence(self):
        with patch.object(drive, "GoogleADCReader", return_value=Reader()):
            result = drive.fetch_current_authenticated_master(
                self.root, now=datetime(2026, 12, 15, tzinfo=timezone.utc))
        self.assertEqual(result["contractVerificationMode"], drive.LIVE_STATUS)
        self.assertTrue(result["remoteMetadataFetchedByProgram"])
        self.assertTrue(result["remoteFreshnessVerifiedThisCycle"])
        self.assertFalse(result["credentialValueIncluded"])
        self.assertFalse(result["studentPublicationAuthorized"])

    def test_would_not_authenticate_from_unprovisioned_google_adc(self):
        with patch.object(drive, "_adc_file_present", return_value=False):
            with self.assertRaisesRegex(drive.MasterTransportHold,
                                        "ADC_NOT_PROVISIONED"):
                drive.GoogleADCReader()

    def test_disallowed_remote_id_and_mime(self):
        for replace in ({"id": "attacker"}, {"mimeType": "application/vnd.google-apps.document"},
                        {"modifiedTime": "2020"}, {"version": ""}):
            meta = Reader().meta.copy()
            meta.update(replace)
            with self.subTest(replace=replace), self.assertRaises(drive.MasterTransportHold):
                drive.verify_remote_exchange(self.root, Reader(meta=meta))

    def test_remote_changes_between_metadata_and_bytes(self):
        for changed in ({"version": "8"}, {"modifiedTime": "2026-12-15T01:00:00Z"},
                        {"mimeType": "text/plain"}):
            end = Reader().meta.copy()
            end.update(changed)
            with self.subTest(changed=changed), self.assertRaisesRegex(
                    drive.MasterTransportHold, "CHANGED_DURING_READ"):
                drive.verify_remote_exchange(self.root, Reader(after=end))

    def test_hash_drift_and_oversized_unverified_content(self):
        for payload in (TEXT + b"x", b"", b"1" * (drive.MAX_SOURCE_BYTES + 1)):
            with self.subTest(size=len(payload)), self.assertRaises(drive.MasterTransportHold):
                drive.verify_remote_exchange(self.root, Reader(body=payload))

    def test_forged_pin_fails_closed(self):
        p = self.root / drive.PIN_REL
        data = json.loads(p.read_text())
        data["verifiedSourceSha256"] = "0" * 64
        p.write_text(json.dumps(data))
        with self.assertRaisesRegex(drive.MasterTransportHold, "DIFFERS_FROM"):
            drive.verify_remote_exchange(self.root, Reader())

    def test_pin_nonobject_and_missing(self):
        p = self.root / drive.PIN_REL
        p.write_text("[]")
        with self.assertRaises(drive.MasterTransportHold):
            drive.verify_remote_exchange(self.root, Reader())
        p.unlink()
        with self.assertRaisesRegex(drive.MasterTransportHold, "PIN_MISSING"):
            drive.verify_remote_exchange(self.root, Reader())

    def test_scope_incorrect_even_if_hash_is_pinned(self):
        wrong = b"not really the Universal Contract"
        p = self.root / drive.PIN_REL
        p.write_text(json.dumps({
            "sourceFileId": drive.MASTER_ID,
            "verifiedSourceSha256": sha256(wrong).hexdigest(),
        }))
        with self.assertRaisesRegex(drive.MasterTransportHold, "SCOPE_INVALID"):
            drive.verify_remote_exchange(self.root, Reader(body=wrong))

    def test_naive_clock_rejected(self):
        with self.assertRaisesRegex(drive.MasterTransportHold, "NAIVE_CLOCK"):
            drive.fetch_current_authenticated_master(
                self.root, now=datetime(2026, 12, 15))


if __name__ == "__main__":
    unittest.main()
