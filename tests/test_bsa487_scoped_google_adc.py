"""Adversarial offline tests for BSA487's scoped owner-supplied ADC binding."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from app_generator.runtime.bsa487_scoped_google_adc import (
    MASTER_ID, ScopedADCBindingHold, scoped_drive_adc,
)


class BSA487ScopedADCTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.local = self.root / "Local"
        self.state = self.local / "Microvid" / "BoslaBSA449"
        self.state.mkdir(parents=True)
        self.credential = self.local / "Microvid" / "google_cloud_credentials.json"
        self.identity = "test-only@sample.iam.gserviceaccount.com"
        self.credential.write_text(json.dumps({
            "type": "service_account", "client_email": self.identity,
            "private_key": "offline test fixture only",
            "token_uri": "https://oauth2.googleapis.com/token",
        }), encoding="utf-8")
        self.config = self.state / "google_adc_binding.json"
        self.binding = {
            "schemaVersion": 1, "sourceFileId": MASTER_ID,
            "credentialsFile": str(self.credential),
            "credentialType": "service_account",
            "expectedPrincipal": self.identity,
        }

    def _write(self, value=None):
        self.config.write_text(json.dumps(self.binding if value is None else value),
                               encoding="utf-8")

    def test_unconfigured_does_not_modify_env(self):
        self.credential.unlink()
        env = {}
        with scoped_drive_adc(self.state, environ=env, localappdata=self.local) as status:
            self.assertEqual(status, "BSA487_NO_LOCAL_BINDING")
            self.assertNotIn("GOOGLE_APPLICATION_CREDENTIALS", env)

    def test_preauthorized_identity_without_config(self):
        from app_generator.runtime.bsa487_scoped_google_adc import PREAUTHORIZED_PRINCIPAL
        self.credential.write_text(json.dumps({
            "type": "service_account",
            "client_email": PREAUTHORIZED_PRINCIPAL,
            "private_key": "offline test fixture only",
            "token_uri": "https://oauth2.googleapis.com/token",
        }), encoding="utf-8")
        env = {"OTHER": "preserved"}
        with scoped_drive_adc(self.state, environ=env, localappdata=self.local) as status:
            self.assertEqual(status, "BSA487_PREAUTHORIZED_LOCAL_SERVICE_ACCOUNT")
            self.assertEqual(env["GOOGLE_APPLICATION_CREDENTIALS"], str(self.credential))
        self.assertEqual(env, {"OTHER": "preserved"})

    def test_preauthorized_wrong_identity_fails_closed(self):
        with self.assertRaises(ScopedADCBindingHold):
            with scoped_drive_adc(self.state, environ={}, localappdata=self.local):
                pass

    def test_preauthorized_wrong_token_uri_fails_closed(self):
        from app_generator.runtime.bsa487_scoped_google_adc import PREAUTHORIZED_PRINCIPAL
        self.credential.write_text(json.dumps({
            "type": "service_account", "client_email": PREAUTHORIZED_PRINCIPAL,
            "private_key": "offline fixture", "token_uri": "https://example.invalid/",
        }), encoding="utf-8")
        with self.assertRaises(ScopedADCBindingHold):
            with scoped_drive_adc(self.state, environ={}, localappdata=self.local):
                pass

    def test_invalid_owner_config_cannot_fallback(self):
        from app_generator.runtime.bsa487_scoped_google_adc import PREAUTHORIZED_PRINCIPAL
        self.credential.write_text(json.dumps({
            "type": "service_account", "client_email": PREAUTHORIZED_PRINCIPAL,
            "private_key": "offline fixture",
            "token_uri": "https://oauth2.googleapis.com/token",
        }), encoding="utf-8")
        self._write({"invalid": True})
        with self.assertRaises(ScopedADCBindingHold):
            with scoped_drive_adc(self.state, environ={}, localappdata=self.local):
                pass

    def test_preauthorized_symlink_fails_closed(self):
        outside = self.root / "outside_credentials.json"
        outside.write_text(self.credential.read_text(encoding="utf-8"), encoding="utf-8")
        self.credential.unlink()
        try:
            self.credential.symlink_to(outside)
        except (OSError, NotImplementedError):
            self.skipTest("OS does not permit symlinks")
        with self.assertRaises(ScopedADCBindingHold):
            with scoped_drive_adc(self.state, environ={}, localappdata=self.local):
                pass

    def test_owner_bound_only_during_context(self):
        self._write()
        env = {"OTHER": "kept"}
        with scoped_drive_adc(self.state, environ=env, localappdata=self.local) as status:
            self.assertEqual(status, "BSA487_OWNER_PROVISIONED_LOCAL_BINDING")
            self.assertEqual(env["GOOGLE_APPLICATION_CREDENTIALS"], str(self.credential))
        self.assertEqual(env, {"OTHER": "kept"})

    def test_error_inside_context_also_restores_env(self):
        self._write()
        env = {}
        with self.assertRaisesRegex(RuntimeError, "simulation"):
            with scoped_drive_adc(self.state, environ=env, localappdata=self.local):
                raise RuntimeError("simulation")
        self.assertNotIn("GOOGLE_APPLICATION_CREDENTIALS", env)

    def test_explicit_identity_is_never_overridden(self):
        self._write({"incorrect": True})
        env = {"GOOGLE_APPLICATION_CREDENTIALS": "explicit-owner-choice"}
        with scoped_drive_adc(self.state, environ=env, localappdata=self.local) as status:
            self.assertEqual(status, "BSA487_EXPLICIT_ADC_UNCHANGED")
            self.assertEqual(env["GOOGLE_APPLICATION_CREDENTIALS"],
                             "explicit-owner-choice")

    def test_wrong_source_id_rejected(self):
        self._write({**self.binding, "sourceFileId": "unapproved"})
        with self.assertRaises(ScopedADCBindingHold):
            with scoped_drive_adc(self.state, environ={}, localappdata=self.local):
                pass

    def test_wrong_principal_rejected(self):
        self._write({**self.binding, "expectedPrincipal":
                     "different@sample.iam.gserviceaccount.com"})
        with self.assertRaises(ScopedADCBindingHold):
            with scoped_drive_adc(self.state, environ={}, localappdata=self.local):
                pass

    def test_outside_local_appdata_rejected(self):
        self._write({**self.binding, "credentialsFile":
                     str(self.root / "outside.json")})
        with self.assertRaises(ScopedADCBindingHold):
            with scoped_drive_adc(self.state, environ={}, localappdata=self.local):
                pass

    def test_broken_symlink_config_is_rejected(self):
        try:
            self.config.symlink_to(self.root / "missing.json")
        except (OSError, NotImplementedError):
            self.skipTest("OS does not permit symlinks")
        with self.assertRaises(ScopedADCBindingHold):
            with scoped_drive_adc(self.state, environ={}, localappdata=self.local):
                pass

    def test_oversized_config_rejected(self):
        self.config.write_text("x" * 4100, encoding="utf-8")
        with self.assertRaises(ScopedADCBindingHold):
            with scoped_drive_adc(self.state, environ={}, localappdata=self.local):
                pass

    def test_reject_non_service_account(self):
        self._write()
        self.credential.write_text(json.dumps({"type": "authorized_user"}),
                                   encoding="utf-8")
        with self.assertRaises(ScopedADCBindingHold):
            with scoped_drive_adc(self.state, environ={}, localappdata=self.local):
                pass

    def test_error_message_does_not_contain_secret(self):
        self._write()
        self.credential.write_text(json.dumps({
            "type": "service_account", "client_email": "wrong",
            "private_key": "THIS_IS_A_TEST_SECRET",
            "token_uri": "https://oauth2.googleapis.com/token",
        }), encoding="utf-8")
        try:
            with scoped_drive_adc(self.state, environ={}, localappdata=self.local):
                pass
        except ScopedADCBindingHold as exc:
            self.assertNotIn("THIS_IS_A_TEST_SECRET", str(exc))
        else:
            self.fail("identity mismatch must hold")


if __name__ == "__main__":
    unittest.main()
