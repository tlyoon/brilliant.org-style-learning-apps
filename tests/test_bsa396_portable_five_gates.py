"""BSA396: portable five-gate source, CI, PR and anti-regression fault tests."""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from scripts import bosla_portable_development_governor as g
from scripts import bosla_portable_main_integrator as integrate
from scripts import bosla_portable_review_gate as review


ROOT = Path(__file__).resolve().parents[1]
MASTER_ID = "17g84vOa3B0GNRgle294BzpR8HQfe48ev"
MASTER = ("# Universal Development Contract\n"
          "## 23. Platform-Neutral Development, Protected Main Integration\n"
          "Google Drive file ID `" + MASTER_ID + "`\n"
          "Mandate protected main merge only when verified.\n")


class PortableDevelopmentFiveGates(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "docs").mkdir()
        (self.root / "tests").mkdir()
        (self.root / "scripts").mkdir()
        self.master = self.root / "master.md"
        self.master.write_bytes(MASTER.encode("utf-8"))
        self.master_sha = sha256(self.master.read_bytes()).hexdigest()
        self.policy = json.loads((ROOT / g.POLICY).read_text(encoding="utf-8-sig"))
        self.policy["masterSha256"] = self.master_sha
        (self.root / g.POLICY).write_text(json.dumps(self.policy), encoding="utf-8")
        (self.root / g.CONTRACT).write_bytes((ROOT / g.CONTRACT).read_bytes())
        self.pin = json.loads((ROOT / g.PIN).read_text(encoding="utf-8-sig"))
        self.pin["fileSha256"][g.POLICY.as_posix()] = sha256(
            (self.root / g.POLICY).read_bytes()).hexdigest()
        (self.root / g.PIN).write_text(json.dumps(self.pin), encoding="utf-8")
        src = {"sourceFileId": MASTER_ID, "verifiedSourceSha256": self.master_sha}
        (self.root / g.SOURCE_PIN).write_text(json.dumps(src), encoding="utf-8")
        for name in g.REQUIRED_HISTORY:
            p = self.root / name
            p.parent.mkdir(parents=True, exist_ok=True)
            if name == "AGENTS.md":
                p.write_text("- BSA396 4 DEC (LATEST OWNER SUPERSESSION): portable master bootstrap mandatory\n", encoding="utf-8")
            elif name.endswith("recurrence_registry.json"):
                p.write_text('{"schemaVersion":1,"incidents":[]}', encoding="utf-8")
            else:
                p.write_text("Historical evidence preserved\n", encoding="utf-8")

    def test_real_contract_v9_pin_and_project_host_portability(self):
        result = g.validate_project_policy(ROOT, tool="chatgpt-web")
        self.assertFalse(result["hostRestricted"])
        self.assertEqual(result["status"], "BSA396_PORTABLE_PROJECT_POLICY_AUTHORIZED")

    def test_future_new_handoffs_cannot_shadow_original_live_master_authority(self):
        agents=self.root/"AGENTS.md"
        valid=agents.read_text(encoding="utf8")
        # BSA403: more than five new recovery milestones must not stall bootstrap.
        newest="".join(f"- BSA{450+i} RECENT NEW AUTHORIZED HANDOFF\n" for i in range(25))
        agents.write_text(newest+valid,encoding="utf8")
        self.assertEqual(g.validate_project_policy(self.root)["status"],
                         "BSA396_PORTABLE_PROJECT_POLICY_AUTHORIZED")
        agents.write_text(newest+"Old history mentions BSA396 without exact anchor\n",encoding="utf8")
        with self.assertRaisesRegex(g.GateStop,"NEW_SESSION_ENTRY_NOT_DOCUMENTED"):
            g.validate_project_policy(self.root)
        agents.write_text(newest+valid+valid,encoding="utf8")
        with self.assertRaisesRegex(g.GateStop,"NEW_SESSION_ENTRY_NOT_DOCUMENTED"):
            g.validate_project_policy(self.root)

    def test_no_machine_name_lock_across_dell_hp_yoga_and_unknown(self):
        for host in ("Dell-115", "hp", "Yoga6", "UNKNOWN-LAPTOP"):
            with self.subTest(host=host), patch.object(g.socket, "gethostname",
                                                      return_value=host):
                result = g.validate_project_policy(self.root)
                self.assertFalse(result["hostRestricted"])
                self.assertEqual(result["host"], host)

    def test_codex_denied_without_restricting_computer(self):
        for tool in ("Codex", "codex.exe", "codex-agent", "my codex cli"):
            with self.subTest(tool=tool), self.assertRaisesRegex(
                    g.GateStop, "DISALLOWED_CODEX"):
                g.validate_project_policy(self.root, tool=tool)

    def test_forged_restriction_fails_closed(self):
        self.policy["developmentHostPolicy"] = "DELL-115_ONLY"
        (self.root / g.POLICY).write_text(json.dumps(self.policy), encoding="utf-8")
        self.pin["fileSha256"][g.POLICY.as_posix()] = sha256(
            (self.root / g.POLICY).read_bytes()).hexdigest()
        (self.root / g.PIN).write_text(json.dumps(self.pin), encoding="utf-8")
        with self.assertRaisesRegex(g.GateStop, "PORTABLE_POLICY_INVARIANTS_CHANGED"):
            g.validate_project_policy(self.root)

    def test_tampered_policy_or_contract_rejected_by_reviewed_pin(self):
        (self.root / g.CONTRACT).write_bytes(b"illicit altered policy\n")
        with self.assertRaisesRegex(g.GateStop, "UNREVIEWED_PROJECT_POLICY"):
            g.validate_project_policy(self.root)

    def test_forged_scheduler_or_publication_permission_rejected(self):
        for k in ("unattendedSchedulerAuthorized", "publicCoursePublicationAuthorized"):
            with self.subTest(k=k):
                obj = dict(self.policy)
                obj[k] = True
                (self.root / g.POLICY).write_text(json.dumps(obj), encoding="utf-8")
                self.pin["fileSha256"][g.POLICY.as_posix()] = sha256(
                    (self.root / g.POLICY).read_bytes()).hexdigest()
                (self.root / g.PIN).write_text(json.dumps(self.pin), encoding="utf-8")
                with self.assertRaisesRegex(g.GateStop, "PORTABLE_POLICY_INVARIANTS_CHANGED"):
                    g.validate_project_policy(self.root)

    def test_live_drive_attestation_and_master_contents(self):
        r = g.validate_master(self.root, self.master, live_sha=self.master_sha,
                              live_revision="2026-12-04T06:47:37.971Z")
        self.assertEqual(r["sha256"], self.master_sha)
        self.assertFalse(r["remoteMetadataFetchedByProgram"])

    def test_stale_remote_or_pinned_master_rejected(self):
        with self.assertRaisesRegex(g.GateStop, "MASTER_AMENDMENT_REQUIRES_REVIEWED_PIN"):
            g.validate_master(self.root, self.master, live_sha="a"*64,
                              live_revision="later revision")
        self.master.write_bytes(self.master.read_bytes()+b"later edit")
        with self.assertRaisesRegex(g.GateStop, "LOCAL_MASTER_NOT_CURRENT"):
            g.validate_master(self.root, self.master, live_sha=self.master_sha,
                              live_revision="older")

    def test_missing_live_metadata_rejected(self):
        with self.assertRaisesRegex(g.GateStop, "METADATA_ATTESTATION_REQUIRED"):
            g.validate_master(self.root, self.master, live_sha=self.master_sha,
                              live_revision="")

    def test_page_2_of_pr_inventory_is_never_truncated(self):
        def pr(n, base="main", draft=False):
            return {"number":n,"title":"test", "draft":draft,
                    "created_at":"2026-12-04T07:00:00Z",
                    "head":{"sha":"a"*40}, "base":{"ref":base}}
        pages = [[pr(i) for i in range(1,101)],
                 [pr(101, base="feature/old", draft=True)]]
        with patch.object(g, "_gh_json", return_value=pages) as api:
            out = g.audit_open_prs(self.root)
        self.assertEqual(len(out), 101)
        self.assertEqual(out[-1]["number"], 101)
        self.assertEqual(out[-1]["disposition"], "HELD_DRAFT")
        self.assertEqual(out[0]["disposition"], "REVIEW_EXACT_CI_AND_CONFLICTS_BEFORE_MERGE")
        self.assertIn("--paginate", api.call_args.args[1])
        self.assertIn("--slurp", api.call_args.args[1])

    def test_old_unreviewed_pr_cannot_preempt_current_authorized_pr(self):
        rows = [
            {"number":40,"title":"historical","draft":False,
             "created_at":"2026-08-30T08:13:34Z",
             "head":{"sha":"a"*40},"base":{"ref":"main"}},
            {"number":244,"title":"current contract","draft":False,
             "created_at":"2026-12-04T06:59:00Z",
             "head":{"sha":"b"*40},"base":{"ref":"main"}},
        ]
        with patch.object(g,"_gh_json",return_value=[rows]):
            inventory=g.audit_open_prs(self.root)
        self.assertIn("HELD_PRECONTRACT",inventory[0]["disposition"])
        self.assertEqual(inventory[1]["disposition"],
                         "REVIEW_EXACT_CI_AND_CONFLICTS_BEFORE_MERGE")
        handoff=g.create_handoff(
            self.root,{"sha256":self.master_sha,"attestedRemoteRevision":"test"},
            {"policyHashes":{}},{"mainSha":"a"*40,"localSha":"b"*40},
            inventory,state_dir=self.root/"handoff-legacy")
        self.assertEqual(handoff["nextAction"],"RECONCILE_REVIEWED_PR_244")

    def test_duplicate_or_malformed_pr_inventory_stops(self):
        row={"number":3,"head":{"sha":"b"*40}, "base":{"ref":"main"}}
        for pages in ([[row],[row]], [[{"number":4,"head":{},"base":{"ref":"main"}}]]):
            with self.subTest(pages=pages), patch.object(g,"_gh_json",return_value=pages):
                with self.assertRaises(g.GateStop):
                    g.audit_open_prs(self.root)

    def test_durable_handoff_never_claims_start_or_new_science(self):
        master={"sha256":self.master_sha,"attestedRemoteRevision":"gdrive-live-test"}
        project={"policyHashes":{"a":"b"}}
        git={"mainSha":"a"*40,"localSha":"b"*40}
        prs=[{"number":241,"disposition":"REVIEW_EXACT_CI_AND_CONFLICTS_BEFORE_MERGE"}]
        res=g.create_handoff(self.root,master,project,git,prs,
                             state_dir=self.root/"handoff")
        obj=json.loads(Path(res["session"]).read_text(encoding="utf-8"))
        self.assertFalse(obj["workerStarted"])
        self.assertFalse(obj["scientificAcceptanceAdvanced"])
        self.assertEqual(obj["nextAction"],"RECONCILE_REVIEWED_PR_241")
        self.assertIn("START_NEW_BOSLA_CHAT", res["handoff"])

    def test_registered_repair_discovery_is_not_claimed_success(self):
        original = ROOT / "docs/recurrence_registry.json"
        if original.is_file():
            # Fixture handler target must exist. Read the real registry but never
            # mutate it. A known error points to a concrete checked-in handler.
            incident = next(x for x in json.loads(original.read_text(encoding="utf8"))
                            ["incidents"] if x.get("id")=="BSA-20261204-394")
            target=incident["automaticRemedy"]["runtimePath"]
            (self.root / target).parent.mkdir(parents=True,exist_ok=True)
            (self.root / target).write_text("# reviewed handler",encoding="utf8")
            (self.root/"docs/recurrence_registry.json").write_text(
                json.dumps({"schemaVersion":1,"incidents":[incident]}),encoding="utf8")
            r=g.lookup_registered_repair(self.root,incident["class"])
            self.assertEqual(r["classification"],"KNOWN")
            self.assertFalse(r["recovered"])
            self.assertFalse(r["matched"][0]["executionAuthorized"])

    def test_main_protection_denial_and_validity(self):
        blocked={"required_status_checks":{"contexts":[]},
                 "enforce_admins":{"enabled":True},
                 "allow_force_pushes":{"enabled":False}}
        with patch.object(g,"_gh_json",return_value=blocked):
            with self.assertRaisesRegex(g.GateStop,"PROTECTED_MAIN_POLICY"):
                integrate.verify_protected_main(self.root)
        blocked["required_status_checks"]["contexts"]=["validate"]
        with patch.object(g,"_gh_json",return_value=blocked):
            self.assertEqual(integrate.verify_protected_main(self.root)["status"],
                             "BSA396_MAIN_PROTECTION_VERIFIED")

    def test_exact_head_ci_requires_both_separate_events(self):
        ok=[{"headSha":"a"*40,"event":event,"status":"completed",
             "conclusion":"success","databaseId":i+100,
             "workflowName":"Validate repository"}
            for i,event in enumerate(("push","pull_request"))]
        with patch.object(g,"_gh_json",return_value=ok) as source:
            result=integrate.exact_hosted_ci(self.root,"branch","a"*40)
            self.assertEqual(result["status"],"BSA396_EXACT_TWO_CI_GREEN")
            self.assertEqual(result["runIds"],{"push":100,"pull_request":101})
            self.assertIn("validate.yml",source.call_args.args[1])
        for bad in (ok[:1], [dict(ok[0], headSha="b"*40),ok[1]],
                    [dict(ok[0],conclusion="failure"),ok[1]]):
            with self.subTest(bad=bad),patch.object(g,"_gh_json",return_value=bad):
                with self.assertRaisesRegex(g.GateStop,"PUSH_AND_PR_CI_REQUIRED"):
                    integrate.exact_hosted_ci(self.root,"branch","a"*40)

    def test_draft_conflicting_or_unreviewed_pr_cannot_merge(self):
        base={"number":242,"state":"OPEN","isDraft":False,
              "headRefOid":"a"*40,"headRefName":"feat",
              "baseRefName":"main","baseRefOid":"b"*40,
              "mergeStateStatus":"CLEAN","reviewDecision":"APPROVED"}
        with patch.object(g,"validate_project_policy"), \
             patch.object(g,"git_reconcile",return_value={"mainSha":"b"*40}), \
             patch.object(integrate,"verify_protected_main"), \
             patch.object(integrate,"exact_hosted_ci",return_value={"status":"pass"}), \
             patch.object(integrate,"get_pr",return_value=base):
            self.assertEqual(integrate.premerge_review(self.root,242,"a"*40)
                             ["status"],"BSA396_GUARDED_MAIN_MERGE_ELIGIBLE")
            for change in ({"isDraft":True},{"mergeStateStatus":"DIRTY"},
                           {"baseRefName":"feature/old"},
                           {"baseRefOid":"c"*40},
                           {"headRefOid":"c"*40},
                           {"reviewDecision":"CHANGES_REQUESTED"}):
                with self.subTest(change=change),patch.object(
                        integrate,"get_pr",return_value={**base,**change}):
                    with self.assertRaisesRegex(g.GateStop,"PR_NOT_REVIEWED|APPROVAL_MISSING"):
                        integrate.premerge_review(self.root,242,"a"*40)

    def test_unexecuted_merge_does_not_claim_integrated_code(self):
        with patch.object(integrate,"premerge_review",return_value={
            "status":"eligible","mainBefore":"b"*40
        }),patch.object(g,"_call") as call:
            report=integrate.merge_verified_pr(self.root,242,"a"*40,execute=False)
            self.assertFalse(report["merged"])
            call.assert_not_called()

    def test_manifest_rejects_missing_negative_tests_or_handler(self):
        path="docs/code_pr_manifests/BSA396.json"
        dst=self.root/path
        dst.parent.mkdir(parents=True)
        manifest={"schemaVersion":1,"changeId":"BSA396",
                  "mainIntegrationRequired":True,"reviewedSourceBoundaries":True,
                  "failureMode":"stale master","rootCause":"old host lock",
                  "fixesBlocker":True,"registryIncidentId":"BSA-20261204-396",
                  "tests":["tests/test_bsa396_portable_five_gates.py"],
                  "negativeTests":["tests/test_bsa396_portable_five_gates.py"]}
        (self.root/"tests/test_bsa396_portable_five_gates.py").write_text("# test",encoding="utf8")
        dst.write_text(json.dumps(manifest),encoding="utf8")
        with self.assertRaisesRegex(review.ReviewGateStop,"REPAIR_REGISTRY_ENTRY_NOT_FOUND"):
            review.validate_review_manifest(self.root,path)
        manifest["negativeTests"]=[]
        dst.write_text(json.dumps(manifest),encoding="utf8")
        with self.assertRaisesRegex(review.ReviewGateStop,"REQUIRED_EVIDENCE_MISSING"):
            review.validate_review_manifest(self.root,path)

    def test_ci_source_change_without_review_manifest_fails_closed(self):
        with patch.object(review,"changed_paths",
                          return_value=["scripts/bosla_portable_development_governor.py"]):
            with self.assertRaisesRegex(review.ReviewGateStop,"REVIEW_MANIFEST_REQUIRED"):
                review.ci_check(self.root,"main")

    def test_revision_sha_is_not_equivalent_to_active_browser_worker(self):
        # Explicit code contract cannot initiate ChatGPT UI sessions.
        source=(ROOT/"scripts/bosla_portable_development_governor.py").read_text(
            encoding="utf8")
        self.assertIn('"workerStarted": False',source)
        self.assertNotIn("subprocess.Popen",source)


class BSA499NativeWindowsGate(TestCase):
    def test_source_free_short_lived_tree_containment(self):
        import os
        if os.name != "nt":
            self.skipTest("native Windows process containment")
        from tests.test_bsa499_windows_job_inventory import actual_windows_short_lived_tree
        actual_windows_short_lived_tree()
