"""BSA483 hostile source/permission/physical host regressions; no Codex calls."""
from __future__ import annotations
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
from tempfile import TemporaryDirectory

from scripts import bosla_bsa483_engineering_role_gate as role

ROOT = Path(__file__).resolve().parents[1]


class BSA483EngineeringRoleTests(TestCase):
    def live(self):
        return {
            "contractVerificationMode": role.MASTER_STATUS,
            "remoteFreshnessVerifiedThisCycle": True,
        }

    def quiet(self):
        return {
            "physicalOccupiedDesktopTestPassed": True,
            "consolePopupObserved": False,
            "focusChanged": False,
            "sameExecutableHeadVerified": True,
            "nestedChildProcessNoConsoleVerified": True,
            "independentWitnessVerified": True,
        }

    def model(self):
        return {
            "realCodexModelAvailabilityVerified": True,
            "modelName": role.EXPECTED_MODEL,
            "modelAccessCurrent": True,
        }

    def workers(self):
        return {
            "verifiedAtUtc": "2026-12-15T00:00:00Z",
            "activeCodeWorkerCount": 0,
            "otherUncertainSends": False,
        }

    def trial(self, **kw):
        args = dict(root=ROOT, master=self.live(),
                    quiet_host=self.quiet(), model_access=self.model(),
                    verified_worker_inventory=self.workers(),
                    now=datetime(2026,12,15,3,0,tzinfo=timezone.utc))
        args.update(kw)
        return role.evaluate(**args)

    def test_l2_still_denied_even_when_l3_owner_scoped(self):
        out = role.verified_source_scope(ROOT)
        self.assertFalse(out["l2CodexAllowed"])
        self.assertTrue(out["l3SourceDevelopmentAuthorized"])
        self.assertFalse(out["protectedMergeAuthorized"])
        self.assertFalse(out["academicAdmissionAuthorized"])

    def test_missing_physical_quiet_host_proof_still_holds(self):
        result = self.trial(quiet_host=None)
        self.assertEqual(result["reason"],
                         "BSA483_REAL_QUIET_HOST_ACCEPTANCE_REQUIRED")
        self.assertFalse(result["codexInvoked"])

    def test_model_menu_entry_does_not_count_as_live_access(self):
        out = self.trial(model_access={"modelName": role.EXPECTED_MODEL})
        self.assertEqual(out["reason"],
                         "BSA483_REAL_CODEX_MODEL_AVAILABILITY_REQUIRED")

    def test_expired_offline_master_cannot_authorize_call(self):
        out = self.trial(master={"contractVerificationMode":
                                 "OFFLINE_PINNED_MASTER_READ_ONLY_NOT_REMOTE_FRESH"})
        self.assertEqual(out["reason"],
                         "BSA483_FRESH_AUTHENTICATED_LIVE_MASTER_REQUIRED")

    def test_existing_or_uncertain_worker_blocks_duplicate_send(self):
        for active, uncertain in ((1,False),(0,True)):
            workers=self.workers()
            workers["activeCodeWorkerCount"]=active
            workers["otherUncertainSends"]=uncertain
            self.assertEqual(self.trial(verified_worker_inventory=workers)["reason"],
                             "BSA483_GLOBAL_WORKER_AND_SEND_RECONCILIATION_REQUIRED")

    def test_eligible_mock_does_not_actually_launch_or_merge(self):
        result = self.trial()
        self.assertEqual(result["status"],
                         "BSA483_SCOPED_L3_EVIDENCE_READY_FOR_BSA465_CLAIM")
        self.assertTrue(result["claimRequired"])
        self.assertFalse(result["codexInvoked"])
        self.assertFalse(result["codeWorkerStarted"])
        self.assertFalse(result["protectedMergeAuthorized"])

    def test_tampered_owner_pin_fails_closed(self):
        with TemporaryDirectory() as tmp:
            base = Path(tmp)
            for rel in (role.ROLE, role.ROLE_PIN, role.PROJECT, role.CODEX):
                dst=base / rel
                dst.parent.mkdir(parents=True,exist_ok=True)
                dst.write_bytes((ROOT/rel).read_bytes())
            source=base/role.ROLE
            source.write_text(source.read_text(encoding="utf8")+"\n",
                              encoding="utf8")
            with patch.object(role.governor, "validate_project_policy",
                              return_value={"codexAllowed": False}):
                with self.assertRaisesRegex(role.EngineeringRoleHold,
                                            "SCOPE_OR_PIN"):
                    role.verified_source_scope(base)

    def test_l1_source_role_never_loads_bsa400(self):
        content = (ROOT/"scripts"/"bosla_bsa483_engineering_role_gate.py"
                  ).read_text(encoding="utf8")
        self.assertNotIn("import bosla_bsa400_continuation_supervisor", content)

    def test_new_role_not_a_relabelled_bsa400_controller(self):
        from app_generator.runtime import bsa465_conditional_codex_invocation as selector
        project=json.loads((ROOT/role.PROJECT).read_text(encoding="utf8"))
        owner=json.loads((ROOT/role.ROLE).read_text(encoding="utf8"))
        self.assertTrue(selector.separately_authorized_independent_l3(
            ROOT, project, owner))
        self.assertFalse(selector.separately_authorized_independent_l3(
            ROOT, {"codexAllowed": False}, {"codexAllowed": False}))
        forged=dict(owner)
        forged["protectedCoreMergeAuthorizedByThisRecord"]=True
        self.assertFalse(selector.separately_authorized_independent_l3(
            ROOT, project, forged))


if __name__ == "__main__":
    import unittest
    unittest.main()
