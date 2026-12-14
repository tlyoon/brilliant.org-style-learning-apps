"""BSA468 adversarial MAW-to-BOSLA transfer tests; offline and provider-free."""
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import subprocess
import sys
import unittest

from app_generator.runtime.bsa468_handoff_chain import (
    HandoffHold, append_receipt, canonical, digest, resume_decision, verify_chain,
)
from app_generator.runtime.bsa468_recovery_graph import (
    STAGES, RecoveryHold, choose_safe_lane, finite_bootstrap, graph_order,
)
from scripts.bosla_bsa468_policy_admission import (
    ContractHold, verify_source_policy,
)

POLICY_SHA = "a" * 64
CONTRACT_SHA = "b" * 64
MAIN_SHA = "c" * 40
SOURCE_SHA = "d" * 64
PROJECT = "tlyoon/brilliant.org-style-learning-apps"


def identity():
    return {"project": PROJECT, "task": "BSA468-source-bootstrap",
            "mainSha": MAIN_SHA, "sourceSha256": SOURCE_SHA,
            "academicCount": 106, "academicAdmissionsAuthorized": False,
            "studentPublicationAuthorized": False}


def evidence(task="BSA468-source-bootstrap"):
    return {"project": PROJECT, "protectedMainSha": MAIN_SHA,
            "taskId": task, "activeWorkerStatus": "UNKNOWN",
            "runtimeActivated": False, "sourceOnly": True,
            "nextEligibleStage": "INDEPENDENT_QA"}


def task(name, action="RUN_OFFLINE_QA", state="READY", dependencies=None):
    return {"id": name, "action": action, "state": state,
            "dependsOn": dependencies or [], "evidenceSha256": "a" * 64}


class HandoffChainTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def genesis(self):
        return append_receipt(self.root, policy_sha=POLICY_SHA,
                              contract_sha=CONTRACT_SHA, evidence=evidence(), status="HELD",
                              now=datetime(2026, 12, 12, tzinfo=timezone.utc))

    def test_genesis_sha_named_and_canonical_parent(self):
        g = self.genesis()
        self.assertEqual(g["sequence"], 0)
        self.assertEqual(g["count"], 1)
        self.assertFalse(g["authenticatedAuthority"])
        f = next(self.root.iterdir())
        self.assertEqual(f.name, g["headSha256"] + ".handoff.json")
        self.assertEqual(f.read_bytes(), canonical(g["tip"]))

    def test_immutable_append_and_reopen_after_ui_loss(self):
        g = self.genesis()
        h = append_receipt(self.root, policy_sha=POLICY_SHA,
                           contract_sha=CONTRACT_SHA, evidence=evidence("BSA468-next"),
                           status="ACTIVE", parent=g)
        restored = verify_chain(self.root, expected_policy_sha=POLICY_SHA,
                                expected_contract_sha=CONTRACT_SHA)
        self.assertEqual(restored["headSha256"], h["headSha256"])
        self.assertEqual(restored["tip"]["parentSha256"], g["headSha256"])
        self.assertEqual(restored["sequence"], 1)

    def test_reject_old_parent_stale_retry(self):
        g = self.genesis()
        append_receipt(self.root, policy_sha=POLICY_SHA, contract_sha=CONTRACT_SHA,
                       evidence=evidence("BSA468-next"), status="HELD", parent=g)
        with self.assertRaisesRegex(HandoffHold, "STALE_PARENT"):
            append_receipt(self.root, policy_sha=POLICY_SHA,
                           contract_sha=CONTRACT_SHA, evidence=evidence("BSA468-replayed"),
                           status="ACTIVE", parent=g)

    def test_source_policy_or_contract_drift_rejected(self):
        self.genesis()
        with self.assertRaisesRegex(HandoffHold, "POLICY_DRIFT"):
            verify_chain(self.root, expected_policy_sha="e" * 64)
        with self.assertRaisesRegex(HandoffHold, "CONTRACT_DRIFT"):
            verify_chain(self.root, expected_contract_sha="f" * 64)

    def test_tamper_detected_from_filename_hash(self):
        self.genesis()
        p = next(self.root.iterdir())
        p.write_bytes(p.read_bytes().replace(b'"HELD"', b'"ACTIVE"'))
        with self.assertRaisesRegex(HandoffHold, "HASH_MISMATCH"):
            verify_chain(self.root)

    def test_truncated_file_fails_closed(self):
        self.genesis()
        p = next(self.root.iterdir())
        p.write_bytes(b'{')
        with self.assertRaises(HandoffHold):
            verify_chain(self.root)

    def test_forked_parent_fails_not_pick_latest_timestamp(self):
        g = self.genesis()
        p = g["headSha256"]
        left = {**g["tip"], "sequence": 1, "parentSha256": p,
                "recordedUtc": "2026-12-13T01:00:00+00:00"}
        right = {**left, "recordedUtc": "2026-12-14T01:00:00+00:00"}
        for row in (left, right):
            raw = canonical(row)
            (self.root / (digest(raw) + ".handoff.json")).write_bytes(raw)
        with self.assertRaisesRegex(HandoffHold, "FORKED_SEQUENCE|FORKED_PARENT"):
            verify_chain(self.root)

    def test_wrong_project_rejected(self):
        self.genesis()
        source = next(self.root.iterdir())
        doc = json.loads(source.read_bytes())
        source.unlink()
        doc["project"] = "tlyoon/MicroGen_AI_Web"
        raw = canonical(doc)
        (self.root / (digest(raw) + ".handoff.json")).write_bytes(raw)
        with self.assertRaisesRegex(HandoffHold, "WRONG_PROJECT"):
            verify_chain(self.root)

    def test_secret_and_false_signer_grants_rejected(self):
        bad = evidence()
        bad["private_key"] = "fake-key"
        with self.assertRaisesRegex(HandoffHold, "SECRET"):
            append_receipt(self.root, policy_sha=POLICY_SHA,
                           contract_sha=CONTRACT_SHA, evidence=bad, status="HELD")
        doc = self.genesis()
        self.assertFalse(doc["tip"]["grantsAcademicSigning"])

    def test_live_main_drift_preempts_worker(self):
        g = self.genesis()
        d = resume_decision(g, live_main="1" * 40,
                            active_worker_verified=True, uncertain_effect=False)
        self.assertEqual(d["action"], "REBASE_AND_REVERIFY")
        self.assertFalse(d["effectAuthorized"])

    def test_uncertain_effect_never_replays(self):
        g = self.genesis()
        d = resume_decision(g, live_main=MAIN_SHA,
                            active_worker_verified=False, uncertain_effect=True)
        self.assertEqual(d["action"], "RECONCILE_ORIGINAL_EFFECT")
        self.assertFalse(d["effectAuthorized"])

    def test_active_worker_never_relaunched(self):
        g = self.genesis()
        self.assertEqual(resume_decision(g, live_main=MAIN_SHA,
                         active_worker_verified=True, uncertain_effect=False)["action"],
                         "OBSERVE_EXISTING_WORKER")

    def test_unknown_worker_never_assumed_dead(self):
        g = self.genesis()
        self.assertEqual(resume_decision(g, live_main=MAIN_SHA,
                         active_worker_verified=None, uncertain_effect=False)["action"],
                         "VERIFY_NATIVE_WORKER")


class BootstrapGraphTests(unittest.TestCase):
    def test_l1_can_progress_without_supervisor_l2(self):
        queried = []
        def port(stage):
            queried.append(stage)
            return {"state": "VERIFIED" if stage in STAGES[:3] else "MISSING_PERMISSION",
                    "receiptSha256": "f" * 64, "reason": "exact external code authority missing"}
        x = finite_bootstrap(identity(), port)
        self.assertEqual(queried, list(STAGES[:4]))
        self.assertEqual(x["phase"], "DEPENDENCY_HELD")
        self.assertFalse(x["protectedMainIntegrated"])
        self.assertFalse(x["actualDistinctDispatchWitness"])

    def test_no_l2_or_codex_to_enter_l1(self):
        def stage(name):
            return {"state": "VERIFIED", "receiptSha256": "f" * 64}
        x = finite_bootstrap(identity(), stage)
        self.assertEqual(x["phase"], "CYCLE_CLOSED")
        self.assertFalse(x["codexInvoked"])
        self.assertTrue(x["actualDistinctDispatchWitness"])

    def test_dependency_cycle_and_unknown_parent_rejected(self):
        a = task("taskA", dependencies=["taskB"])
        b = task("taskB", dependencies=["taskA"])
        with self.assertRaisesRegex(RecoveryHold, "CIRCULAR_DEPENDENCY"):
            graph_order([a, b])
        with self.assertRaisesRegex(RecoveryHold, "MISSING_DEPENDENCY"):
            graph_order([task("taskC", dependencies=["taskD"])])

    def test_authority_hold_isolated_from_local_safe_lane(self):
        q = [task("A107_review", action="UNAUTHORIZED_SCIENCE_SIGNING",state="BLOCKED"),
             task("BSA468_qa",state="READY")]
        x = choose_safe_lane(q)
        self.assertEqual(x["taskId"], "BSA468_qa")
        self.assertEqual(x["action"], "RUN_OFFLINE_QA")
        self.assertFalse(x["authorizesEffect"])

    def test_96_idle_ticks_create_zero_codex_invocations(self):
        q = [task("A107_review",action="UNAUTHORIZED_SCIENCE_SIGNING",state="BLOCKED")]
        for _ in range(96):
            x = choose_safe_lane(q)
            self.assertEqual(x["status"], "BSA468_AWAIT_VERIFIED_DISTINCT_WORK")
            self.assertEqual(x["providerCalls"], 0)

    def test_unverified_forged_stages_do_not_claim_closed(self):
        with self.assertRaisesRegex(RecoveryHold,"MISSING_VERIFIED_SOURCE_WITNESS"):
            finite_bootstrap(identity(), lambda _: {"state":"VERIFIED"})
        with self.assertRaisesRegex(RecoveryHold,"STAGE_CANNOT_ADMIT_SCIENCE"):
            finite_bootstrap(identity(), lambda _: {"state":"READY", "academicAdmissions":1})

    def test_identical_nonprogress_escalates_without_model_use(self):
        def hold(_):
            return {"state": "MISSING_PERMISSION", "reason":"exact PR/head authority absent"}
        a=finite_bootstrap(identity(),hold)
        b=finite_bootstrap(identity(),hold,prior=a)
        c=finite_bootstrap(identity(),hold,prior=b)
        self.assertEqual(c["phase"], "ARCHITECTURAL_ESCALATION_NOT_ANOTHER_IDENTICAL_RETRY")
        self.assertFalse(c["codexInvoked"])

    def test_forged_previous_identity_rejected(self):
        with self.assertRaisesRegex(RecoveryHold,"OLD_CASE_OR_MAIN_REPLAY"):
            finite_bootstrap(identity(), lambda _: {"state":"READY"},
                             prior={"identitySha256":"e"*64})


class PolicyAdmissionTests(unittest.TestCase):
    def test_source_gate_is_independent_of_live_bsa400_runtime(self):
        result = verify_source_policy()
        self.assertEqual(result["status"], "BSA468_INDEPENDENT_SOURCE_POLICY_VERIFIED")
        self.assertFalse(result["liveSupervisorRequired"])
        self.assertFalse(result["runtimeActivated"])

    def test_controller_reads_universal_contract_every_cycle(self):
        prompt = (Path(__file__).resolve().parents[1] / "START_HERE_BOSLA.md").read_text(encoding="utf-8")
        requirements = (
            "controller agent responsible",
            "MUST ALWAYS READ, VERIFY AND OBEY",
            "every new session, controller start/restart, 900-second cycle",
            "Before **each consequential effect**",
            "incoming controller **must independently re-read and revalidate",
            "Do not wait for the owner to remind you",
        )
        for requirement in requirements:
            with self.subTest(requirement=requirement):
                self.assertIn(requirement.lower(), prompt.lower())

    def test_standalone_source_admission_from_unrelated_workdir(self):
        # Regression: directly launched source gate must resolve app_generator.
        script = Path(__file__).resolve().parents[1] / "scripts/bosla_bsa468_policy_admission.py"
        with TemporaryDirectory() as directory:
            result = subprocess.run(
                [sys.executable, str(script)], cwd=directory,
                env={k: v for k, v in __import__("os").environ.items() if k != "PYTHONPATH"},
                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                timeout=10, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                check=False, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["status"],
                         "BSA468_INDEPENDENT_SOURCE_POLICY_VERIFIED")

    def test_contract_digest_and_required_source_enforced(self):
        with TemporaryDirectory() as d:
            with self.assertRaisesRegex(ContractHold,"SOURCE_INCOMPLETE"):
                verify_source_policy(Path(d))


class NativeHandoffWriterTests(unittest.TestCase):
    def test_normal_handoff_writer_does_not_authorize_any_effect(self):
        from scripts.bosla_bsa468_handoff_writer import record_native_event
        with TemporaryDirectory() as tmp:
            report = {"status": "BSA459_REVIEWER_UNPROVISIONED",
                      "currentMainSha": MAIN_SHA, "scientificAccepted": 106,
                      "newAcademicAdmissions": 0, "publicationAuthorized": False,
                      "completedUtc": "2026-12-12T12:04:06+00:00",
                      "nextDeterministicExecution": "SCHEDULED_15_MINUTE_RECHECK"}
            r = record_native_event(root=Path(__file__).resolve().parents[1],
                                    handoff_dir=Path(tmp), report=report,
                                    event="CYCLE_COMPLETED")
            self.assertEqual(r["status"], "BSA468_FIXTURE_HANDOFF_NO_AUTHORITY")
            from scripts.bosla_bsa468_policy_admission import verify_source_policy
            epoch = verify_source_policy(Path(__file__).resolve().parents[1])["policySha256"][:16]
            v = verify_chain(Path(tmp) / ("fixture-policy-" + epoch))
            self.assertEqual(v["tip"]["evidence"]["academicCountReported"], 106)
            self.assertFalse(v["tip"]["evidence"]["protectedCodeReleaseAuthorizedByHandoff"])
            self.assertFalse(v["tip"]["grantsOwnerAuthority"])

    def test_native_writer_rejects_fake_science_admission(self):
        from scripts.bosla_bsa468_handoff_writer import record_native_event
        with TemporaryDirectory() as tmp:
            forged = {"currentMainSha": MAIN_SHA, "scientificAccepted": 107,
                      "newAcademicAdmissions": 1, "publicationAuthorized": False}
            with self.assertRaisesRegex(HandoffHold, "UNVERIFIED_NATIVE_SOURCE_OR_SCOPE"):
                record_native_event(root=Path(__file__).resolve().parents[1],
                                    handoff_dir=Path(tmp), report=forged,
                                    event="CYCLE_COMPLETED")

    def test_live_handoff_never_uses_unbound_fixture_report(self):
        from scripts.bosla_bsa468_handoff_writer import record_native_event, DEFAULT_HANDOFFS
        report = {"currentMainSha": MAIN_SHA, "scientificAccepted": 106,
                  "newAcademicAdmissions": 0, "publicationAuthorized": False,
                  "status": "BSA459_TEST", "completedUtc": "2026-12-12T12:00:00+00:00"}
        # Must be rejected before creating/modifying any owner handoff file.
        with self.assertRaisesRegex(HandoffHold, "PRODUCTION_REQUIRES_ORIGINAL"):
            record_native_event(root=Path(__file__).resolve().parents[1],
                                handoff_dir=DEFAULT_HANDOFFS, report=report,
                                event="CYCLE_COMPLETED")

    def test_original_receipt_must_match_report_before_writing_handoff(self):
        from scripts.bosla_bsa468_handoff_writer import record_native_event
        report = {"currentMainSha": MAIN_SHA, "scientificAccepted": 106,
                  "newAcademicAdmissions": 0, "publicationAuthorized": False,
                  "status": "BSA459_TEST", "completedUtc": "2026-12-12T12:00:00+00:00"}
        with TemporaryDirectory() as temp:
            base = Path(temp)
            original = base / "last-completed.json"
            original.write_text(json.dumps(report), encoding="utf8")
            forged = {**report, "currentMainSha": "b" * 40}
            handoff_dir = base / "handoffs"
            with self.assertRaisesRegex(HandoffHold, "ORIGINAL_NATIVE_REPORT_MISMATCH"):
                record_native_event(root=Path(__file__).resolve().parents[1],
                                    handoff_dir=handoff_dir, report=forged,
                                    original_receipt=original, event="CYCLE_COMPLETED")
            self.assertFalse(handoff_dir.exists())
            good = record_native_event(root=Path(__file__).resolve().parents[1],
                                       handoff_dir=handoff_dir, report=report,
                                       original_receipt=original, event="CYCLE_COMPLETED")
            self.assertEqual(good["status"], "BSA468_NATIVE_HANDOFF_RECORDED_NO_AUTHORITY")

    def test_fixture_and_original_native_receipts_have_disjoint_causal_chains(self):
        # BSA469 / PR #312 reconciliation: a fixture never becomes a native parent.
        from scripts.bosla_bsa468_handoff_writer import record_native_event
        from scripts.bosla_bsa468_policy_admission import verify_source_policy
        root = Path(__file__).resolve().parents[1]
        with TemporaryDirectory() as temp:
            folder = Path(temp) / "handoffs"
            folder.mkdir()
            report = {"currentMainSha": MAIN_SHA, "scientificAccepted": 106,
                      "newAcademicAdmissions": 0, "publicationAuthorized": False,
                      "status": "BSA459_TEST", "completedUtc": "2026-12-12T12:00:00+00:00"}
            # A previous, possibly stale policy lineage cannot take authority.
            old = append_receipt(folder, policy_sha=POLICY_SHA,
                                 contract_sha=CONTRACT_SHA,
                                 evidence=evidence("historic-fixture"),
                                 status="HELD")
            fixture = record_native_event(root=root, handoff_dir=folder,
                                          report=report, event="CYCLE_COMPLETED")
            original = Path(temp) / "last-completed.json"
            original.write_text(json.dumps(report), encoding="utf8")
            native = record_native_event(root=root, handoff_dir=folder,
                                         report=report, event="CYCLE_COMPLETED",
                                         original_receipt=original)
            epoch = verify_source_policy(root)["policySha256"][:16]
            fv = verify_chain(folder / ("fixture-policy-" + epoch))
            nv = verify_chain(folder / ("native-policy-" + epoch))
            self.assertEqual(old["sequence"], 0)
            self.assertEqual(fixture["sequence"], 0)
            self.assertEqual(native["sequence"], 0)
            self.assertIsNone(nv["tip"]["parentSha256"])
            self.assertIsNone(fv["tip"]["parentSha256"])
            self.assertNotEqual(fv["headSha256"], nv["headSha256"])
            self.assertEqual(verify_chain(folder)["headSha256"], old["headSha256"])
            self.assertFalse(nv["tip"]["grantsOwnerAuthority"])
            self.assertFalse(nv["tip"]["grantsAcademicSigning"])

    def test_native_cycle_rejects_wrong_original_receipt_filename(self):
        from scripts.bosla_bsa468_handoff_writer import record_native_event
        root = Path(__file__).resolve().parents[1]
        with TemporaryDirectory() as temp:
            report = {"currentMainSha": MAIN_SHA, "scientificAccepted": 106,
                      "newAcademicAdmissions": 0, "publicationAuthorized": False,
                      "status": "BSA459_TEST", "completedUtc": "2026-12-12T12:00:00+00:00"}
            original = Path(temp) / "unrelated.json"
            original.write_text(json.dumps(report), encoding="utf8")
            dest = Path(temp) / "handoffs"
            with self.assertRaisesRegex(HandoffHold, "WRONG_ORIGINAL_NATIVE_CYCLE_RECEIPT"):
                record_native_event(root=root, handoff_dir=dest,
                                    report=report, event="CYCLE_COMPLETED",
                                    original_receipt=original)
            self.assertFalse(dest.exists())

    def test_missing_cycle_timestamp_never_writes_even_to_test_handoff(self):
        from scripts.bosla_bsa468_handoff_writer import record_native_event
        with TemporaryDirectory() as temp:
            folder = Path(temp) / "handoffs"
            bad = {"currentMainSha": MAIN_SHA, "scientificAccepted": 106,
                   "newAcademicAdmissions": 0, "publicationAuthorized": False,
                   "status": "UNKNOWN"}
            with self.assertRaisesRegex(HandoffHold, "TIMESTAMP_UNVERIFIED"):
                record_native_event(root=Path(__file__).resolve().parents[1],
                                    handoff_dir=folder, report=bad, event="CYCLE_COMPLETED")
            self.assertFalse(list(folder.glob("*.handoff.json")))

    def test_normal_code_entrypoints_are_wired_to_policy_and_handoff(self):
        root=Path(__file__).resolve().parents[1]
        source=(root/"scripts/bosla_bsa400_continuation_supervisor.py").read_text(encoding="utf8")
        regression=(root/"scripts/check_regression_contract.py").read_text(encoding="utf8")
        self.assertIn("verify_source_policy(ROOT)",source)
        self.assertIn("record_native_event(",source)
        self.assertIn("verify_source_policy(ROOT)",regression)


class PemFreeDevelopmentIsolationTests(unittest.TestCase):
    """BSA474: a release identity hold must not stop independent source QA."""

    def test_missing_owner_key_does_not_block_source_qa_selection(self):
        def observe(stage):
            if stage == "SOURCE":
                return {"state": "VERIFIED", "receiptSha256": "f" * 64}
            if stage == "INDEPENDENT_QA":
                return {"state": "READY", "reason": "QA can run without owner PEM"}
            self.fail("A release stage was visited before source QA was ready")

        tasks = [
            task("bsa474-protected-merge", action="PROTECTED_MERGE"),
            task("bsa474-independent-qa", action="RUN_OFFLINE_QA"),
        ]
        out = finite_bootstrap(identity(), observe, independent_tasks=tasks)
        self.assertEqual(out["phase"], "INDEPENDENT_PREINSTALL_WORK_READY")
        lane = out["nextSafeLane"]
        self.assertEqual(lane["taskId"], "bsa474-independent-qa")
        self.assertEqual(lane["action"], "RUN_OFFLINE_QA")
        self.assertFalse(lane["authorizesEffect"])
        self.assertFalse(out["protectedMainIntegrated"])
        self.assertFalse(out["codexInvoked"])
        self.assertEqual(out["newAcademicAdmissions"], 0)

    def test_source_startup_contract_does_not_require_pem_authentication(self):
        startup = (Path(__file__).resolve().parents[1] /
                   "START_HERE_BOSLA.md").read_text(encoding="utf8")
        self.assertIn("PEM-free code-development and release-gate isolation", startup)
        self.assertIn("Do not request a PEM file", startup)
        self.assertIn("hold that merge only", startup)
        self.assertIn("independent authorized source/QA task", startup)
        self.assertIn("not a source authoring prerequisite", startup)


class CorrectedContractLineageTests(unittest.TestCase):
    """Keep the corrected SHA epoch; the earlier whitespace epoch is historical."""

    def test_v1_contract_and_policy_use_corrected_causal_epoch(self):
        root = Path(__file__).resolve().parents[1]
        raw = (root / "docs/BOSLA_Three_Layer_Continuation_Contract_20261212.md").read_bytes()
        policy_raw = (root / "docs/bosla_three_layer_continuation_policy_v1.json").read_bytes()
        policy = json.loads(policy_raw)
        corrected_contract = "54440a557f38ac8bc72ea45e3c0386094898b39edb8db3feb7b26c95110e1ffd"
        corrected_policy = "275126055ebe45ae60dcda5ccf5413746a5edcdf1b0dd666130ddcb5507ee8a9"
        self.assertEqual(sha256(raw).hexdigest(), corrected_contract)
        self.assertEqual(policy["contractSha256"], corrected_contract)
        self.assertEqual(sha256(policy_raw).hexdigest(), corrected_policy)
        self.assertNotIn(b"\r\n", raw)
        self.assertTrue(policy["pendingSourceOnlyAdoption"])
        start_here = (root / "START_HERE_BOSLA.md").read_text(encoding="utf8")
        self.assertIn("native-policy-<SHA-prefix>", start_here)
        self.assertIn("session-policy-<SHA-prefix>", start_here)
        self.assertIn("Quarantine old fixture records", start_here)

    def test_historical_markdown_hard_break_epoch_cannot_replace_corrected_contract(self):
        root = Path(__file__).resolve().parents[1]
        raw = (root / "docs/BOSLA_Three_Layer_Continuation_Contract_20261212.md").read_bytes()
        policy = json.loads((root / "docs/bosla_three_layer_continuation_policy_v1.json").read_bytes())
        lines = raw.splitlines(keepends=True)
        for i in (2, 3, 4):
            self.assertTrue(lines[i].endswith(b"\n"))
            lines[i] = lines[i][:-1] + b"  \n"
        historical = b"".join(lines)
        self.assertEqual(
            sha256(historical).hexdigest(),
            "d307db0ea605ea9dc5c292a14fbfb86f2d5a5498cb1a5284eadff4223840c18f",
        )
        self.assertNotEqual(sha256(historical).hexdigest(), policy["contractSha256"])


class CanonicalWindowsPolicyTests(unittest.TestCase):
    def test_sha_pinned_governance_json_keeps_lf_on_windows(self):
        root = Path(__file__).resolve().parents[1]
        attributes = (root/".gitattributes").read_text(encoding="utf8")
        for path in ("docs/bosla_bsa443_reviewed_integration_authorization.json",
                     "docs/bosla_bsa443_reviewed_integration_pin.json",
                     "docs/bosla_bsa444_reviewed_integration_authorization.json",
                     "docs/bosla_bsa444_reviewed_integration_pin.json",
                     "docs/bosla_bsa456_owner_review_quorum_policy.json",
                     "docs/bosla_bsa456_owner_review_quorum_pin.json"):
            with self.subTest(path=path):
                self.assertIn(path + " text eol=lf", attributes)
                self.assertNotIn(b"\r\n", (root/path).read_bytes())


class AgentHeaderBackwardCompatibilityTests(unittest.TestCase):
    def test_bsa448_legacy_headless_header_stays_first(self):
        lines = (Path(__file__).resolve().parents[1] / "AGENTS.md").read_text(encoding="utf8").splitlines()
        self.assertIn("BSA448", lines[0])
        self.assertIn("EVERY authorized BOSLA development PC", lines[0])
        self.assertIn("zero popups/focus changes", lines[0])
        self.assertIn("no visible console", lines[0])
        self.assertTrue(any("BSA468" in line and "START_HERE_BOSLA.md" in line for line in lines[:3]))

class MarkdownHardBreakLintTests(unittest.TestCase):
    def test_valid_markdown_two_space_hard_break_does_not_weaken_other_lint(self):
        from scripts.lint import intentional_markdown_hard_break
        self.assertTrue(intentional_markdown_hard_break(Path("contract.md"), "Line  "))
        self.assertFalse(intentional_markdown_hard_break(Path("contract.md"), "Line   "))
        self.assertFalse(intentional_markdown_hard_break(Path("module.py"), "Line  "))
        self.assertFalse(intentional_markdown_hard_break(Path("contract.md"), "Line \t "))
        self.assertFalse(intentional_markdown_hard_break(Path("contract.md"), "Line\t"))

    def test_bsa443_policy_digest_matches_git_blob_on_windows(self):
        root = Path(__file__).resolve().parents[1]
        policy = (root / "docs/bosla_bsa443_reviewed_integration_authorization.json").read_bytes()
        pin = json.loads((root / "docs/bosla_bsa443_reviewed_integration_pin.json").read_bytes())
        self.assertEqual(sha256(policy).hexdigest(), pin["sha256"])
        self.assertNotIn(b"\r\n", policy)
        # Fault injection: a Windows CRLF rewrite invalidates the real pin.
        self.assertNotEqual(sha256(policy.replace(b"\n", b"\r\n")).hexdigest(), pin["sha256"])

if __name__ == "__main__":
    unittest.main()
