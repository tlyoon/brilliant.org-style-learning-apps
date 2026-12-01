"""MCQ01 full-clause equivalence, signed V36 integration, and owner reproof."""
from contextlib import redirect_stdout
from copy import deepcopy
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
from app_generator.runtime import v3_long_horizon_development as horizon
from app_generator.runtime import v3_mechanics_models_explanation_academic_admission as predecessor
from app_generator.runtime import v3_post_v35_semantic_task_dispatch as dispatch
from app_generator.runtime import v3_vector_option_meaning_academic_admission as admission
from app_generator.validation import section91_semantic_task_executor as executor
from app_generator.validation import section91_vector_option_meaning_proof as science
from app_generator.validation.malay_conservation_lexicon import ROOTS, _replace_in_malay
from scripts import auto_advance_bosla_academic_frontier as cli
from scripts.check_regression_contract import _automatic_remedy_errors, _checkpoint_freshness_errors

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = {"gitHead": "a" * 40, "proposalSha256": "b" * 64}
CURRENT = {"gitHead": "c" * 40, "proposalSha256": "d" * 64}


class VectorOptionMeaning(TestCase):
    def setUp(self):
        self.private = Path(self.enterContext(TemporaryDirectory(dir=ROOT)))
        self.source = self.private / "synthetic-source-identity.bin"
        self.source.write_bytes(b"synthetic source identity sentinel")
        self.source_sha = sha256(self.source.read_bytes()).hexdigest()
        sample = json.loads((ROOT / "content/chapter-9/section-9-1/package.json").read_bytes())
        self.package = _replace_in_malay(sample, "", [], {root: 0 for root, _, _ in ROOTS})
        self.raw = (json.dumps(self.package, ensure_ascii=False, indent=2) + "\n").encode("utf8")
        self.assertEqual(sha256(self.raw).hexdigest(), science._CANDIDATE_SHA)
        self.candidate = self.private / "candidate.json"
        self.candidate.write_bytes(self.raw)
        self.enterContext(patch.object(science, "_SOURCE_SHA", self.source_sha))
        self.axioms = self.enterContext(patch.object(science, "_source_axioms",
                                                   return_value=dict.fromkeys(science._PREMISES, 1)))
        self.pages = self.enterContext(patch.object(science, "extract_pages", return_value=("", "", "")))
        self.anchor = {"activityId": science._ACTIVITY, "physicalPage": 1, "passageSha256": "e" * 64,
                       "uniquePagePassageLocated": True}
        self.anchor_reader = self.enterContext(patch.object(science, "_source_activity_anchors",
                                                           return_value=[self.anchor]))
        self.frontier = self.private / "long-horizon-development" / admission._FRONTIER

    def prove(self):
        return science.independently_prove_vector_option_meaning(source_pdf=self.source, candidate_path=self.candidate)

    def test_full_option_semantics_and_independent_vector_controls(self):
        proof = self.prove()
        self.assertEqual(proof["kind"], "TRILINGUAL_MEANING_EQUIVALENCE")
        self.assertEqual(proof["surfacePath"], "answerKey/options/0/label")
        expected = dict.fromkeys(("equal_magnitude", "opposite_direction", "causal", "vector", "along_velocity"), True)
        self.assertEqual(proof["localeMeanings"], dict.fromkeys(("en", "ms", "zh"), expected))
        models = proof["exactVectorModels"]
        self.assertEqual(models["opposed"]["momentumVectors"], [["6/5", "8/5"], ["-6/5", "-8/5"]])
        self.assertEqual(models["obliqueOpposed"]["momentumVectors"], [["-5/3", "4"], ["5/3", "-4"]])
        self.assertFalse(models["unequalMass"]["equal_magnitude"])
        self.assertTrue(models["unequalMass"]["opposite_direction"])
        self.assertTrue(models["sameDirection"]["equal_magnitude"])
        self.assertFalse(models["sameDirection"]["opposite_direction"])
        self.assertFalse(proof["academicTaskAccepted"])

    def test_semantic_mutations_fail_even_with_recomputed_candidate_pin(self):
        variants = (
            ("en", "equal momentum magnitudes", "different momentum magnitudes", "equal_magnitude"),
            ("ms", "arah yang bertentangan", "arah yang sama", "opposite_direction"),
            ("zh", "因为", "虽然", "causal"),
            ("ms", "vektor", "skalar", "vector"),
            ("zh", "速度方向一致", "速度方向垂直", "along_velocity"),
            ("en", "velocity.", "velocity. They have identical momentum vectors.", None),
            ("zh", "其方向与速度方向一致", "其方向与另一架无人机的速度方向一致", None),
        )
        for locale, old, new, clause in variants:
            with self.subTest(locale=locale, clause=clause):
                package = deepcopy(self.package)
                labels = package["activities"][0]["answerKey"]["options"][0]["label"]
                self.assertIn(old, labels[locale])
                labels[locale] = labels[locale].replace(old, new)
                changed = json.dumps(package).encode("utf8")
                self.candidate.write_bytes(changed)
                with self.assertRaisesRegex(ValueError, "EXACT_SERWAY_AND_V20_REQUIRED"):
                    self.prove()
                error = "OPTION_MEANING_DISAGREES" if clause else "UNSUPPORTED_COMPLETE_OPTION_MEANING"
                if clause:
                    self.assertFalse(science._parse_meanings(labels)[locale][clause])
                with (patch.object(science, "_CANDIDATE_SHA", sha256(changed).hexdigest()),
                      self.assertRaisesRegex(ValueError, error)):
                    self.prove()

    def test_required_source_premises_and_mutation_during_extraction(self):
        with patch.object(science, "_SOURCE_SHA", admission._SOURCE_SHA):
            with self.assertRaisesRegex(ValueError, "EXACT_SERWAY_AND_V20_REQUIRED"):
                self.prove()
        self.axioms.assert_not_called()
        for premise in science._PREMISES:
            with self.subTest(premise=premise):
                self.axioms.return_value = {key: 1 for key in science._PREMISES if key != premise}
                with self.assertRaisesRegex(ValueError, "ORIGINAL_VECTOR_PREMISES_REQUIRED"):
                    self.prove()
        self.axioms.return_value = dict.fromkeys(science._PREMISES, 1)
        with patch.dict(self.anchor, {"physicalPage": 0}):
            with self.assertRaisesRegex(ValueError, "ORIGINAL_OPTION_SOURCE_ANCHOR_REQUIRED"):
                self.prove()
        for path in (self.source, self.candidate):
            with self.subTest(file=path.name):
                original = path.read_bytes()

                def change_during_extraction(_):
                    path.write_bytes(b"changed during extraction")
                    return "", "", ""

                self.pages.side_effect = change_during_extraction
                with self.assertRaisesRegex(ValueError, "SOURCE_OR_CANDIDATE_CHANGED_DURING_PROOF"):
                    self.prove()
                path.write_bytes(original)

    def install_v36(self, ready, mutate_rows=None):
        folder = self.private / "owner-five-stage-completion" / ready["gitHead"] / ready["proposalSha256"]
        folder.mkdir(parents=True)
        (folder / dispatch._CANDIDATE).write_bytes(self.raw)
        v35 = admission._v6_checkpoint(folder / dispatch._V35, {
            **ready, "status": dispatch._STATUS35, "sourceSha256": self.source_sha,
            "revisedCandidateSha256": science._CANDIDATE_SHA, "trilingualPromptRoleCuesChecked": 27,
            "trilingualFirstItemRoleCuesChecked": 27, "fullAcademicPASS": 0, "publicationAuthorized": False,
        })

        def build_rows(**kwargs):
            result = executor.audit_semantic_backlog(**kwargs)
            rows = result["activityEvidenceRows"][0]["evidenceRows"]
            option_row, = (row for row in rows if row["taskId"] == self.task["taskId"])
            self.assertNotIn("surfacePath", option_row)
            if mutate_rows:
                mutate_rows(rows, option_row)
                first_activity = result["activityEvidenceRows"][0]
                first_activity["taskCount"] = len(rows)
                result["activityEvidenceRowsSha256"] = science._digest(result["activityEvidenceRows"])
            return result

        with (patch.object(dispatch, "_preflight", return_value=(folder, None, None, None, None)),
              patch.object(dispatch, "audit_semantic_backlog", side_effect=build_rows)):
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

    def prepare_signed_inputs(self, mutate_rows=None):
        self.task = self.prove()
        (self.private / first._SOURCE_BINDING).write_text(json.dumps({"sourcePdf": str(self.source)}), encoding="utf8")
        queue = science.plan_full_semantic_proofs(package=self.package, source_sha256=self.source_sha)["tasks"]
        a1 = next(row["taskId"] for row in queue if row["activityId"] == science._ACTIVITY
                  and row["kind"] == "MCQ_DISTRACTOR_SCIENCE")
        self.enterContext(patch.object(first, "_ID", a1))
        for module in (executor, dispatch, first, admission):
            self.enterContext(patch.object(module, "_SOURCE_SHA", self.source_sha))
        with (patch.object(executor, "_source_axioms", return_value=dict.fromkeys(map(str, range(9)), 1)),
              patch.object(executor, "extract_pages", return_value=("", "", "")),
              patch.object(executor, "_source_activity_anchors", return_value=[self.anchor] * 18)):
            self.folder, self.origin, audit = self.install_v36(ORIGIN, mutate_rows)
            _, self.current, _ = self.install_v36(CURRENT)
        self.ready = self.origin
        for module in (first, admission, horizon, progress):
            self.enterContext(patch.object(module, "read_long_horizon_development", side_effect=lambda _: self.ready))
        self.prior = {
            "status": "TEST_A44_REVERIFIED", "acceptedAcademicTaskIds": [f"{i:064x}" for i in range(43)],
            "independentlyAcceptedAcademicTasks": 43, "fullAcademicTasksStillOpen": 386,
            "mechanicsModelsExplanationReceiptSha256": "f" * 64, "completeAcademicProofGatesStillOpen": 90,
            "fullAcademicActivityPASS": 0, "publicationAuthorized": False, "newProviderCalls": 0,
        }
        self.predecessor_read = self.enterContext(patch.object(admission, "verify_mechanics_models_explanation_across_git_heads",
            side_effect=lambda **_: {**self.prior, "currentGitHead": self.ready["gitHead"]}))
        self.enterContext(patch.object(admission, "verify_registry_audit", return_value={
            "gitHead": ORIGIN["gitHead"], "independentlyAcceptedAcademicTasks": 2,
            "signedV36Sha256": self.origin["signedV36ReceiptSha256"], "registryReceiptSha256": audit["integritySha256"],
        }))

    def test_production_v36_row_survives_interruption_and_reproves_both_heads(self):
        self.prepare_signed_inputs()
        seal = admission._v6_checkpoint

        def interrupt(path, body):
            if path == self.frontier:
                raise OSError("injected interruption")
            return seal(path, body)

        with (patch.object(admission, "_v6_checkpoint", side_effect=interrupt), self.assertRaises(OSError)):
            admission.admit_vector_option_meaning(private=self.private)
        receipt = self.folder / admission._RECEIPT
        before = receipt.read_bytes()
        self.assertFalse(self.frontier.exists())
        accepted = admission.admit_vector_option_meaning(private=self.private)
        self.assertEqual(accepted["acceptedAcademicTaskIds"], [*self.prior["acceptedAcademicTaskIds"], self.task["taskId"]])
        self.ready = self.current
        with (patch.object(admission, "_v6_checkpoint", side_effect=AssertionError("restart wrote a receipt")),
              patch.object(admission, "_bound_inputs", wraps=first._bound_inputs) as bound):
            carried = admission.admit_vector_option_meaning(private=self.private)
        self.assertTrue(carried["carriedAcrossGitHead"])
        self.assertEqual(carried["acceptedAcademicTaskIds"], accepted["acceptedAcademicTaskIds"])
        self.assertEqual([call.kwargs["allow_historical"] for call in bound.call_args_list], [True, False])
        self.anchor_reader.side_effect = [[self.anchor], [{**self.anchor, "passageSha256": "7" * 64}]]
        with self.assertRaisesRegex(ValueError, "CHANGED_ACROSS_CODE_HEADS"):
            admission.verify_vector_option_meaning_across_git_heads(private=self.private)
        self.assertEqual(receipt.read_bytes(), before)

    def test_signed_wrong_row_cannot_create_receipt(self):
        self.prepare_signed_inputs(lambda _, row: row.update(surfaceSha256="7" * 64))
        with self.assertRaisesRegex(ValueError, "V36_VECTOR_OPTION_MEANING_TASK_NOT_REPROVEN"):
            admission.admit_vector_option_meaning(private=self.private)
        self.assertFalse(self.frontier.exists())
        self.assertFalse((self.folder / admission._RECEIPT).exists())

    def test_predecessor_digest_and_resealed_meaning_are_independently_checked(self):
        self.prepare_signed_inputs()
        receipt = self.folder / admission._RECEIPT
        with patch.dict(self.prior, {"mechanicsModelsExplanationReceiptSha256": "unknown"}):
            with self.assertRaisesRegex(ValueError, "SIGNED_A44_PREDECESSOR_RECEIPT_REQUIRED"):
                admission.admit_vector_option_meaning(private=self.private)
        self.assertFalse(receipt.exists())
        admission.admit_vector_option_meaning(private=self.private)
        forged = json.loads(receipt.read_bytes())
        forged["newMeaningProof"]["localeMeanings"]["ms"]["opposite_direction"] = False
        del forged["integritySha256"]
        forged["integritySha256"] = science._digest(forged)
        receipt.write_text(json.dumps(forged), encoding="utf8")
        with self.assertRaisesRegex(ValueError, "SIGNED_VECTOR_OPTION_MEANING_CHANGED"):
            admission.verify_vector_option_meaning_across_git_heads(private=self.private)

    def test_owner_cli_rejects_unverified_result_and_progress_preserves_a44(self):
        self.prepare_signed_inputs()
        result = {"currentGitHead": ORIGIN["gitHead"], "academicProofTasksAccepted": 44, "fullAcademicProofTasksStillOpen": 385}
        with (patch.dict(os.environ, {"LOCALAPPDATA": str(self.private)}),
              patch.object(cli, "advance_all_eligible_academic_actions", return_value=result),
              patch.object(cli, "verify_vector_option_meaning_across_git_heads",
                           side_effect=lambda **_: admission.verify_vector_option_meaning_across_git_heads(private=self.private)),
              redirect_stdout(StringIO()) as output):
            self.assertEqual(cli.main([]), 2)
            self.assertFalse(json.loads(output.getvalue())["academicAcceptanceAdvanced"])
            admission.admit_vector_option_meaning(private=self.private)
            output.seek(0)
            output.truncate()
            self.assertEqual(cli.main([]), 0)
            self.assertEqual(json.loads(output.getvalue()), result)
        self.frontier.write_text("corrupted synthetic frontier", encoding="utf8")
        self.frontier.with_name(predecessor._FRONTIER).write_text("synthetic A44 frontier", encoding="utf8")
        with patch.object(predecessor, "verify_mechanics_models_explanation_across_git_heads", self.predecessor_read):
            recovered = progress.reconcile_independent_science(
                private=self.private, state={}, head=ORIGIN["gitHead"], now="2026-11-29T00:00:00+00:00", cycle=1,
            )
        self.assertEqual(recovered["acceptedCount"], 43)
        self.assertEqual(recovered["higherFrontiersQuarantined"], [{"count": 44, "class": "ValueError"}])

    def test_active_registry_entry_has_executable_dispatch(self):
        registry = json.loads((ROOT / "docs/recurrence_registry.json").read_bytes())
        entry, = (row for row in registry["incidents"] if row["id"] == "BSA-20261129-331")
        self.assertEqual(_automatic_remedy_errors(entry, entry["id"], ROOT), [])
        checkpoint = (ROOT / "docs/CONTINUATION_CHECKPOINT_LATEST.md").read_text(encoding="utf8")
        self.assertEqual(_checkpoint_freshness_errors(checkpoint, registry["incidents"]), [])


@skipUnless(os.name == "nt" and os.environ.get("BOSLA_OWNER_ACADEMIC_TESTS") == "1",
            "Original Serway and signed first V36 partition are owner-only")
class OwnerVectorOptionMeaning(TestCase):
    def test_original_serway_and_signed_first_partition_reprove_correct_option(self):
        private = Path(os.environ["LOCALAPPDATA"]) / "Microvid" / "BoslaV3ReviewYoga6"
        checkpoint = admission.read_long_horizon_development(private)
        ready = {key: checkpoint[key] for key in ("gitHead", "proposalSha256")}
        _, v36, _, proof = admission._original_proof(private=private, ready=ready, historical=False)
        self.assertEqual(v36["integritySha256"], checkpoint["signedV36ReceiptSha256"])
        self.assertEqual(proof["surfacePath"], "answerKey/options/0/label")
        self.assertFalse(proof["academicTaskAccepted"])
