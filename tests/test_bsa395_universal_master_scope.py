"""BSA395: portable master, separate project authority and adversarial checks."""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from app_generator.runtime.universal_development_scope import (
    ContractScopeStop, enforce_project_authority, verify_universal_master,
)
from scripts import bosla_dell115_session_gate as bosla


DRIVE_ID = "17g84vOa3B0GNRgle294BzpR8HQfe48ev"
MASTER_TEXT = (
    "# Autonomous Continuous Development, Recovery, and Forward Progress Contract\n"
    "## 0. Highest-Priority Rule: checkpoint handoff\n"
    "## 2. Mandatory Historical Failure Review and Recovery\n"
    "## 20. Enforced Cross-Session / Cross-PC Five-Gate Continuity\n"
    "## 22. Universal Cross-PC Applicability and Project-Specific Execution Authorization\n"
    "Google Drive file ID `" + DRIVE_ID + "`\n"
    "BOSLA ONLY: DELL-115 ONLY. Other projects may authorize other PCs.\n"
)


class UniversalMasterScopeTests(TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        (self.root/"docs").mkdir()
        self.master=self.root/"7auto_cont_dev_prompt_v7.1.md"
        self.master.write_bytes(MASTER_TEXT.encode("utf-8"))
        self.digest=sha256(self.master.read_bytes()).hexdigest()
        self.project={
            "project":"tlyoon/brilliant.org-style-learning-apps",
            "authorizedDevelopmentHosts":["DELL-115"],
            "codexAllowed":False,
            "scheduleAuthorized":False,
        }

    def test_master_identity_and_signed_bytes_are_portable(self):
        result=verify_universal_master(
            self.master,pinned_sha256=self.digest,drive_file_id=DRIVE_ID)
        self.assertTrue(result["masterIsPortableAcrossPCs"])
        self.assertTrue(result["projectHostAuthorizationSeparate"])
        self.assertTrue(result["remoteFreshnessIndependentlyRequired"])

    def test_changed_master_fails_closed_until_reviewed_pin_rotated(self):
        self.master.write_bytes(MASTER_TEXT.encode("utf-8")+b"new amendment\n")
        with self.assertRaisesRegex(ContractScopeStop,"LIVE_REFRESH_AND_REVIEW"):
            verify_universal_master(
                self.master,pinned_sha256=self.digest,drive_file_id=DRIVE_ID)
        new_digest=sha256(self.master.read_bytes()).hexdigest()
        self.assertEqual(verify_universal_master(
            self.master,pinned_sha256=new_digest,drive_file_id=DRIVE_ID
        )["sha256"],new_digest)

    def test_missing_master_and_invalid_identity_denied(self):
        with self.assertRaisesRegex(ContractScopeStop,"INVALID_AUTHORITY_PIN"):
            verify_universal_master(
                self.master,pinned_sha256="x"*64,drive_file_id=DRIVE_ID)
        with self.assertRaisesRegex(ContractScopeStop,"UNAVAILABLE_OR_UNSAFE"):
            verify_universal_master(
                self.root/"missing",pinned_sha256=self.digest,drive_file_id=DRIVE_ID)

    def test_master_must_include_cross_pc_scope_section(self):
        self.master.write_text(MASTER_TEXT.replace("## 22.","## 23."),
                               encoding="utf-8")
        current=sha256(self.master.read_bytes()).hexdigest()
        with self.assertRaisesRegex(ContractScopeStop,"REQUIRED_UNIVERSAL_SCOPE_MISSING"):
            verify_universal_master(
                self.master,pinned_sha256=current,drive_file_id=DRIVE_ID)

    def test_source_id_tamper_fails_even_if_hash_updated(self):
        self.master.write_text(MASTER_TEXT.replace(DRIVE_ID,"incorrectFileId"),
                               encoding="utf-8")
        current=sha256(self.master.read_bytes()).hexdigest()
        with self.assertRaisesRegex(ContractScopeStop,"REQUIRED_UNIVERSAL_SCOPE_MISSING"):
            verify_universal_master(
                self.master,pinned_sha256=current,drive_file_id=DRIVE_ID)

    def test_bosla_denies_all_other_computers(self):
        for host in ("YOGA6","HP","ZENBOOK","UNKNOWN"):
            with self.subTest(host=host),self.assertRaisesRegex(
                    ContractScopeStop,"PROJECT_DENIES_THIS_DEVELOPMENT_PC"):
                enforce_project_authority(
                    self.project,project=self.project["project"],
                    host=host,tool="native-python-controller")

    def test_bosla_denies_codex_variants_and_scheduler(self):
        for tool in ("codex","codex.exe","codex.cmd","codex exec",
                     "@openai/codex","codex-agent"):
            with self.subTest(tool=tool),self.assertRaisesRegex(
                    ContractScopeStop,"PROJECT_FORBIDS_CODEX"):
                enforce_project_authority(
                    self.project,project=self.project["project"],
                    host="DELL-115",tool=tool)
        with self.assertRaisesRegex(ContractScopeStop,"SCHEDULING_NOT_AUTHORIZED"):
            enforce_project_authority(
                self.project,project=self.project["project"],
                host="DELL-115",tool="task-scheduler")

    def test_other_project_retains_its_own_pc_and_tools(self):
        another={
            "project":"independent-physics-tool",
            "authorizedDevelopmentHosts":["YOGA6","HP"],
            "codexAllowed":True,
            "scheduleAuthorized":True,
        }
        result=enforce_project_authority(
            another,project=another["project"],host="YOGA6",tool="codex")
        self.assertEqual(result["host"],"YOGA6")
        self.assertFalse(result["universalPCRestrictionApplied"])
        with self.assertRaisesRegex(ContractScopeStop,"PROJECT_POLICY_IDENTITY_MISMATCH"):
            enforce_project_authority(
                self.project,project="independent-physics-tool",
                host="DELL-115",tool="native-python-controller")

    def _binding(self):
        source={
            "schemaVersion":1,
            "authorityType":"project-independent-global-master",
            "sourceFileId":DRIVE_ID,
            "sourceFileName":"7auto_cont_dev_prompt_v7.1.md",
            "sourceLocalPath":str(self.master),
            "verifiedSourceSha256":self.digest,
            "projectSpecificPolicy":bosla.PIN.as_posix(),
            "schedulerAuthorizedByThisPin":False,
        }
        (self.root/bosla.UNIVERSAL_SOURCE_PIN).write_text(
            json.dumps(source),encoding="utf-8")
        policy={
            "project":bosla.REPO,
            "authorizedHost":"DELL-115",
            "codexAllowed":False,
            "scheduledRestartAuthorized":False,
        }
        (self.root/bosla.PIN).write_text(json.dumps(policy),encoding="utf-8")
        return source,policy

    def test_bosla_adapter_reads_master_and_project_separately(self):
        self._binding()
        with patch.object(bosla.socket,"gethostname",return_value="DELL-115"):
            result=bosla.verify_universal_master_source(self.root)
        self.assertEqual(result["sha256"],self.digest)
        self.assertTrue(result["projectPCRestrictionIsNotUniversal"])
        self.assertEqual(result["projectHost"],"DELL-115")

    def test_bosla_adapter_rejects_wrong_host_and_stale_master(self):
        self._binding()
        with patch.object(bosla.socket,"gethostname",return_value="YOGA6"):
            with self.assertRaisesRegex(bosla.ContractStop,"PROJECT_DENIES"):
                bosla.verify_universal_master_source(self.root)
        self.master.write_bytes(self.master.read_bytes()+b"changed")
        with patch.object(bosla.socket,"gethostname",return_value="DELL-115"):
            with self.assertRaisesRegex(bosla.ContractStop,"LIVE_REFRESH_AND_REVIEW"):
                bosla.verify_universal_master_source(self.root)

    def test_corrupt_source_policy_never_grants_global_permission(self):
        source,_=self._binding()
        source["schedulerAuthorizedByThisPin"]=True
        (self.root/bosla.UNIVERSAL_SOURCE_PIN).write_text(json.dumps(source))
        with self.assertRaisesRegex(bosla.ContractStop,"UNTRUSTED_UNIVERSAL"):
            bosla.verify_universal_master_source(self.root)

    def test_direct_owner_controller_cannot_bypass_global_gate(self):
        root=Path(__file__).resolve().parents[1]
        source=(root/"scripts/bosla_dell115_no_codex_controller.py").read_text(
            encoding="utf-8")
        start=source.index("def _host_guard()")
        end=source.index("def _repo_guard()",start)
        guard=source[start:end]
        self.assertIn("verify_universal_master_source(ROOT)",guard)
        self.assertIn("verify_contract(ROOT)",guard)
        self.assertIn("BSA382_UNIVERSAL_MASTER_OR_PROJECT_POLICY_STOP",guard)
