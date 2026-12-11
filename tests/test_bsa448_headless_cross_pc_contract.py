"""BSA448: enforce portable quiet-desktop contract consistency.

Static review/CI regression only. These checks do NOT assert that any Windows
host has passed a real focus/visible-console test or was silently deployed.
"""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
CONTRACT = ROOT / "docs/BOSLA_PORTABLE_DEVELOPMENT_CONTRACT_v9.md"
POLICY = ROOT / "docs/bosla_portable_development_policy_v9.json"
PIN = ROOT / "docs/bosla_portable_contract_pin_v9.json"
MASTER_PIN = ROOT / "docs/universal_master_source_pin.json"
AGENTS = ROOT / "AGENTS.md"
MASTER_ID = "17g84vOa3B0GNRgle294BzpR8HQfe48ev"
MASTER_SHA = "5fcf942631a34b466e7f00e0e8b0a9d5fc8702d9d40decc2bb75eba83b54d4fa"


class HeadlessCrossPcContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.contract = CONTRACT.read_text(encoding="utf-8")
        cls.policy = json.loads(POLICY.read_bytes())
        cls.pin = json.loads(PIN.read_bytes())
        cls.master_pin = json.loads(MASTER_PIN.read_bytes())
        cls.agents = AGENTS.read_text(encoding="utf-8")

    def test_exact_global_master_source_identity_is_pinned(self):
        self.assertEqual(self.master_pin["sourceFileId"], MASTER_ID)
        self.assertEqual(self.master_pin["verifiedSourceSha256"], MASTER_SHA)
        self.assertEqual(self.policy["masterSourceFileId"], MASTER_ID)
        self.assertEqual(self.policy["masterSha256"], MASTER_SHA)
        self.assertEqual(self.pin["masterFileId"], MASTER_ID)

    def test_sha_pins_match_all_local_contract_bytes(self):
        for relative in (
            "docs/BOSLA_PORTABLE_DEVELOPMENT_CONTRACT_v9.md",
            "docs/bosla_portable_development_policy_v9.json",
        ):
            with self.subTest(relative=relative):
                actual = sha256((ROOT / relative).read_bytes()).hexdigest()
                self.assertEqual(self.pin["fileSha256"][relative], actual)

    def test_every_authorized_pc_not_only_dell(self):
        self.assertIn("## 7. Binding cross-PC headless", self.contract)
        section = self.contract.split("## 7. Binding cross-PC headless", 1)[1]
        self.assertIn("Every authorized PC", section)
        for name in ("Dell-115", "Yoga 6", "HP", "Zenbook"):
            self.assertIn(name, section)
        self.assertEqual(self.policy["developmentHostPolicy"],
                         "any-local-authorized-host")
        self.assertEqual(self.pin["hostRestriction"], "none")

    def test_background_default_is_explicitly_required(self):
        self.assertIs(self.policy["headlessBackgroundDevelopmentRequired"], True)
        self.assertIs(self.policy["visibleConsoleLaunchAllowedByDefault"], False)
        self.assertIs(self.policy["backgroundChildProcessConsoleSuppressionRequired"], True)
        self.assertIn("pythonw.exe", self.contract)
        self.assertIn("CREATE_NO_WINDOW", self.contract)
        self.assertIn("PowerShell", self.contract)
        self.assertIn("Conda", self.contract)

    def test_runtime_logs_and_errors_are_not_discarded(self):
        self.assertIs(self.policy["backgroundExecutionLogsAndExitReceiptsRequired"], True)
        for term in ("stdout/stderr", "exit", "timeout", "checkpoint", "singleflight"):
            self.assertIn(term, self.contract.lower())

    def test_foreground_browser_requires_separate_permission(self):
        self.assertIs(self.policy["foregroundUiMutationRequiresScopedUserConsent"], True)
        section = self.contract.split("## 7. Binding cross-PC headless", 1)[1]
        self.assertIn("separately scoped approval", section)
        self.assertIn("user's browser profile", section)
        self.assertIn("BOSLA_INTERACTIVE_DESKTOP_LAUNCH_HELD", section)
        self.assertIn("not make Selenium headless", section)

    def test_headless_host_acceptance_requires_actual_desktop_proof(self):
        self.assertIs(self.policy["headlessHostAcceptanceRequiresRealDesktopTest"], True)
        self.assertIn("zero console popups and zero focus changes", self.contract)
        self.assertIn("Static checks are not proof of runtime enforcement", self.contract)
        self.assertIn("runtime-enforced", self.agents)
        self.assertIn("BSA448", self.agents.splitlines()[0])

    def test_never_implicitly_expand_privileges(self):
        self.assertIs(self.policy["codexAllowed"], False)
        self.assertIs(self.policy["publicCoursePublicationAuthorized"], False)
        self.assertIs(self.policy["academicAcceptanceRequiresSignedEvidence"], True)
        self.assertIs(self.policy["unattendedSchedulerAuthorized"], False)
        section = self.contract.split("## 7. Binding cross-PC headless", 1)[1]
        for scope in ("scheduler permissions", "student-publication",
                      "academic/HMAC", "approved, idle guarded deployment"):
            self.assertIn(scope, section)

    def test_agent_bootstrap_documents_noninteractive_execution(self):
        first = self.agents.splitlines()[0]
        self.assertIn("EVERY authorized BOSLA development PC", first)
        self.assertIn("zero popups/focus changes", first)
        self.assertIn("no visible console", first)
        self.assertIn("AGENTS.md", self.contract)


if __name__ == "__main__":
    unittest.main()
