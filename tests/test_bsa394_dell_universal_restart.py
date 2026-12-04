"""BSA394: Dell-only universal contract, no-Codex safety, Zeno fault tests."""
from __future__ import annotations
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from scripts import bosla_dell115_session_gate as g

ROOT=Path(__file__).resolve().parents[1]


class DellOnlyUniversalContractTests(unittest.TestCase):
    def setUp(self):
        t=TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root=Path(t.name)
        (self.root/"docs").mkdir()
        (self.root/"config").mkdir()
        (self.root/"AGENTS.md").write_text(
            "- BSA394 mandatory docs/BOSLA_UNIVERSAL_DEVELOPMENT_CONTRACT_v8.md\n",
            encoding="utf8")
        for p in (g.CHECKPOINT,g.REGISTRY,g.LEDGER,g.NORMAL_RECOVERY):
            (self.root/p).write_text("test source\n",encoding="utf8")
        raw=b"versioned Bosla contract v8\n"
        (self.root/g.CONTRACT).write_bytes(raw)
        self.pin=json.loads((ROOT/g.PIN).read_text(encoding="utf-8-sig"))
        self.pin["sha256"]=sha256(raw).hexdigest()
        self.write_pin()
        self.config="\"[project]\" placeholder" # replaced in helper
        (self.root/"config/configure_project.toml").write_text(
            '[project]\nnative_gemini_review_host = "Dell-115"\n',
            encoding="utf8")

    def write_pin(self):
        (self.root/g.PIN).write_text(json.dumps(self.pin),encoding="utf8")

    def test_actual_repository_contract_and_pin_valid(self):
        result=g.verify_contract(ROOT)
        self.assertEqual(result["contractVersion"],"8.0")
        self.assertFalse(result["codexAllowed"])
        self.assertFalse(result["scheduledRestartAuthorized"])

    def test_signed_contract_fixture_valid(self):
        self.assertEqual(g.verify_contract(self.root)["contractSha256"],self.pin["sha256"])

    def test_contract_pin_survives_authentic_windows_crlf_checkout(self):
        original=(self.root/g.CONTRACT).read_bytes()
        self.assertIn(b"\n",original)
        crlf=original.replace(b"\n",b"\r\n")
        self.assertNotEqual(sha256(original).hexdigest(),sha256(crlf).hexdigest())
        (self.root/g.CONTRACT).write_bytes(crlf)
        receipt=g.verify_contract(self.root)
        self.assertEqual(receipt["contractSha256"],self.pin["sha256"])
        self.assertEqual(receipt["contractIdentityBasis"],"EOL_NORMALIZED_GIT_BLOB")
        self.assertNotEqual(receipt["contractCheckoutSha256"],self.pin["sha256"])

    def test_eol_equivalence_never_excuses_changed_contract_meaning(self):
        original=(self.root/g.CONTRACT).read_bytes()
        altered=original.replace(b"contract v8",b"contract hacked")
        (self.root/g.CONTRACT).write_bytes(altered.replace(b"\n",b"\r\n"))
        with self.assertRaisesRegex(g.ContractStop,"AMENDMENT_REQUIRES_REVIEWED_PIN"):
            g.verify_contract(self.root)

    def test_injected_unpaired_carriage_return_is_not_whitelisted(self):
        original=(self.root/g.CONTRACT).read_bytes()
        (self.root/g.CONTRACT).write_bytes(original.replace(b"Bosla",b"Bosla\r"))
        with self.assertRaisesRegex(g.ContractStop,"AMENDMENT_REQUIRES_REVIEWED_PIN"):
            g.verify_contract(self.root)

    def test_unpinned_contract_change_fails_closed(self):
        (self.root/g.CONTRACT).write_bytes(b"changed science authority\n")
        with self.assertRaisesRegex(g.ContractStop,"AMENDMENT_REQUIRES_REVIEWED_PIN"):
            g.verify_contract(self.root)

    def test_reviewed_digest_change_adopted_only_after_matching_pin(self):
        new=b"version 8.1 deliberately reviewed\n"
        (self.root/g.CONTRACT).write_bytes(new)
        with self.assertRaisesRegex(g.ContractStop,"AMENDMENT_REQUIRES_REVIEWED_PIN"):
            g.verify_contract(self.root)
        self.pin["sha256"]=sha256(new).hexdigest()
        self.write_pin()
        self.assertEqual(g.verify_contract(self.root)["contractSha256"],sha256(new).hexdigest())

    def test_codex_policy_forgery_rejected_even_with_valid_hash(self):
        self.pin["codexAllowed"]=True
        self.write_pin()
        with self.assertRaisesRegex(g.ContractStop,"UNTRUSTED_CONTRACT_POLICY"):
            g.verify_contract(self.root)

    def test_scheduler_policy_forgery_rejected(self):
        self.pin["scheduledRestartAuthorized"]=True
        self.write_pin()
        with self.assertRaisesRegex(g.ContractStop,"UNTRUSTED_CONTRACT_POLICY"):
            g.verify_contract(self.root)

    def test_wrong_host_never_falls_back_to_another_pc(self):
        for host in ("YOGA6","HP","ZENBOOK","MY-LAPTOP"):
            with self.subTest(host=host),patch.object(g.socket,"gethostname",return_value=host):
                with self.assertRaisesRegex(g.ContractStop,"WRONG_HOST_NO_PC_FALLBACK"):
                    g.require_dell_host(self.root,env={"COMPUTERNAME":host},os_name="nt")

    def test_spoofed_computername_not_enough_for_host(self):
        with patch.object(g.socket,"gethostname",return_value="Yoga6"):
            with self.assertRaisesRegex(g.ContractStop,"WRONG_HOST_NO_PC_FALLBACK"):
                g.require_dell_host(self.root,env={"COMPUTERNAME":"DELL-115"},os_name="nt")

    def test_non_windows_runtime_refused(self):
        with patch.object(g.socket,"gethostname",return_value="Dell-115"):
            with self.assertRaisesRegex(g.ContractStop,"WRONG_HOST_NO_PC_FALLBACK"):
                g.require_dell_host(self.root,env={"COMPUTERNAME":"DELL-115"},os_name="posix")

    def test_other_local_checkout_even_on_dell_refused(self):
        with patch.object(g.socket,"gethostname",return_value="Dell-115"):
            with self.assertRaisesRegex(g.ContractStop,"LOCAL_DELL_REPOSITORY_REQUIRED"):
                g.require_dell_host(self.root,env={"COMPUTERNAME":"DELL-115"},
                                    os_name="nt",home=self.root)

    def test_three_identical_no_gain_cycles_trigger_architecture_switch(self):
        rows=[{"lastHead":"a"*40,"academicCountConfirmedOnDell":86,
               "lastFinishedAt":str(i)} for i in (1,2,3)]
        out=g.assess_no_gain_cycles(rows)
        self.assertEqual(out["consecutiveNoGain"],3)
        self.assertIn("STALLED_SCIENTIFIC_FRONTIER",out["state"])
        self.assertFalse(out["scientificAcceptanceAdvanced"])
        self.assertIn("ADMISSION_WIRING",out["recommendedRoute"])

    def test_signed_progress_resets_no_gain_history(self):
        rows=[{"lastHead":"a"*40,"academicCountConfirmedOnDell":86,
               "lastFinishedAt":str(i)} for i in (1,2,3)]
        rows.append({"lastHead":"a"*40,"academicCountConfirmedOnDell":88,
                     "lastFinishedAt":"4"})
        out=g.assess_no_gain_cycles(rows)
        self.assertEqual(out["consecutiveNoGain"],1)
        self.assertEqual(out["academicCount"],88)

    def test_new_head_resets_identical_no_gain_status(self):
        rows=[{"lastHead":"a"*40,"academicCountConfirmedOnDell":86,
               "lastFinishedAt":str(i)} for i in (1,2,3)]
        rows.append({"lastHead":"b"*40,"academicCountConfirmedOnDell":86,
                     "lastFinishedAt":"4"})
        self.assertEqual(g.assess_no_gain_cycles(rows)["consecutiveNoGain"],1)

    def test_not_enough_stale_cycles_never_claims_science_pass(self):
        rows=[{"lastHead":"a"*40,"academicCountConfirmedOnDell":86,
               "lastFinishedAt":"1"}]
        self.assertEqual(g.assess_no_gain_cycles(rows)["state"],
                         "BSA394_NO_GAIN_UNDER_THRESHOLD")

    def fake_git(self,*args,**kwargs):
        if args and isinstance(args[0],Path):
            args=args[1:]
        values={
            ("remote","get-url","origin"):g._REMOTE,
            ("branch","--show-current"):g.DEV_BRANCH,
            ("status","--porcelain"):"",
            ("rev-parse","HEAD"):"a"*40,
        }
        if args==("fetch","--no-tags","origin","main"):
            return ""
        if args==("rev-parse","FETCH_HEAD"):
            return "b"*40
        if args[:2]==("ls-remote","origin"):
            target=args[2]
            name=target.removeprefix("refs/heads/")
            return ("a"*40 if name==g.DEV_BRANCH else "b"*40)+"\t"+target
        return values[args]

    def mocked_preflight(self, *, config_host="Dell-115"):
        (self.root/"config/configure_project.toml").write_text(
            '[project]\nnative_gemini_review_host = "'+config_host+'"\n',
            encoding="utf8")
        with patch.object(g,"require_dell_host"),patch.object(g,"verify_contract",
                return_value={"status":"verified","contractVersion":"8.0"}),\
             patch.object(g,"_git",side_effect=self.fake_git),\
             patch.object(g,"_read_state",return_value={"academicCountConfirmedOnDell":86,
                         "lastSignedHead":"a"*40}),\
             patch.object(g,"_read_progress_history",return_value={"state":"test","consecutiveNoGain":0}),\
             patch.object(g,"_main_contains_development",return_value=False):
            return g.preflight(self.root)

    def test_preflight_finds_unintegrated_authoritative_main(self):
        result=self.mocked_preflight()
        self.assertTrue(result["mainIntegrationRequired"])
        self.assertEqual(result["mainHead"],"b"*40)
        self.assertEqual(result["developmentHead"],"a"*40)
        self.assertFalse(result["automaticSchedulingEnabled"])
        self.assertTrue(result["noCrossPC"])

    def test_real_merge_ancestry_verifier_requires_actual_commit_reachability(self):
        with patch.object(g.subprocess,"run",return_value=type("GitResult",(),{"returncode":0})()):
            self.assertTrue(g._main_contains_development(self.root,"b"*40,"a"*40))
        with patch.object(g.subprocess,"run",return_value=type("GitResult",(),{"returncode":1})()):
            self.assertFalse(g._main_contains_development(self.root,"b"*40,"a"*40))
        with patch.object(g.subprocess,"run",return_value=type("GitResult",(),{"returncode":128})()):
            with self.assertRaisesRegex(g.ContractStop,"ANCESTRY_UNVERIFIED"):
                g._main_contains_development(self.root,"b"*40,"a"*40)

    def test_legacy_yoga6_native_review_config_denied(self):
        with self.assertRaisesRegex(g.ContractStop,"LEGACY_OTHER_PC_PROVIDER_HOST"):
            self.mocked_preflight(config_host="YOGA6")

    def test_remote_branch_changed_refuses_unsafe_development(self):
        def changed(*args,**kwargs):
            raw=args[1:] if args and isinstance(args[0],Path) else args
            if raw[:3]==("ls-remote","origin","refs/heads/"+g.DEV_BRANCH):
                return "f"*40+"\trefs/heads/"+g.DEV_BRANCH
            return self.fake_git(*args,**kwargs)
        with patch.object(g,"require_dell_host"),patch.object(g,"verify_contract",
                return_value={}),patch.object(g,"_git",side_effect=changed),\
             patch.object(g,"_read_state",return_value={}),\
             patch.object(g,"_read_progress_history",return_value={"state":"new"}),\
             patch.object(g,"_main_contains_development",return_value=False):
            with self.assertRaisesRegex(g.ContractStop,"UNFETCHED_REMOTE_ADVANCEMENT"):
                g.preflight(self.root)

    def test_runner_normal_entry_has_both_gate_and_real_admission(self):
        source=(ROOT/"scripts/bosla_dell115_recovery_runner.py").read_text(encoding="utf8")
        self.assertIn("gate=preflight()",source)
        self.assertIn("BSA394_ZENO_RETRY_QUARANTINED",source)
        self.assertIn("admission=_admit_explicitly()",source)
        self.assertIn('return owner.main(["--once"])',source)
        self.assertLess(source.index("gate=preflight()"),
                        source.index("archive = None"))

    def test_previous_git_head_stall_does_not_quarantine_fresh_verified_head(self):
        source=(ROOT/"scripts/bosla_dell115_recovery_runner.py").read_text(encoding="utf8")
        self.assertIn('no_gain.get("verifiedHead") == gate["developmentHead"]',source)
        # The existing Zeno detector must keep old historical evidence;
        # only runner dispatch is gated by that head's applicability.
        stale=[{"lastHead":"a"*40,"academicCountConfirmedOnDell":86,
                "lastFinishedAt":str(i)} for i in (1,2,3)]
        result=g.assess_no_gain_cycles(stale)
        self.assertEqual(result["verifiedHead"],"a"*40)
        self.assertNotEqual(result["verifiedHead"],"b"*40)

    def test_old_bsa384_reviewed_patch_survives_exact_windows_crlf_twin(self):
        from scripts import bosla_dell115_autorepair as repair
        raw=(ROOT/repair._TARGET).read_bytes()
        normalized=repair._normalized_source_checkout(raw)
        source=normalized.decode("utf8")
        self.assertEqual(source.count(repair._AFTER),1)
        unpatched=source.replace(repair._AFTER,repair._BEFORE,1).encode("utf8")
        self.assertEqual(sha256(unpatched).hexdigest(),repair._BASE_CONTROLLER_SHA)
        eol_twin=unpatched.replace(b"\n",b"\r\n")
        self.assertNotEqual(sha256(eol_twin).hexdigest(),repair._BASE_CONTROLLER_SHA)
        approved=repair.approved_code_patch(eol_twin)
        self.assertEqual(approved,normalized)
        with self.assertRaisesRegex(repair.RepairStop,"SOURCE_SHA_CHANGED"):
            repair.approved_code_patch(eol_twin+b"\r\n# forged")
        with self.assertRaisesRegex(repair.RepairStop,"SOURCE_SHA_CHANGED"):
            repair.approved_code_patch(unpatched.replace(b"Bosla",b"Bosla\r"))

    def test_retired_installer_cannot_recreate_scheduled_task(self):
        source=(ROOT/"scripts/install_bosla_dell115_no_codex.ps1").read_text(encoding="utf8")
        self.assertIn("DEVELOPMENT_SUSPENDED_BY_USER_20261204.json",source)
        self.assertIn("BSA394_UNATTENDED_SCHEDULER_RESTART_NOT_REAUTHORIZED",source)
        self.assertLess(source.index("BSA394_UNATTENDED_SCHEDULER_RESTART_NOT_REAUTHORIZED"),
                        source.index("Register-ScheduledTask"))

    def test_old_v19_v22_repairs_discoverable_in_registry(self):
        records=json.loads((ROOT/g.REGISTRY).read_text(encoding="utf8"))["incidents"]
        for incident in ("BSA-20261204-392","BSA-20261204-393"):
            matches=[r for r in records if r["id"]==incident]
            self.assertEqual(len(matches),1)
            self.assertIn("runtimePath",matches[0]["automaticRemedy"])
            self.assertTrue(matches[0]["regressions"])

    def test_previous_suspended_automatic_restart_remains_blocked(self):
        policy=json.loads((ROOT/g.PIN).read_text(encoding="utf-8-sig"))
        self.assertFalse(policy["scheduledRestartAuthorized"])
        self.assertNotIn("codex",g._REMOTE)


if __name__=="__main__":
    unittest.main()
