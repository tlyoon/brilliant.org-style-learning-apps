"""MCQ09 correct-answer semantics, production V36 rows and owner restart controls."""
from contextlib import redirect_stdout
from copy import deepcopy
from fractions import Fraction as F
from hashlib import sha256
from io import StringIO
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless
from unittest.mock import patch

from app_generator.runtime import v3_first_academic_proof_admission as first
from app_generator.runtime import v3_incremental_signed_science_progress as progress
from app_generator.runtime import v3_spring_buffer_explanation_meaning_academic_admission as predecessor
from app_generator.runtime import v3_spring_buffer_option_meaning_academic_admission as admission
from app_generator.runtime import v3_post_v35_semantic_task_dispatch as dispatch
from app_generator.validation import section91_spring_buffer_explanation_proof as physics
from app_generator.validation import section91_spring_buffer_option_meaning_proof as science
from app_generator.validation import section91_semantic_task_executor as executor
from app_generator.validation.malay_conservation_lexicon import ROOTS, _replace_in_malay
from scripts import auto_advance_bosla_academic_frontier as cli
from scripts import show_bosla_long_horizon as horizon
from scripts.check_regression_contract import (
    LEDGER_RE, _automatic_remedy_errors, _checkpoint_freshness_errors, _family_history_errors, _python_has_test,
)

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = {"gitHead": "a" * 40, "proposalSha256": "b" * 64}
CURRENT = {"gitHead": "c" * 40, "proposalSha256": "d" * 64}
POSITION = science._POSITION - 1
PAGES = ("Synthetic extraction boundary",)


class SpringBufferOptionMeaning(TestCase):
    def setUp(self):
        self.private = Path(self.enterContext(TemporaryDirectory(dir=ROOT)))
        self.frontier = self.private / "long-horizon-development" / admission._FRONTIER
        self.source = self.private / "synthetic-identity.bin"
        self.source.write_bytes(b"synthetic identity only")
        self.source_sha = sha256(self.source.read_bytes()).hexdigest()
        draft = json.loads((ROOT / "content/chapter-9/section-9-1/package.json").read_bytes())
        self.package = _replace_in_malay(draft, "", [], dict.fromkeys((root for root, _, _ in ROOTS), 0))
        self.raw = self.encode_candidate(self.package)
        self.assertEqual(sha256(self.raw).hexdigest(), science._CANDIDATE_SHA)
        self.candidate = self.private / "candidate.json"
        self.candidate.write_bytes(self.raw)
        self.anchor = {"activityId": science._ACTIVITY, "physicalPage": 1, "passageSha256": "e" * 64,
                       "uniquePagePassageLocated": True}
        for module in (science, physics, executor, dispatch, first, admission):
            self.enterContext(patch.object(module, "_SOURCE_SHA", self.source_sha))
        self.enterContext(patch.object(physics, "_source_axioms", return_value=dict.fromkeys((
            "third law", "kinetic energy can transform", "only one type of linear momentum",
            "time rate of change of the linear momentum",
            "defined to be the product of the mass and velocity",
        ), 3)))
        self.extract = self.enterContext(patch.object(physics, "extract_pages", return_value=PAGES))
        self.enterContext(patch.object(physics, "_source_activity_anchors", return_value=[self.anchor] * 18))

    @staticmethod
    def encode_candidate(package):
        return (json.dumps(package, ensure_ascii=False, indent=2) + "\n").encode("utf8")

    def prove(self):
        return science.independently_prove_spring_buffer_option_meaning(
            source_pdf=self.source, candidate_path=self.candidate,
        )

    def test_complete_answer_distinguishes_spring_work_from_rail_impulse(self):
        proof = self.prove()
        self.assertEqual((proof["kind"], proof["surfacePath"], proof["optionId"]),
                         (science._KIND, science._SURFACE, science._OPTION))
        self.assertFalse(proof["academicTaskAccepted"])
        self.assertEqual(proof["localeMeanings"], dict.fromkeys(("en", "ms", "zh"), proof["derivedMeaning"]))
        self.assertTrue(all(proof["derivedMeaning"].values()))
        models = proof["exactModels"]
        fixed, reversed_case, softer, elastic, damped = (
            models[name] for name in ("fixedRail", "reversedApproach", "softerSpring", "freeElasticRail", "freeDampedRail")
        )
        self.assertEqual(fixed["springPotentialEnergy"], "6")
        self.assertEqual(fixed["springWorkOnPod"], "-6")
        self.assertEqual(fixed["podMomentumAtCompression"], "0")
        self.assertEqual(fixed["contactImpulseOnRailSystem"], "6")
        self.assertEqual(reversed_case["contactImpulseOnRailSystem"], "-6")
        self.assertEqual(reversed_case["springPotentialEnergy"], "6")
        self.assertEqual(softer["maximumCompressionSquared"], "4")
        self.assertEqual(softer["contactImpulseOnRailSystem"], "6")
        self.assertEqual(elastic["podMomentumAtCompression"], ["6/5", "0"])
        self.assertEqual(elastic["motion"]["particleMomentumChanges"], [["-9/5", "0"], ["9/5", "0"]])
        self.assertEqual(damped["motion"]["particleMomentumChanges"], elastic["motion"]["particleMomentumChanges"])
        self.assertEqual(damped["dissipatedInternalEnergy"], "81/100")

    def test_rehashed_answer_mutations_fail_in_each_locale(self):
        for locale, before, after in (
            ("en", "Kinetic energy transforms", "Linear momentum transforms"),
            ("en", "transferred to the guide", "transferred from the guide"),
            ("en", "through contact forces", "through energy conversion"),
            ("ms", "keupayaan kenyal", "terma"),
            ("ms", "tidak boleh bertukar", "boleh bertukar"),
            ("ms", "dipindahkan ke sistem", "dipindahkan dari sistem"),
            ("zh", "储存在弹簧中", "储存在导轨中"),
            ("zh", "弹性势能", "热能"),
            ("zh", "通过接触力", "通过能量转化"),
        ):
            with self.subTest(locale=locale, mutation=after):
                package = deepcopy(self.package)
                labels = package["activities"][POSITION]["answerKey"]["options"][0]["label"]
                self.assertIn(before, labels[locale])
                labels[locale] = labels[locale].replace(before, after)
                raw = self.encode_candidate(package)
                self.candidate.write_bytes(raw)
                with self.assertRaisesRegex(ValueError, "EXACT_SERWAY_AND_V20_REQUIRED"):
                    self.prove()
                with (patch.object(science, "_CANDIDATE_SHA", sha256(raw).hexdigest()),
                      self.assertRaisesRegex(ValueError, "OPTION_MEANING_DISAGREES_WITH_SPRING_STORAGE_AND_RAIL_IMPULSE")):
                    self.prove()
        labels = self.package["activities"][POSITION]["answerKey"]["options"][0]["label"]
        with self.assertRaisesRegex(ValueError, "COMPLETE_SPRING_BUFFER_OPTION_LOCALES_REQUIRED"):
            science._parse_meanings({key: labels[key] for key in ("en", "ms")})
        with self.assertRaisesRegex(ValueError, "UNSUPPORTED_COMPLETE_SPRING_BUFFER_OPTION"):
            science._parse_meanings({**labels, "en": labels["en"] + " The pod retains all momentum."})
        self.extract.assert_not_called()

    def test_correct_option_binding_and_whole_candidate_task_identity(self):
        original = self.prove()
        changed = deepcopy(self.package)
        changed["activities"][0]["prompt"]["en"] += " Independent fixture change."
        raw = self.encode_candidate(changed)
        self.candidate.write_bytes(raw)
        with self.assertRaisesRegex(ValueError, "EXACT_SERWAY_AND_V20_REQUIRED"):
            self.prove()
        with (patch.object(science, "_CANDIDATE_SHA", sha256(raw).hexdigest()),
              patch.object(physics, "_CANDIDATE_SHA", sha256(raw).hexdigest())):
            rebound = self.prove()
        self.assertEqual(rebound["surfaceSha256"], original["surfaceSha256"])
        self.assertNotEqual(rebound["taskId"], original["taskId"])
        key = changed["activities"][POSITION]["answerKey"]
        key["correct"] = key["options"][1]["id"]
        raw = self.encode_candidate(changed)
        self.candidate.write_bytes(raw)
        with (patch.object(science, "_CANDIDATE_SHA", sha256(raw).hexdigest()),
              self.assertRaisesRegex(ValueError, "FROZEN_CORRECT_SPRING_BUFFER_OPTION_REQUIRED")):
            self.prove()

    def test_impulse_fault_and_original_source_changes_fail_closed(self):
        fixed_rail = science._fixed_rail_compression

        def delete_rail_impulse(*args):
            return {**fixed_rail(*args), "contactImpulseOnRailSystem": "0"}

        with (patch.object(science, "_fixed_rail_compression", side_effect=delete_rail_impulse),
              self.assertRaisesRegex(ValueError, "MOMENTUM_TRANSFER_AND_ELASTIC_STORAGE_CONTROLS_FAILED")):
            self.prove()
        self.extract.assert_not_called()
        with (patch.object(physics, "_source_axioms", return_value={}),
              self.assertRaisesRegex(ValueError, "ORIGINAL_ENERGY_MOMENTUM_PREMISES_MISSING")):
            self.prove()
        with (patch.object(physics, "_source_activity_anchors", return_value=[{}] * 18),
              self.assertRaisesRegex(ValueError, "ORIGINAL_SOURCE_ANCHOR_MISSING")):
            self.prove()

        def change_original(path):
            path.write_bytes(b"changed synthetic identity")
            return PAGES

        with (patch.object(physics, "extract_pages", side_effect=change_original),
              self.assertRaisesRegex(ValueError, "SOURCE_CHANGED_DURING_EXTRACTION")):
            self.prove()
        with self.assertRaisesRegex(ValueError, "EXACT_SERWAY_AND_V20_REQUIRED"):
            self.prove()

    def install_v36(self, ready, replace_option):
        folder = self.private / "owner-five-stage-completion" / ready["gitHead"] / ready["proposalSha256"]
        folder.mkdir(parents=True)
        (folder / dispatch._CANDIDATE).write_bytes(self.raw)
        v35 = admission._v6_checkpoint(folder / dispatch._V35, {
            **ready, "status": dispatch._STATUS35, "sourceSha256": self.source_sha,
            "revisedCandidateSha256": science._CANDIDATE_SHA, "trilingualPromptRoleCuesChecked": 27,
            "trilingualFirstItemRoleCuesChecked": 27, "fullAcademicPASS": 0, "publicationAuthorized": False,
        })

        def audited_rows(**kwargs):
            evidence = executor.audit_semantic_backlog(**kwargs)
            rows = evidence["activityEvidenceRows"][POSITION]["evidenceRows"]
            option, = (row for row in rows if row["taskId"] == self.option_id)
            self.assertNotIn("surfacePath", option)
            if replace_option:
                explanation, = (row for row in rows if row["taskId"] == self.explanation_id)
                self.assertEqual(explanation["kind"], option["kind"])
                if replace_option == "duplicate":
                    explanation.update(option)
                else:
                    option["taskId"] = explanation["taskId"]
                evidence["activityEvidenceRowsSha256"] = science._digest(evidence["activityEvidenceRows"])
            return evidence

        with (patch.object(dispatch, "_preflight", return_value=(folder, None, None, None, None)),
              patch.object(dispatch, "audit_semantic_backlog", side_effect=audited_rows)):
            v36 = dispatch.run_post_v35_semantic_task_dispatch(ROOT, self.private, ready, {}, {}, {}, v35)
        audit = admission._v6_checkpoint(folder / admission._REGISTRY_RECEIPT, {
            **ready, "status": admission._REGISTRY_STATUS, "publicationAuthorized": False,
            "independentlyPreviouslyAcceptedAcademicTasks": 2,
            "sourceBoundRegistryAudit": {"signedV36Sha256": v36["integritySha256"]},
        })
        checkpoint = {
            **ready, "sourceSha256": self.source_sha, "candidateSha256": science._CANDIDATE_SHA,
            "academicAcceptedProofTaskCount": 0, "fullSemanticProofTasksStillOpen": 429,
            "completeAcademicProofGatesStillOpen": 90, "signedV36ReceiptSha256": v36["integritySha256"],
        }
        event = self.frontier.parent / ready["gitHead"] / ready["proposalSha256"] / first._EVENT
        event.parent.mkdir(parents=True)
        admission._v6_checkpoint(event, checkpoint)
        return folder, checkpoint, audit

    def prepare_signed_inputs(self, *, replace_origin=False, replace_current=False):
        self.option_id = self.prove()["taskId"]
        (self.private / first._SOURCE_BINDING).write_text(json.dumps({"sourcePdf": str(self.source)}), encoding="utf8")
        tasks = science.plan_full_semantic_proofs(package=self.package, source_sha256=self.source_sha)["tasks"]
        a1 = next(row["taskId"] for row in tasks if row["activityId"] == "act-mcq-01-vector-nature"
                  and row["kind"] == "MCQ_DISTRACTOR_SCIENCE")
        self.explanation_id, = (row["taskId"] for row in tasks if row["activityId"] == science._ACTIVITY
                                and row["kind"] == science._KIND and row["surfacePath"] == "explanation")
        self.enterContext(patch.object(first, "_ID", a1))
        with (patch.object(executor, "_source_axioms", return_value=dict.fromkeys(map(str, range(9)), 1)),
              patch.object(executor, "extract_pages", return_value=PAGES),
              patch.object(executor, "_source_activity_anchors", return_value=[self.anchor] * 18)):
            self.folder, self.origin, audit = self.install_v36(ORIGIN, replace_origin)
            _, self.current, _ = self.install_v36(CURRENT, replace_current)
        self.ready = self.origin
        for module in (first, admission, progress):
            self.enterContext(patch.object(module, "read_long_horizon_development", side_effect=lambda _: self.ready))
        self.prior = {
            "status": "SYNTHETIC_A65_REVERIFIED",
            "acceptedAcademicTaskIds": [*(f"{i:064x}" for i in range(63)), self.explanation_id],
            "independentlyAcceptedAcademicTasks": 64, "fullAcademicTasksStillOpen": 365,
            "springBufferExplanationMeaningReceiptSha256": "f" * 64, "completeAcademicProofGatesStillOpen": 90,
            "fullAcademicActivityPASS": 0, "publicationAuthorized": False, "newProviderCalls": 0,
        }
        for module in (admission, predecessor):
            self.enterContext(patch.object(module, "verify_spring_buffer_explanation_meaning_across_git_heads",
                                         side_effect=lambda **_: {**self.prior, "currentGitHead": self.ready["gitHead"]}))
        self.enterContext(patch.object(admission, "verify_registry_audit", return_value={
            "gitHead": ORIGIN["gitHead"], "independentlyAcceptedAcademicTasks": 2,
            "signedV36Sha256": self.origin["signedV36ReceiptSha256"], "registryReceiptSha256": audit["integritySha256"],
        }))

    def reconcile(self):
        return progress.reconcile_independent_science(
            private=self.private, state={}, head=self.ready["gitHead"], now="2026-11-30T00:00:00+00:00", cycle=1,
        )

    def test_interrupted_receipt_write_and_read_only_cross_head_reproof(self):
        self.prepare_signed_inputs()
        receipt_path = self.folder / admission._RECEIPT
        write = admission._v6_checkpoint

        def interrupt(path, body):
            if path == self.frontier:
                raise OSError("synthetic interruption")
            return write(path, body)

        with (patch.object(admission, "_v6_checkpoint", side_effect=interrupt),
              self.assertRaisesRegex(OSError, "synthetic interruption")):
            admission.admit_spring_buffer_option_meaning(private=self.private)
        self.assertFalse(self.frontier.exists())
        before = receipt_path.read_bytes()
        self.assertLessEqual(len(before), 12000)
        accepted = admission.admit_spring_buffer_option_meaning(private=self.private)
        self.assertEqual(accepted["acceptedAcademicTaskIds"], [*self.prior["acceptedAcademicTaskIds"], self.option_id])
        self.ready = self.current
        with (patch.object(admission, "_v6_checkpoint", side_effect=AssertionError("readback wrote evidence")),
              patch.object(admission, "_original_proof", wraps=admission._original_proof) as prove):
            carried = admission.admit_spring_buffer_option_meaning(private=self.private)
        self.assertTrue(carried["carriedAcrossGitHead"])
        self.assertEqual([(call.kwargs["ready"], call.kwargs["historical"]) for call in prove.call_args_list],
                         [(ORIGIN, True), (CURRENT, False)])
        self.assertEqual(receipt_path.read_bytes(), before)
        self.assertEqual((self.reconcile()["acceptedCount"], carried["fullAcademicTasksStillOpen"]), (65, 364))

    def test_signed_explanation_row_cannot_authorize_option_equivalence(self):
        self.prepare_signed_inputs(replace_origin=True)
        with self.assertRaisesRegex(ValueError, "V36_SPRING_BUFFER_OPTION_MEANING_TASK_NOT_REPROVEN"):
            admission.admit_spring_buffer_option_meaning(private=self.private)
        self.assertFalse((self.folder / admission._RECEIPT).exists())
        self.assertFalse(self.frontier.exists())

    def test_signed_duplicate_option_rows_do_not_authorize_admission(self):
        self.prepare_signed_inputs(replace_origin="duplicate")
        with self.assertRaisesRegex(ValueError, "V36_SPRING_BUFFER_OPTION_MEANING_TASK_NOT_REPROVEN"):
            admission.admit_spring_buffer_option_meaning(private=self.private)
        self.assertFalse((self.folder / admission._RECEIPT).exists())

    def test_invalid_current_partition_preserves_reverified_a65(self):
        self.prepare_signed_inputs(replace_current=True)
        admission.admit_spring_buffer_option_meaning(private=self.private)
        self.ready = self.current
        self.frontier.with_name(predecessor._FRONTIER).write_text("synthetic predecessor", encoding="utf8")
        result = self.reconcile()
        self.assertEqual((result["acceptedCount"], result["pendingCount"]), (64, 365))
        self.assertEqual(result["higherFrontiersQuarantined"], [{"count": 65, "class": "ValueError"}])

    def test_resealed_model_digest_is_rejected_by_source_reproof(self):
        self.prepare_signed_inputs()
        admission.admit_spring_buffer_option_meaning(private=self.private)
        path = self.folder / admission._RECEIPT
        forged = json.loads(path.read_bytes())
        forged["newMeaningProof"]["exactModelsSha256"] = "0" * 64
        del forged["integritySha256"]
        forged["integritySha256"] = science._digest(forged)
        path.write_text(json.dumps(forged), encoding="utf8")
        with self.assertRaisesRegex(ValueError, "SIGNED_SPRING_BUFFER_OPTION_MEANING_CHANGED"):
            admission.verify_spring_buffer_option_meaning_across_git_heads(private=self.private)

    def test_cli_requires_a66_readback_and_horizon_requires_a65_chain(self):
        self.prepare_signed_inputs()
        claimed = {"currentGitHead": ORIGIN["gitHead"], "academicProofTasksAccepted": 65, "fullAcademicProofTasksStillOpen": 364}
        with (patch.dict(os.environ, {"LOCALAPPDATA": str(self.private)}),
              patch.object(cli, "advance_all_eligible_academic_actions", return_value=claimed),
              patch("app_generator.runtime.v3_long_horizon_development.read_long_horizon_development", return_value=self.origin),
              patch.object(cli, "verify_spring_buffer_option_meaning_across_git_heads",
                           side_effect=lambda **_: admission.verify_spring_buffer_option_meaning_across_git_heads(private=self.private)),
              redirect_stdout(StringIO()) as output):
            self.assertEqual(cli.main([]), 2)
            self.assertFalse(json.loads(output.getvalue())["academicAcceptanceAdvanced"])
            with (patch.dict(self.prior, {"springBufferExplanationMeaningReceiptSha256": ""}),
                  self.assertRaisesRegex(ValueError, "SIGNED_A65_PREDECESSOR_RECEIPT_REQUIRED")):
                admission.admit_spring_buffer_option_meaning(private=self.private)
            accepted = admission.admit_spring_buffer_option_meaning(private=self.private)
            output.seek(0)
            output.truncate()
            self.assertEqual(cli.main([]), 0)
            self.assertEqual(json.loads(output.getvalue()), claimed)
        private = self.private / "Microvid" / "BoslaV3ReviewYoga6"
        frontier = private / "long-horizon-development" / admission._FRONTIER
        frontier.parent.mkdir(parents=True)
        frontier.write_bytes(self.frontier.read_bytes())
        checkpoint = {
            **self.origin, "consecutiveZeroProofCodeHeads": 0, "nextUnfinishedDevelopmentAction": "TEST",
            "nextActionStatus": "TEST", "sourceFreeRecoveryMayContinue": True,
            "unboundedCodeWritingAgentConfiguredHere": False, "publicationAuthorized": False,
        }
        with (patch.dict(os.environ, {"LOCALAPPDATA": str(self.private)}),
              patch.object(horizon, "read_long_horizon_development", return_value=checkpoint),
              patch.object(horizon, "verify_spring_buffer_option_meaning_across_git_heads", return_value=accepted),
              redirect_stdout(StringIO()) as output):
            self.assertEqual(horizon.main(), 2)
        self.assertEqual(json.loads(output.getvalue())["status"], "BOSLA_SPRING_BUFFER_OPTION_MEANING_FRONTIER_UNTRUSTED")

    def test_recurrence_contract_covers_normal_dispatch(self):
        entries = json.loads((ROOT / "docs/recurrence_registry.json").read_bytes())["incidents"]
        index, = (i for i, entry in enumerate(entries) if entry["id"] == "BSA-20261130-352")
        entry = entries[index]
        ledger = (ROOT / "docs/FAILURE_TO_FIX_LEDGER.md").read_text(encoding="utf8")
        self.assertEqual(LEDGER_RE.findall(ledger).count(entry["id"]), 1)
        self.assertEqual(_family_history_errors(entry, entry["id"], {row["id"]: row for row in entries[:index]}), [])
        self.assertEqual(_automatic_remedy_errors(entry, entry["id"], ROOT), [])
        for case in entry["regressions"]:
            self.assertTrue(_python_has_test((ROOT / case["path"]).read_text(encoding="utf8"), case["marker"]))
        checkpoint = (ROOT / "docs/CONTINUATION_CHECKPOINT_LATEST.md").read_text(encoding="utf8")
        self.assertEqual(_checkpoint_freshness_errors(checkpoint, entries), [])


@skipUnless(os.name == "nt" and os.environ.get("BOSLA_OWNER_ACADEMIC_TESTS") == "1",
            "Original Serway and signed ninth V36 partition are owner-only")
class OwnerSpringBufferOptionMeaning(TestCase):
    def test_original_serway_and_signed_ninth_partition_reprove_spring_buffer_option_meaning(self):
        private = Path(os.environ["LOCALAPPDATA"]) / "Microvid" / "BoslaV3ReviewYoga6"
        checkpoint = admission.read_long_horizon_development(private)
        ready = {key: checkpoint[key] for key in ("gitHead", "proposalSha256")}
        _, v36, partition, proof = admission._original_proof(private=private, ready=ready, historical=False)
        self.assertEqual(v36["integritySha256"], checkpoint["signedV36ReceiptSha256"])
        self.assertEqual(proof["sourceSha256"], science._SOURCE_SHA)
        self.assertEqual(proof["candidateSha256"], science._CANDIDATE_SHA)
        self.assertEqual((proof["kind"], proof["surfacePath"]), (science._KIND, science._SURFACE))
        self.assertEqual(proof["localeMeanings"], dict.fromkeys(("en", "ms", "zh"), proof["derivedMeaning"]))
        self.assertFalse(proof["academicTaskAccepted"])
        self.assertEqual(sum(row["taskId"] == proof["taskId"] for row in partition["activity"]["evidenceRows"]), 1)
