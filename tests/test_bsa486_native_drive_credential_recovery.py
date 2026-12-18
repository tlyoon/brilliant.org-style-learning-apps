"""BSA486 adversarial tests: candidate discovery is never auth evidence."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scripts.bosla_bsa486_native_drive_credential_recovery import (
    BAD_EXPLICIT, CANDIDATE, ENROLLMENT, native_adc_probe,
)


class NativeCredentialRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.home = Path(self.tmp.name)

    def test_no_credentials_requires_real_owner_authorization(self):
        r = native_adc_probe(environ={}, home=self.home)
        self.assertEqual(r["status"], ENROLLMENT)
        self.assertFalse(r["authenticatedDriveRead"])
        self.assertFalse(r["initialAuthorizationCanBeAutoCreated"])
        self.assertTrue(r["mayContinueIndependentL2"])

    def test_explicit_authorized_candidate_remains_unverified(self):
        p = self.home / "owner-approved-adc.json"
        p.write_text('{"type":"authorized_user","refresh_token":"DO_NOT_DISCLOSE"}')
        r = native_adc_probe(environ={"GOOGLE_APPLICATION_CREDENTIALS": str(p)}, home=self.home)
        self.assertEqual(r["status"], CANDIDATE)
        self.assertTrue(r["credentialPresent"])
        self.assertFalse(r["authenticatedDriveRead"])
        self.assertNotIn(str(p), str(r))
        self.assertNotIn("DO_NOT_DISCLOSE", str(r))

    def test_bad_explicit_path_never_falls_back_to_other_identity(self):
        fallback = self.home / "gcloud" / "application_default_credentials.json"
        fallback.parent.mkdir()
        fallback.write_text("{}")
        env = {"GOOGLE_APPLICATION_CREDENTIALS": str(self.home / "missing.json"),
               "CLOUDSDK_CONFIG": str(self.home / "gcloud")}
        r = native_adc_probe(environ=env, home=self.home)
        self.assertEqual(r["status"], BAD_EXPLICIT)
        self.assertFalse(r["credentialPresent"])

    def test_custom_cloudsdk_config_is_discovered(self):
        p = self.home / "sdk" / "application_default_credentials.json"
        p.parent.mkdir()
        p.write_text("{}")
        r = native_adc_probe(environ={"CLOUDSDK_CONFIG": str(p.parent)}, home=self.home)
        self.assertEqual(r["status"], CANDIDATE)
        self.assertEqual(r["sourceKind"], "CLOUDSDK_CONFIG")

    def test_windows_appdata_and_xdg(self):
        for config, subpath in (
            ("APPDATA", Path("gcloud") / "application_default_credentials.json"),
            ("XDG_CONFIG_HOME", Path("gcloud") / "application_default_credentials.json"),
        ):
            with self.subTest(config=config):
                base = self.home / config.lower()
                p = base / subpath
                p.parent.mkdir(parents=True)
                p.write_text("{}")
                r = native_adc_probe(environ={config: str(base)}, home=self.home)
                self.assertEqual(r["status"], CANDIDATE)

    def test_symlink_and_oversized_rejected(self):
        p = self.home / "real.json"
        p.write_text("{}")
        symlink = self.home / "alias.json"
        try:
            symlink.symlink_to(p)
        except (OSError, NotImplementedError):
            self.skipTest("Symlinks unavailable in this environment")
        r = native_adc_probe(environ={"GOOGLE_APPLICATION_CREDENTIALS": str(symlink)}, home=self.home)
        self.assertEqual(r["status"], BAD_EXPLICIT)
        p.write_bytes(b"x" * 1_048_577)
        r = native_adc_probe(environ={"GOOGLE_APPLICATION_CREDENTIALS": str(p)}, home=self.home)
        self.assertEqual(r["status"], BAD_EXPLICIT)


if __name__ == "__main__":
    unittest.main()
