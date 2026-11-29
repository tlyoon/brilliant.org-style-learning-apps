"""A42 exact-candidate falsification, signed restart and owner-only reproof."""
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
from app_generator.runtime import v3_long_horizon_development as horizon
from app_generator.runtime import v3_momentum_magnitude_ranking_explanation_academic_admission as admission
from app_generator.runtime import v3_post_v35_semantic_task_dispatch as dispatch
from app_generator.runtime import v3_signed_momentum_ranking_explanation_academic_admission as predecessor
from app_generator.validation import section91_momentum_magnitude_ranking_explanation_proof as science
from app_generator.validation import section91_semantic_task_executor as executor
from app_generator.validation.full_semantic_proof_queue import plan_full_semantic_proofs
from app_generator.validation.malay_conservation_lexicon import ROOTS, _replace_in_malay
from scripts import auto_advance_bosla_academic_frontier as cli
from scripts.check_regression_contract import _automatic_remedy_errors

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "content/chapter-9/section-9-1/package.json"
ORIGIN = {"gitHead": "a" * 40, "proposalSha256": "b" * 64}
CURRENT = {"gitHead": "c" * 40, "proposalSha256": "d" * 64}


class MomentumMagnitudeRanking(TestCase):
    def setUp(self):
        self.private = Path(self.enterContext(TemporaryDirectory()))
        self.source = self.private / "source.pdf"
        self.source.write_bytes(b"synthetic binding sentinel, no PDF content")
        self.source_sha = sha256(self.source.read_bytes()).hexdigest()
        self.sample = json.loads(PACKAGE.read_bytes())
        self.revised = _replace_in_malay(self.sample, "", [], {root: 0 for root, _, _ in ROOTS})
        self.raw = (json.dumps(self.revised, ensure_ascii=False, indent=2) + "\n").encode("utf8")
        self.assertEqual(sha256(self.raw).hexdigest(), science._CANDIDATE_SHA)
        self.candidate = self.private / "candidate.json"
        self.candidate.write_bytes(self.raw)
        self.enterContext(patch.object(science, "_SOURCE_SHA", self.source_sha))
        self.axioms = self.enterContext(patch.object(science, "_source_axioms",
            return_value={premise: 1 for premise in science._SOURCE_PREMISES}))
        self.extract = self.enterContext(patch.object(science, "extract_pages", return_value=("", "", "")))
        self.anchor = self.enterContext(patch.object(science, "_source_activity_anchors", return_value=[{
            "activityId": science._ACTIVITY, "uniquePagePassageLocated": True,
            "physicalPage": 2, "passageSha256": "e" * 64,
        }]))

    def prove(self):
        return science.independently_prove_momentum_magnitude_ranking_explanation(
            source_pdf=self.source, candidate_path=self.candidate,
        )

    def task(self, package):
        queue = plan_full_semantic_proofs(package=package, source_sha256=self.source_sha)
        task, = (row for row in queue["tasks"] if row["activityId"] == science._ACTIVITY
                 and row["kind"] == science._KIND and row["surfacePath"] == science._SURFACE)
        return task

    def test_exact_magnitude_order_is_reverse_of_speed_order(self):
        proof = self.prove()
        physics = proof["physics"]
        heavy, medium, light = physics["momentumMagnitudeOrder"]
        first_model, second_model = physics["models"]
        self.assertEqual(first_model["massByItem"], {heavy: "10", medium: "5", light: "1"})
        self.assertEqual(first_model["speedSquaredByItem"], {heavy: "1", medium: "2", light: "10"})
        self.assertEqual(first_model["momentumMagnitudeSquaredByItem"], {heavy: "100", medium: "50", light: "10"})
        self.assertEqual(second_model["momentumMagnitudeSquaredByItem"], {heavy: "35", medium: "35/2", light: "7/2"})
        self.assertEqual(second_model["speedOrder"], [light, medium, heavy])
        self.assertFalse(proof["academicTaskAccepted"])
        for mass, energy in ((F(1), F(0)), (F(-1), F(1)), (F(1), F(-1))):
            with self.subTest(mass=mass, energy=energy), self.assertRaisesRegex(ValueError, "POSITIVE_MASS"):
                science._model(mass, energy)
        for key, forged_value in (("physics", {**physics, "momentumMagnitudeOrder": [light, medium, heavy]}),
                                  ("academicTaskAccepted", True)):
            with self.subTest(field=key):
                forged = {field: value for field, value in proof.items() if field != "witnessSha256"}
                forged[key] = forged_value
                forged["witnessSha256"] = science._digest(forged)
                with self.assertRaisesRegex(ValueError, "UNTRUSTED_MOMENTUM_MAGNITUDE"):
                    science.independently_check_momentum_magnitude_ranking_witness(forged)

    def test_exact_v20_locales_and_answer_key(self):
        proof = self.prove()
        self.assertEqual(proof["taskId"], self.task(self.revised)["taskId"])
        self.assertNotEqual(proof["taskId"], self.task(self.sample)["taskId"])
        for field in ("prompt", "explanation", "label", "correctOrder"):
            for locale in (("en", "ms", "zh") if field != "correctOrder" else (None,)):
                with self.subTest(field=field, locale=locale):
                    changed = deepcopy(self.revised)
                    activity = changed["activities"][science._POSITION - 1]
                    if field == "label":
                        activity["interaction"]["items"][2]["label"][locale] = "altered label"
                    elif field == "correctOrder":
                        activity["interaction"][field].reverse()
                    else:
                        activity[field][locale] = "altered sentence"
                    raw = json.dumps(changed).encode("utf8")
                    self.candidate.write_bytes(raw)
                    with patch.object(science, "_CANDIDATE_SHA", sha256(raw).hexdigest()):
                        with self.assertRaisesRegex(ValueError, "FROZEN_TRILINGUAL|FROZEN_INTERACTION"):
                            self.prove()

    def test_original_source_and_candidate_are_rechecked(self):
        with patch.object(science, "_SOURCE_SHA", admission._SOURCE_SHA):
            with self.assertRaisesRegex(ValueError, "SOURCE_BINDING_MISMATCH"):
                self.prove()
            self.extract.assert_not_called()
        self.axioms.return_value = {}
        with self.assertRaisesRegex(ValueError, "MOMENTUM_AND_ENERGY_PREMISES_MISSING"):
            self.prove()
        self.axioms.return_value = {premise: 1 for premise in science._SOURCE_PREMISES}

        def change_after_open(path, raw):
            def extract(_):
                path.write_bytes(raw)
                return ("", "", "")
            return extract

        self.extract.side_effect = change_after_open(self.candidate, self.raw + b" ")
        with self.assertRaisesRegex(ValueError, "CANDIDATE_CHANGED_DURING_PROOF"):
            self.prove()
        self.candidate.write_bytes(self.raw)
        self.extract.side_effect = change_after_open(self.source, b"changed original binding")
        with self.assertRaisesRegex(ValueError, "SOURCE_DOCUMENT_CHANGED_DURING_PROOF"):
            self.prove()

    def _install_dispatch(self, ready):
        folder = self.private / "owner-five-stage-completion" / ready["gitHead"] / ready["proposalSha256"]
        folder.mkdir(parents=True)
        (folder / dispatch._CANDIDATE).write_bytes(self.raw)
        v35 = admission._v6_checkpoint(folder / dispatch._V35, {
            **ready, "status": dispatch._STATUS35, "sourceSha256": self.source_sha,
            "revisedCandidateSha256": science._CANDIDATE_SHA, "trilingualPromptRoleCuesChecked": 27,
            "trilingualFirstItemRoleCuesChecked": 27, "fullAcademicPASS": 0, "publicationAuthorized": False,
        })
        with patch.object(dispatch, "_preflight", return_value=(folder, None, None, None, None)):
            v36 = dispatch.run_post_v35_semantic_task_dispatch(ROOT, self.private, ready, {}, {}, {}, v35)
        audit = admission._v6_checkpoint(folder / admission._REGISTRY_RECEIPT, {
            **ready, "status": admission._REGISTRY_STATUS, "publicationAuthorized": False,
            "independentlyPreviouslyAcceptedAcademicTasks": 2,
            "sourceBoundRegistryAudit": {"signedV36Sha256": v36["integritySha256"]},
        })
        home = self.private / "long-horizon-development" / ready["gitHead"] / ready["proposalSha256"]
        home.mkdir(parents=True)
        checkpoint = {
            **ready, "sourceSha256": self.source_sha, "candidateSha256": science._CANDIDATE_SHA,
            "academicAcceptedProofTaskCount": 0, "fullSemanticProofTasksStillOpen": 429,
            "completeAcademicProofGatesStillOpen": 90, "signedV36ReceiptSha256": v36["integritySha256"],
        }
        admission._v6_checkpoint(home / first._EVENT, checkpoint)
        return folder, checkpoint, audit

    def _admission_fixture(self, tamper=None):
        (self.private / first._SOURCE_BINDING).write_text(
            json.dumps({"sourcePdf": str(self.source)}), encoding="utf8",
        )
        tasks = plan_full_semantic_proofs(package=self.revised, source_sha256=self.source_sha)["tasks"]
        first_task = next(row["taskId"] for row in tasks if row["activityId"] == "act-mcq-01-vector-nature"
                          and row["kind"] == "MCQ_DISTRACTOR_SCIENCE")
        for module in (executor, dispatch, first, admission):
            self.enterContext(patch.object(module, "_SOURCE_SHA", self.source_sha))
        self.enterContext(patch.object(first, "_ID", first_task))

        def executor_rows(**kwargs):
            result = executor.audit_semantic_backlog(**kwargs)
            activity = result["activityEvidenceRows"][science._POSITION - 1]
            row, = (row for row in activity["evidenceRows"] if row["taskId"] == self.task(self.revised)["taskId"])
            self.assertNotIn("surfacePath", row)
            if tamper:
                row[tamper[0]] = tamper[1]
                result["activityEvidenceRowsSha256"] = science._digest(result["activityEvidenceRows"])
            return result

        with (patch.object(executor, "_source_axioms", return_value={str(i): 1 for i in range(9)}),
              patch.object(executor, "extract_pages", return_value=("", "", "")),
              patch.object(executor, "_source_activity_anchors", return_value=[
                  {"uniquePagePassageLocated": True} for _ in range(18)]),
              patch.object(dispatch, "audit_semantic_backlog", side_effect=executor_rows)):
            self.folder, self.origin, audit = self._install_dispatch(ORIGIN)
            _, self.current, _ = self._install_dispatch(CURRENT)
        self.ready = self.origin
        self.frontier = self.private / "long-horizon-development" / admission._FRONTIER
        self.ids = [f"{i:064x}" for i in range(40)]
        for module in (first, admission):
            self.enterContext(patch.object(module, "read_long_horizon_development", side_effect=lambda _: self.ready))
        self.enterContext(patch.object(admission, "verify_registry_audit", return_value={
            "gitHead": ORIGIN["gitHead"], "independentlyAcceptedAcademicTasks": 2,
            "signedV36Sha256": self.origin["signedV36ReceiptSha256"], "registryReceiptSha256": audit["integritySha256"],
        }))
        self.prior = {
            "currentGitHead": ORIGIN["gitHead"], "acceptedAcademicTaskIds": self.ids,
            "independentlyAcceptedAcademicTasks": 40, "fullAcademicTasksStillOpen": 389,
            "signedMomentumRankingExplanationReceiptSha256": "f" * 64, "completeAcademicProofGatesStillOpen": 90,
            "fullAcademicActivityPASS": 0, "publicationAuthorized": False,
            "status": "TEST_PREDECESSOR_REVERIFIED", "newProviderCalls": 0,
        }
        self.enterContext(patch.object(admission, "verify_signed_momentum_ranking_explanation_across_git_heads",
            side_effect=lambda *, private: {**self.prior, "currentGitHead": self.ready["gitHead"]}))

    def test_production_partition_admits_after_interruption_and_reproves_across_heads(self):
        self._admission_fixture()
        seal = admission._v6_checkpoint

        def interrupt_frontier(path, body):
            if path == self.frontier:
                raise OSError("injected interruption")
            return seal(path, body)

        with patch.object(admission, "_v6_checkpoint", side_effect=interrupt_frontier):
            with self.assertRaisesRegex(OSError, "injected interruption"):
                admission.admit_momentum_magnitude_ranking_explanation(private=self.private)
        receipt = self.folder / admission._RECEIPT
        sealed = receipt.read_bytes()
        self.assertFalse(self.frontier.exists())
        accepted = admission.admit_momentum_magnitude_ranking_explanation(private=self.private)
        self.assertEqual(accepted["acceptedAcademicTaskIds"], [*self.ids, self.task(self.revised)["taskId"]])
        self.assertEqual(accepted["independentlyAcceptedAcademicTasks"], 41)
        self.assertEqual(accepted["fullAcademicTasksStillOpen"], 388)
        self.ready = self.current
        with (patch.object(admission, "_v6_checkpoint", side_effect=AssertionError("restart tried to write")),
              patch.object(admission, "_bound_inputs", wraps=first._bound_inputs) as bound):
            carried = admission.admit_momentum_magnitude_ranking_explanation(private=self.private)
        self.assertTrue(carried["carriedAcrossGitHead"])
        self.assertEqual(carried["acceptedAcademicTaskIds"], accepted["acceptedAcademicTaskIds"])
        self.assertEqual([call.kwargs["allow_historical"] for call in bound.call_args_list], [True, False])
        self.anchor.side_effect = [self.anchor.return_value, [
            {**self.anchor.return_value[0], "passageSha256": "0" * 64},
        ]]
        with self.assertRaisesRegex(ValueError, "CHANGED_ACROSS_CODE_HEADS"):
            admission.verify_momentum_magnitude_ranking_explanation_across_git_heads(private=self.private)
        self.assertEqual(receipt.read_bytes(), sealed)

    def test_wrong_signed_row_cannot_admit(self):
        self._admission_fixture(tamper=("surfaceSha256", "0" * 64))
        with self.assertRaisesRegex(ValueError, "V36_MAGNITUDE_RANKING_EXPLANATION_TASK_NOT_REPROVEN"):
            admission.admit_momentum_magnitude_ranking_explanation(private=self.private)
        self.assertFalse(self.frontier.exists())
        self.assertFalse((self.folder / admission._RECEIPT).exists())

    def test_duplicate_task_in_verified_predecessor_cannot_admit(self):
        self._admission_fixture()
        self.ids[-1] = self.task(self.revised)["taskId"]
        with self.assertRaisesRegex(ValueError, "DUPLICATE_ACADEMIC_TASK"):
            admission.admit_momentum_magnitude_ranking_explanation(private=self.private)
        self.assertFalse(self.frontier.exists())
        self.assertFalse((self.folder / admission._RECEIPT).exists())

    def test_owner_cli_requires_independent_a42_readback(self):
        self._admission_fixture()
        controller_result = {
            "currentGitHead": ORIGIN["gitHead"], "academicProofTasksAccepted": 41, "fullAcademicProofTasksStillOpen": 388,
        }
        with (patch.dict(os.environ, {"LOCALAPPDATA": str(self.private)}),
              patch.object(cli, "advance_all_eligible_academic_actions", return_value=controller_result),
              patch.object(horizon, "read_long_horizon_development", return_value=self.origin),
              patch.object(cli, "verify_momentum_magnitude_ranking_explanation_across_git_heads",
                           side_effect=lambda *, private: admission.verify_momentum_magnitude_ranking_explanation_across_git_heads(
                               private=self.private,
                           ))):
            with redirect_stdout(StringIO()) as missing:
                self.assertEqual(cli.main([]), 2)
            self.assertFalse(json.loads(missing.getvalue())["academicAcceptanceAdvanced"])
            admission.admit_momentum_magnitude_ranking_explanation(private=self.private)
            with redirect_stdout(StringIO()) as verified:
                self.assertEqual(cli.main([]), 0)
            self.assertEqual(json.loads(verified.getvalue()), controller_result)

    def test_bad_a42_preserves_independently_verified_a41(self):
        self._admission_fixture()
        self.frontier.write_text("corrupt test frontier", encoding="utf8")
        self.frontier.with_name(predecessor._FRONTIER).write_text("test A41", encoding="utf8")
        with (patch.object(progress, "read_long_horizon_development", return_value=self.origin),
              patch.object(predecessor, "verify_signed_momentum_ranking_explanation_across_git_heads",
                           return_value=self.prior)):
            result = progress.reconcile_independent_science(
                private=self.private, state={}, head=ORIGIN["gitHead"], now="2026-11-29T00:00:00+00:00", cycle=1,
            )
        self.assertEqual(result["acceptedCount"], 40)
        self.assertEqual(result["higherFrontiersQuarantined"], [{"count": 41, "class": "ValueError"}])

    def test_active_registry_entry_has_executable_dispatch(self):
        registry = json.loads((ROOT / "docs/recurrence_registry.json").read_bytes())
        entry, = (row for row in registry["incidents"] if row["id"] == "BSA-20261129-328")
        self.assertEqual(_automatic_remedy_errors(entry, entry["id"], ROOT), [])


@skipUnless(os.name == "nt" and os.environ.get("BOSLA_OWNER_ACADEMIC_TESTS") == "1",
            "Original Serway and signed sixteenth V36 partition are owner-only")
class OwnerMomentumMagnitudeRanking(TestCase):
    def test_original_serway_and_signed_sixteenth_partition(self):
        private = Path(os.environ["LOCALAPPDATA"]) / "Microvid" / "BoslaV3ReviewYoga6"
        checkpoint = admission.read_long_horizon_development(private)
        ready = {key: checkpoint[key] for key in ("gitHead", "proposalSha256")}
        _, _, _, proof = admission._original_proof(private=private, ready=ready, historical=False)
        science.independently_check_momentum_magnitude_ranking_witness(proof)
        self.assertFalse(proof["academicTaskAccepted"])
