"""A44 physics, production V36 row shape, and opt-in original-source reproof."""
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

from app_generator.runtime import v3_conservation_selection_explanation_academic_admission as predecessor
from app_generator.runtime import v3_first_academic_proof_admission as first
from app_generator.runtime import v3_incremental_signed_science_progress as progress
from app_generator.runtime import v3_long_horizon_development as horizon
from app_generator.runtime import v3_mechanics_models_explanation_academic_admission as admission
from app_generator.runtime import v3_post_v35_semantic_task_dispatch as dispatch
from app_generator.validation import section91_mechanics_models_explanation_proof as science
from app_generator.validation import section91_semantic_task_executor as executor
from app_generator.validation.full_semantic_proof_queue import plan_full_semantic_proofs
from app_generator.validation.malay_conservation_lexicon import ROOTS, _replace_in_malay
from scripts import auto_advance_bosla_academic_frontier as cli
from scripts.check_regression_contract import _automatic_remedy_errors

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = {"gitHead": "a" * 40, "proposalSha256": "b" * 64}
CURRENT = {"gitHead": "c" * 40, "proposalSha256": "d" * 64}


class MechanicsModels(TestCase):
    def setUp(self):
        self.private = Path(self.enterContext(TemporaryDirectory(dir=ROOT)))
        self.source = self.private / "source.pdf"
        self.source.write_bytes(b"synthetic source identity sentinel")
        self.source_sha = sha256(self.source.read_bytes()).hexdigest()
        package = json.loads((ROOT / "content/chapter-9/section-9-1/package.json").read_bytes())
        self.revised = _replace_in_malay(package, "", [], {root: 0 for root, _, _ in ROOTS})
        self.raw = (json.dumps(self.revised, ensure_ascii=False, indent=2) + "\n").encode("utf8")
        self.assertEqual(sha256(self.raw).hexdigest(), science._CANDIDATE_SHA)
        self.candidate = self.private / "candidate.json"
        self.candidate.write_bytes(self.raw)
        self.enterContext(patch.object(science, "_SOURCE_SHA", self.source_sha))
        self.axioms = self.enterContext(patch.object(science, "_source_axioms",
                                                   return_value=dict.fromkeys(science._PREMISES, 1)))
        self.extract = self.enterContext(patch.object(science, "extract_pages", return_value=("", "", "")))
        self.anchor_value = {"activityId": science._ACTIVITY, "uniquePagePassageLocated": True,
                             "physicalPage": 2, "passageSha256": "e" * 64}
        self.anchor = self.enterContext(patch.object(science, "_source_activity_anchors",
                                                    return_value=[self.anchor_value]))
        self.queue = plan_full_semantic_proofs(package=self.revised, source_sha256=self.source_sha)["tasks"]
        self.task, = (row for row in self.queue if row["activityId"] == science._ACTIVITY
                      and row["kind"] == science._KIND and row["surfacePath"] == "explanation")

    def prove(self):
        return science.independently_prove_mechanics_models_explanation(
            source_pdf=self.source, candidate_path=self.candidate,
        )

    def test_exact_force_rate_momentum_reversal_and_two_energy_conversions(self):
        proof = self.prove()
        self.assertEqual(proof["taskId"], self.task["taskId"])
        physics = proof["physics"]
        self.assertEqual(physics["dimensionsMLT"], {"force": [1, 1, -2], "momentum": [1, 1, -1], "energy": [1, 2, -2]})
        rest, moving = physics["exactPairModels"]
        self.assertEqual(rest["particleMomentumAtZeroSpringForce"], ["9/5", "12/5"])
        self.assertEqual(rest["particleMomentumAtMaximumCompression"], ["0", "0"])
        self.assertEqual(rest["forceAtMaximumCompression"], ["-27/10", "-18/5"])
        self.assertEqual(rest["springPotentialEnergyGain"], "15/4")
        self.assertNotEqual(moving["totalMomentumBefore"], ["0", "0"])
        self.assertNotEqual(moving["kineticEnergyAtCommonVelocity"], "0")
        for model in (rest, moving):
            self.assertEqual(model["particleMomentumRateAtMaximumCompression"], model["forceAtMaximumCompression"])
            self.assertEqual(list(map(F, model["particleMomentumUnderVelocityReversal"])),
                             [-F(component) for component in model["particleMomentumAtZeroSpringForce"]])
            self.assertEqual(model["particleKineticEnergyBefore"], model["particleKineticEnergyUnderVelocityReversal"])
            self.assertEqual(model["totalMomentumBefore"], model["totalMomentumAtMaximumCompression"])
            self.assertEqual(model["totalMomentumBefore"], model["totalMomentumAfterSticking"])
            loss = F(model["kineticEnergyBefore"]) - F(model["kineticEnergyAtCommonVelocity"])
            self.assertGreater(loss, 0)
            self.assertEqual(loss, F(model["springPotentialEnergyGain"]))
            self.assertEqual(loss, F(model["inelasticInternalEnergyGain"]))
        self.assertFalse(proof["academicTaskAccepted"])
        for field, value in (("physics", {}), ("academicTaskAccepted", True), ("surfaceSha256", "f" * 64)):
            with self.subTest(field=field):
                forged = {key: value for key, value in proof.items() if key != "witnessSha256"}
                forged[field] = value
                forged["witnessSha256"] = science._digest(forged)
                with self.assertRaisesRegex(ValueError, "UNTRUSTED_MECHANICS_MODELS_WITNESS"):
                    science.independently_check_mechanics_models_witness(forged)

    def test_trilingual_surfaces_and_placements_fail_even_with_recomputed_package_pin(self):
        for field in ("prompt", "explanation", "items", "targets", "placements"):
            for locale in (("en", "ms", "zh") if field != "placements" else (None,)):
                with self.subTest(field=field, locale=locale):
                    package = deepcopy(self.revised)
                    activity = package["activities"][-1]
                    if field == "placements":
                        activity["interaction"][field][0]["targetId"] = "target-momentum"
                    elif field in ("items", "targets"):
                        activity["interaction"][field][0]["label"][locale] += "!"
                    else:
                        activity[field][locale] += "!"
                    changed = json.dumps(package).encode("utf8")
                    self.candidate.write_bytes(changed)
                    with (patch.object(science, "_CANDIDATE_SHA", sha256(changed).hexdigest()),
                          self.assertRaisesRegex(ValueError, "FROZEN_TRILINGUAL_MECHANICS|FROZEN_MATCHES")):
                        self.prove()

    def test_source_identity_premises_anchor_and_mid_read_changes_fail_closed(self):
        with patch.object(science, "_SOURCE_SHA", admission._SOURCE_SHA):
            with self.assertRaisesRegex(ValueError, "SOURCE_OR_CANDIDATE_BINDING_MISMATCH"):
                self.prove()
            self.extract.assert_not_called()
        for premise in science._PREMISES:
            with self.subTest(premise=premise):
                self.axioms.return_value = {key: 1 for key in science._PREMISES if key != premise}
                with self.assertRaisesRegex(ValueError, "ORIGINAL_MECHANICS_PREMISES_MISSING"):
                    self.prove()
        self.axioms.return_value = dict.fromkeys(science._PREMISES, 1)
        with patch.dict(self.anchor_value, {"uniquePagePassageLocated": False}):
            with self.assertRaisesRegex(ValueError, "ORIGINAL_SOURCE_ANCHOR_MISSING"):
                self.prove()
        for path, expected in ((self.source, "SOURCE_DOCUMENT"), (self.candidate, "CANDIDATE")):
            with self.subTest(file=path.name):
                original = path.read_bytes()

                def change_during_extraction(_):
                    path.write_bytes(b"changed during extraction")
                    return "", "", ""

                self.extract.side_effect = change_during_extraction
                with self.assertRaisesRegex(ValueError, expected + "_CHANGED_DURING_PROOF"):
                    self.prove()
                path.write_bytes(original)

    def install_v36(self, ready):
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
        event = self.private / "long-horizon-development" / ready["gitHead"] / ready["proposalSha256"] / first._EVENT
        event.parent.mkdir(parents=True)
        checkpoint = {
            **ready, "sourceSha256": self.source_sha, "candidateSha256": science._CANDIDATE_SHA,
            "academicAcceptedProofTaskCount": 0, "fullSemanticProofTasksStillOpen": 429,
            "completeAcademicProofGatesStillOpen": 90, "signedV36ReceiptSha256": v36["integritySha256"],
        }
        admission._v6_checkpoint(event, checkpoint)
        return folder, checkpoint, audit

    def prepare_signed_inputs(self, corrupt_row=False):
        (self.private / first._SOURCE_BINDING).write_text(json.dumps({"sourcePdf": str(self.source)}), encoding="utf8")
        first_task = next(row["taskId"] for row in self.queue if row["activityId"] == "act-mcq-01-vector-nature"
                          and row["kind"] == "MCQ_DISTRACTOR_SCIENCE")
        for module in (executor, dispatch, first, admission):
            self.enterContext(patch.object(module, "_SOURCE_SHA", self.source_sha))
        self.enterContext(patch.object(first, "_ID", first_task))

        def build_rows(**kwargs):
            result = executor.audit_semantic_backlog(**kwargs)
            activity = result["activityEvidenceRows"][science._POSITION - 1]
            row, = (entry for entry in activity["evidenceRows"] if entry["taskId"] == self.task["taskId"])
            self.assertNotIn("surfacePath", row)
            if corrupt_row:
                row["surfaceSha256"] = "7" * 64
                result["activityEvidenceRowsSha256"] = science._digest(result["activityEvidenceRows"])
            return result

        with (patch.object(executor, "_source_axioms", return_value=dict.fromkeys(map(str, range(9)), 1)),
              patch.object(executor, "extract_pages", return_value=("", "", "")),
              patch.object(executor, "_source_activity_anchors", return_value=[
                  {"uniquePagePassageLocated": True} for _ in range(18)]),
              patch.object(dispatch, "audit_semantic_backlog", side_effect=build_rows)):
            self.folder, self.origin, audit = self.install_v36(ORIGIN)
            _, self.current, _ = self.install_v36(CURRENT)
        self.ready = self.origin
        self.frontier = self.private / "long-horizon-development" / admission._FRONTIER
        self.ids = [f"{i:064x}" for i in range(42)]
        self.prior = {
            "status": "TEST_A43_REVERIFIED", "acceptedAcademicTaskIds": self.ids,
            "independentlyAcceptedAcademicTasks": 42, "fullAcademicTasksStillOpen": 387,
            "conservationSelectionExplanationReceiptSha256": "f" * 64,
            "completeAcademicProofGatesStillOpen": 90, "fullAcademicActivityPASS": 0,
            "publicationAuthorized": False, "newProviderCalls": 0,
        }
        for module in (first, admission):
            self.enterContext(patch.object(module, "read_long_horizon_development", side_effect=lambda _: self.ready))
        self.enterContext(patch.object(admission, "verify_conservation_selection_explanation_across_git_heads",
            side_effect=lambda *, private: {**self.prior, "currentGitHead": self.ready["gitHead"]}))
        self.enterContext(patch.object(admission, "verify_registry_audit", return_value={
            "gitHead": ORIGIN["gitHead"], "independentlyAcceptedAcademicTasks": 2,
            "signedV36Sha256": self.origin["signedV36ReceiptSha256"], "registryReceiptSha256": audit["integritySha256"],
        }))

    def test_production_v36_row_recovers_interruption_and_reproves_across_heads(self):
        self.prepare_signed_inputs()
        seal = admission._v6_checkpoint

        def interrupt(path, body):
            if path == self.frontier:
                raise OSError("injected interruption")
            return seal(path, body)

        with (patch.object(admission, "_v6_checkpoint", side_effect=interrupt),
              self.assertRaisesRegex(OSError, "injected interruption")):
            admission.admit_mechanics_models_explanation(private=self.private)
        receipt = self.folder / admission._RECEIPT
        sealed = receipt.read_bytes()
        self.assertFalse(self.frontier.exists())
        accepted = admission.admit_mechanics_models_explanation(private=self.private)
        self.assertEqual(accepted["acceptedAcademicTaskIds"], [*self.ids, self.task["taskId"]])
        self.assertEqual(accepted["independentlyAcceptedAcademicTasks"], 43)
        self.ready = self.current
        with (patch.object(admission, "_v6_checkpoint", side_effect=AssertionError("restart tried to write")),
              patch.object(admission, "_bound_inputs", wraps=first._bound_inputs) as bound):
            carried = admission.admit_mechanics_models_explanation(private=self.private)
        self.assertTrue(carried["carriedAcrossGitHead"])
        self.assertEqual(carried["acceptedAcademicTaskIds"], accepted["acceptedAcademicTaskIds"])
        self.assertEqual([call.kwargs["allow_historical"] for call in bound.call_args_list], [True, False])
        self.anchor.side_effect = [[self.anchor_value], [{**self.anchor_value, "passageSha256": "9" * 64}]]
        with self.assertRaisesRegex(ValueError, "CHANGED_ACROSS_CODE_HEADS"):
            admission.verify_mechanics_models_explanation_across_git_heads(private=self.private)
        self.assertEqual(receipt.read_bytes(), sealed)

    def test_wrong_signed_row_cannot_create_receipt(self):
        self.prepare_signed_inputs(corrupt_row=True)
        with self.assertRaisesRegex(ValueError, "V36_MECHANICS_MODELS_EXPLANATION_TASK_NOT_REPROVEN"):
            admission.admit_mechanics_models_explanation(private=self.private)
        self.assertFalse(self.frontier.exists())
        self.assertFalse((self.folder / admission._RECEIPT).exists())

    def test_missing_predecessor_digest_and_duplicate_task_fail_before_writing(self):
        self.prepare_signed_inputs()
        with patch.dict(self.prior, {"conservationSelectionExplanationReceiptSha256": "unverified"}):
            with self.assertRaisesRegex(ValueError, "SIGNED_A43_PREDECESSOR_RECEIPT_REQUIRED"):
                admission.admit_mechanics_models_explanation(private=self.private)
        self.ids[-1] = self.task["taskId"]
        with self.assertRaisesRegex(ValueError, "DUPLICATE_ACADEMIC_TASK"):
            admission.admit_mechanics_models_explanation(private=self.private)
        self.assertFalse(self.frontier.exists())
        self.assertFalse((self.folder / admission._RECEIPT).exists())

    def test_owner_cli_requires_independent_a44_readback(self):
        self.prepare_signed_inputs()
        result = {"currentGitHead": ORIGIN["gitHead"], "academicProofTasksAccepted": 43,
                  "fullAcademicProofTasksStillOpen": 386}
        with (patch.dict(os.environ, {"LOCALAPPDATA": str(self.private)}),
              patch.object(cli, "advance_all_eligible_academic_actions", return_value=result),
              patch.object(horizon, "read_long_horizon_development", return_value=self.origin),
              patch.object(cli, "verify_mechanics_models_explanation_across_git_heads",
                           side_effect=lambda **_: admission.verify_mechanics_models_explanation_across_git_heads(
                               private=self.private,
                           ))):
            with redirect_stdout(StringIO()) as output:
                self.assertEqual(cli.main([]), 2)
            self.assertFalse(json.loads(output.getvalue())["academicAcceptanceAdvanced"])
            admission.admit_mechanics_models_explanation(private=self.private)
            with redirect_stdout(StringIO()) as output:
                self.assertEqual(cli.main([]), 0)
            self.assertEqual(json.loads(output.getvalue()), result)

    def test_bad_a44_preserves_independently_verified_a43(self):
        self.prepare_signed_inputs()
        self.frontier.write_text("corrupt test frontier", encoding="utf8")
        self.frontier.with_name(predecessor._FRONTIER).write_text("test A43", encoding="utf8")
        with (patch.object(progress, "read_long_horizon_development", return_value=self.origin),
              patch.object(predecessor, "verify_conservation_selection_explanation_across_git_heads",
                           return_value={**self.prior, "currentGitHead": ORIGIN["gitHead"]})):
            result = progress.reconcile_independent_science(
                private=self.private, state={}, head=ORIGIN["gitHead"], now="2026-11-29T00:00:00+00:00", cycle=1,
            )
        self.assertEqual(result["acceptedCount"], 42)
        self.assertEqual(result["higherFrontiersQuarantined"], [{"count": 43, "class": "ValueError"}])

    def test_active_registry_entry_has_executable_dispatch(self):
        registry = json.loads((ROOT / "docs/recurrence_registry.json").read_bytes())
        entry, = (row for row in registry["incidents"] if row["id"] == "BSA-20261129-330")
        self.assertEqual(_automatic_remedy_errors(entry, entry["id"], ROOT), [])


@skipUnless(os.name == "nt" and os.environ.get("BOSLA_OWNER_ACADEMIC_TESTS") == "1",
            "Original Serway and signed eighteenth V36 partition are owner-only")
class OwnerMechanicsModels(TestCase):
    def test_original_serway_and_signed_eighteenth_partition(self):
        private = Path(os.environ["LOCALAPPDATA"]) / "Microvid" / "BoslaV3ReviewYoga6"
        checkpoint = admission.read_long_horizon_development(private)
        ready = {key: checkpoint[key] for key in ("gitHead", "proposalSha256")}
        _, v36, _, proof = admission._original_proof(private=private, ready=ready, historical=False)
        self.assertEqual(v36["integritySha256"], checkpoint["signedV36ReceiptSha256"])
        science.independently_check_mechanics_models_witness(proof)
        self.assertFalse(proof["academicTaskAccepted"])
