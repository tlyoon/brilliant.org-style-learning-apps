"""BSA468 finite independent bootstrap native boundary adversarial tests."""
from pathlib import Path
import json
import tempfile
import unittest
from unittest.mock import patch
from subprocess import CompletedProcess

from scripts import bosla_bsa468_recovery_probe as source


def process(argv, stdout="", code=0):
    return CompletedProcess(argv, code, stdout, "")


class NativeFiniteBootstrapTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "source"
        self.root.mkdir()
        (self.root / ".git").mkdir()
        for directory in ("docs", "app_generator/runtime", "scripts", "tests"):
            (self.root / directory).mkdir(parents=True, exist_ok=True)
        (self.root / "docs/universal_master_source_pin.json").write_text(
            json.dumps({"verifiedSourceSha256": source.SOURCE_PIN}), encoding="utf8")
        for file in (
            "app_generator/runtime/bsa468_recovery_graph.py",
            "scripts/bosla_bsa468_recovery_probe.py",
            "tests/test_bsa468_recovery_graph.py",
            "tests/test_bsa468_recovery_probe.py",
        ):
            (self.root / file).write_text("reviewed source", encoding="utf8")
        self.journal = Path(self.temp.name) / "external-evidence"

    def native_read(self, argv, root, timeout=35):
        if argv[:2] == ["git", "rev-parse"]:
            return process(argv, "a" * 40 + "\n")
        if argv[:2] == ["git", "status"]:
            return process(argv, "")
        if "unittest" in argv:
            return process(argv, "")
        raise AssertionError("unreviewed native subprocess")

    def test_real_finite_source_path_does_not_import_controller_or_schedule(self):
        with patch.object(source, "read_command", side_effect=self.native_read) as cmd:
            result = source.one_pass(self.root, self.journal)
        self.assertTrue(result["localTestsPassed"])
        self.assertEqual(result["stage"], "PR_REVIEW")
        self.assertFalse(result["protectedReleaseVerified"])
        self.assertFalse(result["codexInvoked"])
        self.assertTrue(Path(result["receiptPath"]).is_file())
        self.assertEqual(cmd.call_count, 4)

    def test_duplicate_tick_reuses_content_addressed_receipt(self):
        with patch.object(source, "read_command", side_effect=self.native_read):
            first = source.one_pass(self.root, self.journal)
            second = source.one_pass(self.root, self.journal)
            third = source.one_pass(self.root, self.journal)
            fourth = source.one_pass(self.root, self.journal)
        self.assertNotEqual(first["receiptSha256"], second["receiptSha256"])
        self.assertNotEqual(second["receiptSha256"], third["receiptSha256"])
        self.assertEqual(third["receiptSha256"], fourth["receiptSha256"])
        self.assertEqual(third["status"], "ARCHITECTURAL_ESCALATION_NOT_ANOTHER_IDENTICAL_RETRY")
        self.assertEqual(len(list(self.journal.glob("*.json"))), 4)

    def test_tampered_prior_receipt_is_rejected_without_replay(self):
        with patch.object(source, "read_command", side_effect=self.native_read):
            source.one_pass(self.root, self.journal)
            last = next(self.journal.glob("current-*.json"))
            old = json.loads(last.read_text(encoding="utf8"))
            old["unchangedCycles"] = 50
            last.write_text(json.dumps(old), encoding="utf8")
            with self.assertRaisesRegex(source.RecoveryHold, "LAST_RECEIPT"):
                source.one_pass(self.root, self.journal)

    def test_no_approval_can_be_made_by_worker_request(self):
        ports = source.NativeSourcePorts(self.root)
        for _ in range(2):
            result = ports.step("PR_REVIEW")
            self.assertEqual(result["state"], "MISSING_PERMISSION")
        self.assertFalse(hasattr(ports, "merge"))
        self.assertFalse(hasattr(ports, "sign_academic"))

    def test_moved_source_contract_pin_blocks_bootstrap(self):
        (self.root / "docs/universal_master_source_pin.json").write_text(
            json.dumps({"verifiedSourceSha256": "f" * 64}), encoding="utf8")
        with patch.object(source, "read_command", side_effect=self.native_read):
            out = source.one_pass(self.root, self.journal)
        self.assertFalse(out["localTestsPassed"])
        self.assertEqual(out["stage"], "SOURCE")

    def test_dirty_clone_never_executes_qa(self):
        def dirty(argv, root, timeout=35):
            if argv[:2] == ["git", "status"]:
                return process(argv, " M scripts/runtime.py\n")
            if argv[:2] == ["git", "rev-parse"]:
                return process(argv, "a" * 40 + "\n")
            raise AssertionError("unclean source must not run tests")
        with patch.object(source, "read_command", side_effect=dirty):
            out = source.one_pass(self.root, self.journal)
        self.assertEqual(out["stage"], "SOURCE")
        self.assertFalse(out["localTestsPassed"])

    def test_failed_offline_qa_cannot_claim_integration(self):
        def failing(argv, root, timeout=35):
            if "unittest" in argv:
                return process(argv, "", code=1)
            return self.native_read(argv, root, timeout)
        with patch.object(source, "read_command", side_effect=failing):
            out = source.one_pass(self.root, self.journal)
        self.assertEqual(out["stage"], "INDEPENDENT_QA")
        self.assertFalse(out["localTestsPassed"])
        self.assertFalse(out["protectedReleaseVerified"])

    def test_preinstall_writes_outside_source_tree_only(self):
        with patch.object(source, "read_command", side_effect=self.native_read):
            with self.assertRaisesRegex(source.RecoveryHold, "STATE_CANNOT_MUTATE"):
                source.one_pass(self.root, self.root / ".state")

    def test_subprocess_policy_is_command_fixed_and_no_console(self):
        p = source.NativeSourcePorts(self.root)
        with self.assertRaisesRegex(source.RecoveryHold, "UNREGISTERED"):
            p.step("ARBITRARY_CMD")
        kwargs = source.no_console()
        self.assertNotIn("shell", kwargs)
        if source.os.name == "nt":
            self.assertTrue(kwargs["creationflags"] & source.subprocess.CREATE_NO_WINDOW)

    def test_wrong_qa_source_isolated_hold(self):
        (self.root / "tests/test_bsa468_recovery_graph.py").unlink()
        with patch.object(source, "read_command", side_effect=self.native_read):
            out = source.one_pass(self.root, self.journal)
        self.assertEqual(out["stage"], "INDEPENDENT_QA")
        self.assertFalse(out["localTestsPassed"])


if __name__ == "__main__":
    unittest.main()
