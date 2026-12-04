"""BSA398: platform-neutral, single-original-source V36 owner authority."""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import time
import unittest
from unittest.mock import patch

from scripts import bosla_portable_sourcefree_v36 as v36
from scripts import run_v3_yoga6_recovery_worker as worker


HEAD="a"*40
MASTER_SHA="b"*64
BRANCH="feature/bsa398-review"
REV="2026-12-04T06:47:37Z"


class PortableOriginalSourcefreeV36(unittest.TestCase):
    def setUp(self):
        holder=TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.base=Path(holder.name)
        self.repo=self.base/"repo"
        self.repo.mkdir()
        self.master=self.base/"master.md"
        self.master.write_text("# real master would be verified before this unit test",
                               encoding="utf8")
        self.source=self.base/"source.pdf"
        self.source.write_bytes(b"mock no private source")
        self.candidate=self.base/"candidate.json"
        self.candidate.write_bytes(b"{}")
        self.private=self.base/"private"
        self.private.mkdir()
        self.git={"localSha":HEAD,"branch":BRANCH,"mainSha":"c"*40}
        self.policy={"hostRestricted":False,"codexAllowed":False,
                     "host":"UNKNOWN-AUTHORIZED-PC"}

    def _claim(self):
        with patch.object(v36,"_trusted_private",return_value=self.private),\
             patch.object(v36,"_hash_file",side_effect=[
                 v36._SOURCE_SHA,v36._CANDIDATE_SHA,
             ]),\
             patch.object(v36.g,"_load_json",return_value={
                 "sourcePdf":str(self.source.resolve()),
                 "sourceSha256":v36._SOURCE_SHA,
             }):
            return v36.construct_grant(
                root=self.repo,private=self.private,master=self.master,
                live_sha=MASTER_SHA,live_revision=REV,
                source=self.source,candidate=self.candidate,git=self.git)

    def _verify(self,raw,environ=None,host="UNKNOWN-AUTHORIZED-PC"):
        env={
            v36._ENV_GRANT:raw,
            v36._ENV_GRANT_SHA:sha256(raw.encode("utf8")).hexdigest(),
        }
        if environ:
            env.update(environ)
        with patch.object(v36,"_trusted_private",return_value=self.private),\
             patch.object(v36,"_hash_file",side_effect=[
                 v36._SOURCE_SHA,v36._CANDIDATE_SHA,
             ]),\
             patch.object(v36.g,"validate_project_policy",
                          return_value={**self.policy,"host":host}),\
             patch.object(v36.g,"validate_master"),\
             patch.object(v36.g,"git_reconcile",return_value=self.git),\
             patch.object(v36,"exact_hosted_ci"),\
             patch.object(v36.g,"_load_json",return_value={
                 "sourceSha256":v36._SOURCE_SHA,
                 "sourcePdf":str(self.source.resolve()),
             }):
            return v36.verify_grant(self.repo,env)

    def test_valid_portable_grant_is_not_machine_bound(self):
        raw=self._claim()
        for host in ("Dell-115","hp","Yoga6","UNLISTED-LAPTOP"):
            with self.subTest(host=host):
                result=self._verify(raw,host=host)
                self.assertEqual(result["status"],
                    "BSA398_PORTABLE_ORIGINAL_SOURCEFREE_WORKER_AUTHORIZED")
                self.assertFalse(result["hostRestricted"])
                self.assertTrue(result["noProviderCalls"])

    def test_wrong_or_missing_grant_hash_fails_before_source(self):
        raw=self._claim()
        for replacement in ("1"*64,"",None):
            with self.subTest(digest=replacement),self.assertRaisesRegex(
                 v36.g.GateStop,"GRANT_NOT_AUTHENTICATED"):
                self._verify(raw,environ={v36._ENV_GRANT_SHA:replacement or ""})

    def test_expired_future_or_forged_provider_claims_cannot_authorize(self):
        raw=self._claim()
        base=json.loads(raw)
        for field,value,marker in [
            ("issuedUnixSeconds",base["issuedUnixSeconds"]-3600,"EXPIRED_OR_FUTURE"),
            ("issuedUnixSeconds",base["issuedUnixSeconds"]+3600,"EXPIRED_OR_FUTURE"),
            ("providerCallsAllowed",True,"OWNER_GRANT_INVARIANTS"),
            ("publicReleaseAllowed",True,"OWNER_GRANT_INVARIANTS"),
            ("codexAllowed",True,"OWNER_GRANT_INVARIANTS"),
            ("schemaVersion",2,"OWNER_GRANT_INVARIANTS"),
        ]:
            forged=json.dumps({**base,field:value},sort_keys=True)
            with self.subTest(field=field,value=value),self.assertRaisesRegex(
                    v36.g.GateStop,marker):
                self._verify(forged)

    def test_wrong_repo_or_code_head_refused(self):
        raw=self._claim()
        changed=json.loads(raw)
        changed["repo"]=str(self.base/"wrong-repo")
        with self.assertRaisesRegex(v36.g.GateStop,"WRONG_REPOSITORY_CHECKOUT"):
            self._verify(json.dumps(changed))
        with patch.object(v36,"_trusted_private",return_value=self.private),\
             patch.object(v36,"_hash_file",side_effect=[
                 v36._SOURCE_SHA,v36._CANDIDATE_SHA,
             ]),\
             patch.object(v36.g,"validate_project_policy",return_value=self.policy),\
             patch.object(v36.g,"validate_master"),\
             patch.object(v36.g,"git_reconcile",return_value={
                 **self.git,"localSha":"d"*40,
             }):
            with self.assertRaisesRegex(v36.g.GateStop,"EXACT_SOURCEFREE_GIT_HEAD_CHANGED"):
                v36.verify_grant(self.repo,{
                    v36._ENV_GRANT:raw,
                    v36._ENV_GRANT_SHA:sha256(raw.encode()).hexdigest(),
                })

    def test_selected_textbook_binding_hash_unchanged(self):
        with patch.object(v36,"_trusted_private",return_value=self.private),\
             patch.object(v36,"_hash_file",side_effect=[
                 "0"*64,v36._CANDIDATE_SHA,
             ]):
            with self.assertRaisesRegex(v36.g.GateStop,"SELECTED_ORIGINAL_SOURCE_SHA_CHANGED"):
                v36.construct_grant(
                    root=self.repo,private=self.private,master=self.master,
                    live_sha=MASTER_SHA,live_revision=REV,
                    source=self.source,candidate=self.candidate,git=self.git)
        with patch.object(v36,"_trusted_private",return_value=self.private),\
             patch.object(v36,"_hash_file",side_effect=[
                 v36._SOURCE_SHA,v36._CANDIDATE_SHA,
             ]),patch.object(v36.g,"_load_json",return_value={
                "sourceSha256":"bad", "sourcePdf":str(self.source)
             }):
            with self.assertRaisesRegex(v36.g.GateStop,"SELECTED_SOURCE_BINDING_CHANGED"):
                v36.construct_grant(
                    root=self.repo,private=self.private,master=self.master,
                    live_sha=MASTER_SHA,live_revision=REV,
                    source=self.source,candidate=self.candidate,git=self.git)

    def test_sourcefree_inner_worker_uses_new_grant_not_old_pc_lock(self):
        os_env={
            "COMPUTERNAME":"HP",
            v36._ENV_GRANT:"example-grant",
            v36._ENV_GRANT_SHA:"example-sha",
        }
        from types import SimpleNamespace
        with patch.object(worker,"os",SimpleNamespace(name="nt",environ=os_env)),\
             patch.object(v36,"verify_grant",return_value={"status":"verified"}) as check,\
             patch("scripts.bosla_dell115_no_codex_controller._host_guard") as old,\
             patch.object(worker,"require_authorized_native_review_host") as native:
            worker._require_authorized_source_free_owner_host()
        check.assert_called_once_with(worker.ROOT)
        old.assert_not_called()
        native.assert_not_called()

    def test_invalid_portable_grant_fails_no_fallback(self):
        from types import SimpleNamespace
        env={v36._ENV_GRANT:"stale"}
        with patch.object(worker,"os",SimpleNamespace(name="nt",environ=env)),\
             patch.object(v36,"verify_grant",
                          side_effect=v36.g.GateStop("BSA398_EXPIRED_OR_FUTURE_PORTABLE_GRANT")),\
             patch("scripts.bosla_dell115_no_codex_controller._host_guard") as old,\
             patch.object(worker,"require_authorized_native_review_host") as native:
            with self.assertRaisesRegex(v36.g.GateStop,"EXPIRED_OR_FUTURE"):
                worker._require_authorized_source_free_owner_host()
        old.assert_not_called()
        native.assert_not_called()

    def test_legacy_guard_without_new_context_remains_unchanged(self):
        from types import SimpleNamespace
        with patch.object(worker,"os",SimpleNamespace(
                 name="nt",environ={"COMPUTERNAME":"DELL-115"})),\
             patch("scripts.bosla_dell115_no_codex_controller._host_guard") as old:
            worker._require_authorized_source_free_owner_host()
        old.assert_called_once_with()

    def test_provider_mode_conflict_denied_before_new_grant_check(self):
        with patch.object(worker,"_require_authorized_source_free_owner_host") as auth,\
             patch.object(worker,"_print"):
            self.assertEqual(worker.main([
                "--source-free-advance","--execute",
                "--allow-generated-text-transfer",
            ]),2)
        auth.assert_not_called()

    def test_initial_diagnosis_does_not_start_model_or_worker(self):
        raw=self._claim()
        self.assertGreater(len(raw),50)
        with patch.object(v36.g,"bootstrap",return_value={
            "git":self.git, "project":self.policy,
        }),\
             patch.object(v36,"exact_hosted_ci"),\
             patch.object(v36,"construct_grant",return_value=raw),\
             patch.object(v36,"verify_grant",return_value={
                "private":self.private,
            }),\
             patch.object(v36.subprocess,"run") as run:
            result=v36.run_once(
                root=self.repo,private=self.private,master=self.master,
                live_sha=MASTER_SHA,live_revision=REV,
                source=self.source,candidate=self.candidate,execute=False)
        self.assertFalse(result["workerStarted"])
        self.assertFalse(result["academicAcceptanceAdvanced"])
        run.assert_not_called()

    def test_finite_worker_invocation_uses_only_source_free_flag(self):
        raw=self._claim()
        class P:
            returncode=0
        with patch.object(v36.g,"bootstrap",return_value={
            "git":self.git, "project":self.policy,
        }),\
             patch.object(v36,"exact_hosted_ci"),\
             patch.object(v36,"construct_grant",return_value=raw),\
             patch.object(v36,"verify_grant",return_value={
                "private":self.private,
            }),\
             patch.object(v36.subprocess,"run",return_value=P()) as run,\
             patch.object(v36,"_hash_file",side_effect=[v36._SOURCE_SHA,v36._CANDIDATE_SHA]),\
             patch("app_generator.runtime.v3_long_horizon_development.read_long_horizon_development",
                   return_value={"gitHead":HEAD,"signedV36ReceiptSha256":"b"*64}):
            result=v36.run_once(
                root=self.repo,private=self.private,master=self.master,
                live_sha=MASTER_SHA,live_revision=REV,
                source=self.source,candidate=self.candidate,
                execute=True,admit_hints=False)
        self.assertFalse(result["academicAcceptanceAdvanced"])
        self.assertFalse(result["hintAdmissionAttempted"])
        args=run.call_args.args[0]
        self.assertIn("--source-free-advance",args)
        self.assertNotIn("--allow-generated-text-transfer",args)
        self.assertNotIn("--execute",args)
        self.assertNotIn("codex",str(args).lower())
        self.assertIn(v36._ENV_GRANT,run.call_args.kwargs["env"])

    @unittest.skipUnless(os.environ.get("BOSLA_BSA398_REAL_SOURCE")=="1",
                         "requires private original Serway and live owner environment")
    def test_real_original_source_portable_claim_with_live_master(self):
        from scripts.bosla_portable_development_governor import ROOT
        master=Path("G:/My Drive/Projects/working_codes/7auto_cont_dev_prompt_v7.1.md")
        private=Path(os.environ["LOCALAPPDATA"])/"Microvid"/"BoslaV3ReviewYoga6"
        source=Path("G:/My Drive/Serway/Serway_8_14/9/9.1/source.pdf")
        candidate=Path.home()/"BoslaDevelopment"/"private"/"V20_FROZEN_CANDIDATE_LOCAL_TEST_ONLY.json"
        git=v36.g.git_reconcile(ROOT)
        if not git["branch"].startswith("feature/"):
            self.skipTest("Must verify on feature branch, not protected main")
        raw=v36.construct_grant(
            root=ROOT,private=private,master=master,
            live_sha="2b71855d5a8d606c7249c1852ee8352b89601e01338b3bcd9c34ecc516e3abe8",
            live_revision="2026-12-04T06:47:37.971Z",
            source=source,candidate=candidate,git=git)
        env={v36._ENV_GRANT:raw,
             v36._ENV_GRANT_SHA:sha256(raw.encode("utf8")).hexdigest()}
        actual=v36.verify_grant(ROOT,env)
        self.assertFalse(actual["hostRestricted"])
        self.assertTrue(actual["noProviderCalls"])
        self.assertEqual(actual["sourceSha256"],v36._SOURCE_SHA)
