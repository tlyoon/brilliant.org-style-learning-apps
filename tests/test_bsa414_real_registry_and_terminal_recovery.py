"""BSA414: historical 500kB registry and crash-committed frontier regression."""
from __future__ import annotations

import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from datetime import datetime, timezone

from scripts import bosla_portable_development_governor as g
from scripts import bosla_bsa400_continuation_supervisor as s

ROOT = Path(__file__).resolve().parents[1]
HEAD = "a" * 40
OWNER = "b" * 40


class RealRegistryHistoricalRepair(TestCase):
    def test_actual_ever_growing_historical_registry_is_readable_in_normal_path(self):
        # PR259's actual postmerge run failed here. No stub and no tiny JSON.
        real = ROOT / "docs/recurrence_registry.json"
        self.assertGreater(real.stat().st_size, 500_000)
        result = g.lookup_registered_repair(ROOT, "BSA-20261206-413")
        self.assertEqual(result["classification"], "KNOWN")
        self.assertEqual(result["matched"][0]["handler"],
                         "app_generator/runtime/v3_autonomous_development_stall_recovery.py")
        self.assertFalse(result["recovered"])
        self.assertFalse(result["matched"][0]["executionAuthorized"])

    def test_old_500kb_failure_reproduced_with_valid_large_registry(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "docs").mkdir()
            (root / "scripts").mkdir()
            (root / "scripts" / "reviewed_handler.py").write_text("# safe", encoding="utf8")
            data = {"schemaVersion": 1, "incidents": [{
                "id": "BSA-TEST-REPAIR", "class": "REPAIR",
                "automaticRemedy": {"runtimePath": "scripts/reviewed_handler.py"},
                "padding": "x" * 620_000}]}
            (root / "docs/recurrence_registry.json").write_text(json.dumps(data), encoding="utf8")
            got = g.lookup_registered_repair(root, "REPAIR")
            self.assertEqual(got["classification"], "KNOWN")
            self.assertEqual(len(got["matched"]), 1)
            with self.assertRaisesRegex(g.GateStop, "MISSING_UNSAFE_OR_OVERSIZED_FILE"):
                g._load_json(root, "docs/recurrence_registry.json")

    def test_registry_bound_and_path_escape_fail_closed(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "docs").mkdir()
            p = root / "docs/recurrence_registry.json"
            p.write_bytes(b"x" * 4_000_001)
            with self.assertRaisesRegex(g.GateStop, "MISSING_UNSAFE_OR_OVERSIZED_FILE"):
                g.lookup_registered_repair(root, "REPAIR")
            p.write_text(json.dumps({"schemaVersion": 1, "incidents": [{
                "id": "x", "class": "REPAIR",
                "automaticRemedy": {"runtimePath": "scripts/../../outside.py"}}]}))
            with self.assertRaisesRegex(g.GateStop, "REGISTERED_HANDLER_MISSING"):
                g.lookup_registered_repair(root, "REPAIR")


class CheckpointCrashAndRealDispatch(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.state = Path(tmp.name) / "state"
        self.root = Path(tmp.name) / "repo"
        self.root.mkdir()
        (self.root / "docs").mkdir()
        # Copy the *full real* 1MB history and a real handler into the
        # disposable normal-path fixture. No patched registry lookup.
        (self.root / "docs/recurrence_registry.json").write_bytes(
            (ROOT / "docs/recurrence_registry.json").read_bytes())
        handler = Path("app_generator/runtime/v3_autonomous_development_stall_recovery.py")
        (self.root / handler).parent.mkdir(parents=True, exist_ok=True)
        (self.root / handler).write_bytes((ROOT / handler).read_bytes())
        (self.root / s.AUTHORIZATION).write_text(json.dumps({
            "schemaVersion": 1, "taskName": s.TASK_NAME,
            "ownerReauthorizationDate": "2026-12-04",
            "scope": "bounded-deterministic-continuation-only",
            "schedulerAuthorizedForThisOneTask": True,
            "codexAllowed": False, "newAIProviderCallsAllowed": False,
            "publicCoursePublicationAuthorized": False,
            "automaticNovelCodeAuthorAvailable": False,
            "leaseMaximumHours": 24,
        }))
        self.now = datetime(2026, 12, 6, 13, 48, tzinfo=timezone.utc)

    def test_terminal_hold_replaces_active_without_destroying_highwater(self):
        self.state.mkdir()
        (self.state / "last-completed.json").write_text(json.dumps({
            "status": "BSA413_UNRESOLVED_CREATIVE_WORKER_ABSENT",
            "scientificAccepted": 105, "noScienceGainCycles": 8,
            "currentMainSha": HEAD, "nextVerifiedUnsignedTask": {"taskId": "c"*64},
        }))
        (self.state / "last.json").write_text(json.dumps({
            "status": "BSA400_GUARDED_CYCLE_ACTIVE",
            "scientificAccepted": 105,
        }))
        result = s._record_terminal_hold(self.state, {
            "status": "BSA400_EXECUTION_HELD_NO_SCIENCE_CLAIM",
            "errorCode": "BSA396_MISSING_UNSAFE_OR_OVERSIZED_FILE",
        })
        self.assertEqual(result["scientificAccepted"], 105)
        self.assertEqual(result["noScienceGainCycles"], 8)
        self.assertFalse(result["nextCreativeCodeWorkerStarted"])
        last = json.loads((self.state / "last.json").read_text())
        self.assertEqual(last["status"], "BSA400_EXECUTION_HELD_NO_SCIENCE_CLAIM")
        self.assertEqual(last["errorCode"], "BSA396_MISSING_UNSAFE_OR_OVERSIZED_FILE")
        self.assertIn("completedUtc", last)
        stable = json.loads((self.state / "last-completed.json").read_text())
        self.assertEqual(stable["scientificAccepted"], 105)
        self.assertNotEqual(stable["status"], last["status"])

    def test_real_registry_lookup_in_real_controller_entrypoint(self):
        # Original science is mocked only because this fixture has no private
        # HMAC owner; the real historical registry lookup is NOT mocked.
        self.state.mkdir()
        (self.state / "last-completed.json").write_text(json.dumps({
            "scientificAccepted": 105, "noScienceGainCycles": 5,
        }))
        (self.state / "last.json").write_text(json.dumps({
            "status": "BSA400_GUARDED_CYCLE_ACTIVE",
            "scientificAccepted": 89,
        }))
        check = lambda root, script: {"passed": True, "exitCode": 0}
        proof = {"status": "BSA400_ORIGINAL_SERWAY_SIGNED_SCIENCE_REVERIFIED",
                 "academicProofHead": OWNER, "independentlyAccepted": 105}
        with patch.object(s.governor, "validate_project_policy",
                          return_value={"codexAllowed": False}), \
             patch.object(s, "_live_lease", return_value={"validUntilUtc": "future"}), \
             patch.object(s.governor, "git_reconcile",
                          return_value={"localSha": HEAD, "mainSha": HEAD, "branch": ""}), \
             patch.object(s, "_reverify_science", return_value=proof), \
             patch.object(s, "_run_safe_check", side_effect=check), \
             patch.object(s.governor, "audit_open_prs", return_value=[]), \
             patch.object(s, "independently_reopen_latest_signed_stage",
                          return_value={"verifiedCount": 105,
                                        "sourceHead": OWNER, "stage": {}}), \
             patch.object(s, "select_original_serway_unsigned_tasks",
                          return_value={"signedAcademicCount": 105,
                                        "sourceSha256": s.SOURCE_SHA,
                                        "firstEligible": [{"taskId": "d"*64}]}) as select:
            out = s.run_once(root=self.root, private=Path("unused"),
                             lease=Path("unused"), state_dir=self.state,
                             now=self.now)
        self.assertEqual(out["status"], "BSA413_UNRESOLVED_CREATIVE_WORKER_ABSENT")
        self.assertEqual(out["noScienceGainCycles"], 6)
        self.assertTrue(out["autonomousDevelopmentRecovery"]["architecturalEscalationRequired"])
        self.assertEqual(out["nextVerifiedUnsignedTask"]["taskId"], "d"*64)
        select.assert_called_once()
        self.assertEqual(json.loads((self.state/"last-completed.json").read_text())
                         ["scientificAccepted"], 105)
        self.assertNotIn("BSA400_GUARDED_CYCLE_ACTIVE",
                         (self.state/"last.json").read_text())

    def test_signed_task_cache_poisoning_not_used_as_authorization(self):
        # Same count/head fingerprint cannot authorize stale/forged task ID.
        self.state.mkdir()
        (self.state / "last-completed.json").write_text(json.dumps({
            "scientificAccepted": 105,
            "nextVerifiedUnsignedTask": {"taskId": "f" * 64},
            "workFingerprint": s.stall._token(105, HEAD),
        }))
        check=lambda root, script: {"passed": True}
        with patch.object(s.governor,"validate_project_policy",
                          return_value={"codexAllowed":False}), \
             patch.object(s,"_live_lease",return_value={"validUntilUtc":"future"}), \
             patch.object(s.governor,"git_reconcile",
                          return_value={"localSha":HEAD,"mainSha":HEAD,"branch":""}), \
             patch.object(s,"_reverify_science",
                          return_value={"academicProofHead":OWNER,
                                        "independentlyAccepted":105}), \
             patch.object(s,"_run_safe_check",side_effect=check), \
             patch.object(s.governor,"audit_open_prs",return_value=[]), \
             patch.object(s.governor,"lookup_registered_repair",
                          return_value={"matched":[{
                              "handler":"app_generator/runtime/v3_autonomous_development_stall_recovery.py"}]}), \
             patch.object(s,"independently_reopen_latest_signed_stage",
                          return_value={"verifiedCount":105,"sourceHead":OWNER,"stage":{}}), \
             patch.object(s,"select_original_serway_unsigned_tasks",
                          return_value={"signedAcademicCount":105,
                                        "sourceSha256":s.SOURCE_SHA,
                                        "firstEligible":[{"taskId":"e"*64}]}):
            out=s.run_once(root=self.root,state_dir=self.state,
                           private=Path("unused"),lease=Path("unused"),now=self.now)
        self.assertEqual(out["nextVerifiedUnsignedTask"]["taskId"],"e"*64)
        self.assertNotEqual(out["nextVerifiedUnsignedTask"]["taskId"],"f"*64)


if __name__ == "__main__":
    import unittest
    unittest.main()
