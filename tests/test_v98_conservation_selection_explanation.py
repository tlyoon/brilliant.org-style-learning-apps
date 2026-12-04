"""A43 physics, signed V36 evidence contract and opt-in owner reproof."""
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

from app_generator.runtime import v3_conservation_selection_explanation_academic_admission as admission
from app_generator.runtime import v3_first_academic_proof_admission as first
from app_generator.runtime import v3_incremental_signed_science_progress as progress
from app_generator.runtime import v3_long_horizon_development as horizon
from app_generator.runtime import v3_momentum_magnitude_ranking_explanation_academic_admission as predecessor
from app_generator.runtime import v3_post_v35_semantic_task_dispatch as dispatch
from app_generator.validation import section91_conservation_selection_explanation_proof as science
from app_generator.validation import section91_semantic_task_executor as executor
from app_generator.validation.full_semantic_proof_queue import plan_full_semantic_proofs
from app_generator.validation.malay_conservation_lexicon import ROOTS, _replace_in_malay
from scripts import auto_advance_bosla_academic_frontier as cli
from scripts.check_regression_contract import _automatic_remedy_errors

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "content/chapter-9/section-9-1/package.json"
ORIGIN = {"gitHead": "a" * 40, "proposalSha256": "b" * 64}
CURRENT = {"gitHead": "c" * 40, "proposalSha256": "d" * 64}
# Parser control only. This label and token grid do not represent a source passage.
LAYOUT = (
    "main text                     PITFALL PREVENTION 9.1\n"
    "main text                     TEST: isolated system\n"
    "main text                     TEST: particle momentum"
)


class ConservationSelection(TestCase):
    def setUp(self):
        self.private = Path(self.enterContext(TemporaryDirectory()))
        self.source = self.private / "source.pdf"
        self.source.write_bytes(b"synthetic binding sentinel")
        self.source_sha = sha256(self.source.read_bytes()).hexdigest()
        package = json.loads(PACKAGE.read_bytes())
        self.revised = _replace_in_malay(package, "", [], {root: 0 for root, _, _ in ROOTS})
        self.raw = (json.dumps(self.revised, ensure_ascii=False, indent=2) + "\n").encode("utf8")
        self.assertEqual(sha256(self.raw).hexdigest(), science._CANDIDATE_SHA)
        self.candidate = self.private / "candidate.json"
        self.candidate.write_bytes(self.raw)
        self.enterContext(patch.object(science, "_SOURCE_SHA", self.source_sha))
        self.axioms = self.enterContext(patch.object(science, "_source_axioms", return_value=science._PREMISES))
        self.extract = self.enterContext(patch.object(science, "extract_pages", return_value=("", LAYOUT, "")))
        self.anchor = self.enterContext(patch.object(science, "_source_activity_anchors", return_value=[{
            "activityId": science._ACTIVITY, "uniquePagePassageLocated": True,
            "physicalPage": 2, "passageSha256": "e" * 64,
        }]))
        self.queue = plan_full_semantic_proofs(package=self.revised, source_sha256=self.source_sha)["tasks"]
        self.task, = (row for row in self.queue if row["activityId"] == science._ACTIVITY
                      and row["kind"] == science._KIND and row["surfacePath"] == science._SURFACE)

    def prove(self):
        return science.independently_prove_conservation_selection_explanation(
            source_pdf=self.source, candidate_path=self.candidate,
        )

    def test_exact_variable_force_changes_pucks_but_preserves_nonzero_total(self):
        proof = self.prove()
        self.assertEqual(proof["taskId"], self.task["taskId"])
        physics = proof["physics"]
        one, two = physics["isolatedModels"]
        self.assertEqual(one["puckMomentumAtTime"], ["11/8", "23/24"])
        self.assertEqual(one["puckMomentumRatesAtTime"], ["7/2", "-7/2"])
        self.assertEqual(one["meanPuck1MomentumRate"], "11/4")
        self.assertEqual(one["totalMomentumAtTime"], "7/3")
        self.assertEqual(two["puckMomentumRatesAtTime"], ["-49/30", "49/30"])
        self.assertEqual(two["totalMomentumAtTime"], "-13/12")
        self.assertEqual(physics["externalForceControl"]["totalMomentumAtTime"], "19/6")
        self.assertEqual(physics["forceDimensionsMLT"], [1, 1, -2])
        self.assertEqual(physics["momentumDimensionsMLT"], [1, 1, -1])
        self.assertEqual(physics["derivedSelectionValidity"], {
            "item-action-reaction-sum": True, "item-total-rate-zero": True,
            "item-individual-conserved": False, "item-force-is-momentum": False,
        })
        self.assertFalse(proof["academicTaskAccepted"])
        proof["physics"]["isolatedModels"][0]["puckMomentumRatesAtTime"][0] = "11/4"
        proof["witnessSha256"] = science._digest({k: v for k, v in proof.items() if k != "witnessSha256"})
        with self.assertRaisesRegex(ValueError, "UNTRUSTED_CONSERVATION_SELECTION"):
            science.independently_check_conservation_selection_witness(proof)

    def test_full_locales_and_choices_reject_mutations_even_with_updated_package_pin(self):
        for field in ("prompt", "explanation", "label", "key"):
            for locale in (("en", "ms", "zh") if field != "key" else (None,)):
                with self.subTest(field=field, locale=locale):
                    package = deepcopy(self.revised)
                    activity = package["activities"][science._POSITION - 1]
                    if field == "label":
                        activity["interaction"]["items"][2]["label"][locale] += "!"
                    elif field == "key":
                        activity["interaction"]["correctSelections"][1] = "item-individual-conserved"
                    else:
                        activity[field][locale] += "!"
                    changed = json.dumps(package).encode("utf8")
                    self.candidate.write_bytes(changed)
                    with (patch.object(science, "_CANDIDATE_SHA", sha256(changed).hexdigest()),
                          self.assertRaisesRegex(ValueError, "FROZEN_TRILINGUAL_CONSERVATION|FROZEN_INTERACTION")):
                        self.prove()

    def test_source_identity_premises_and_named_note_fail_closed(self):
        with patch.object(science, "_SOURCE_SHA", admission._SOURCE_SHA):
            with self.assertRaisesRegex(ValueError, "SOURCE_OR_CANDIDATE_BINDING_MISMATCH"):
                self.prove()
            self.extract.assert_not_called()
        self.axioms.return_value = {}
        with self.assertRaisesRegex(ValueError, "ORIGINAL_CONSERVATION_PREMISES_MISSING"):
            self.prove()
        self.axioms.return_value = science._PREMISES
        for pages in (("", "", ""), (LAYOUT, LAYOUT, "")):
            self.extract.return_value = pages
            with self.assertRaisesRegex(ValueError, "PITFALL_9_1_NOT_UNIQUELY_LOCATED"):
                self.prove()
        self.extract.return_value = ("", LAYOUT.splitlines()[0] + "\nisolated system and particle momentum", "")
        with self.assertRaisesRegex(ValueError, "SYSTEM_PARTICLE_CONTEXT_MISSING"):
            self.prove()
        self.extract.return_value = ("", LAYOUT, "")
        proof = self.prove()
        self.assertEqual(proof["pitfallPageIndex"], 2)
        self.assertNotIn("TEST:", json.dumps(proof))

        def mutate_source(_):
            self.source.write_bytes(b"changed during extraction")
            return ("", LAYOUT, "")

        self.extract.side_effect = mutate_source
        with self.assertRaisesRegex(ValueError, "SOURCE_DOCUMENT_CHANGED_DURING_PROOF"):
            self.prove()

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

    def prepare_signed_inputs(self, tamper=False):
        (self.private / first._SOURCE_BINDING).write_text(json.dumps({"sourcePdf": str(self.source)}), encoding="utf8")
        first_task = next(r["taskId"] for r in self.queue if r["activityId"] == "act-mcq-01-vector-nature"
                          and r["kind"] == "MCQ_DISTRACTOR_SCIENCE")
        for module in (executor, dispatch, first, admission):
            self.enterContext(patch.object(module, "_SOURCE_SHA", self.source_sha))
        self.enterContext(patch.object(first, "_ID", first_task))

        def build_rows(**kwargs):
            result = executor.audit_semantic_backlog(**kwargs)
            activity = result["activityEvidenceRows"][science._POSITION - 1]
            row, = (row for row in activity["evidenceRows"] if row["taskId"] == self.task["taskId"])
            self.assertNotIn("surfacePath", row)
            if tamper:
                row["status"] = "ACADEMIC_PASS"
                result["activityEvidenceRowsSha256"] = science._digest(result["activityEvidenceRows"])
            return result

        with (patch.object(executor, "_source_axioms", return_value={str(i): 1 for i in range(9)}),
              patch.object(executor, "extract_pages", return_value=("", "", "")),
              patch.object(executor, "_source_activity_anchors", return_value=[
                  {"uniquePagePassageLocated": True} for _ in range(18)]),
              patch.object(dispatch, "audit_semantic_backlog", side_effect=build_rows)):
            self.folder, self.origin, audit = self.install_v36(ORIGIN)
            _, self.current, _ = self.install_v36(CURRENT)
        self.ready = self.origin
        self.frontier = self.private / "long-horizon-development" / admission._FRONTIER
        self.ids = [f"{i:064x}" for i in range(41)]
        self.prior = {
            "status": "TEST_A42_REVERIFIED", "acceptedAcademicTaskIds": self.ids,
            "independentlyAcceptedAcademicTasks": 41, "fullAcademicTasksStillOpen": 388,
            "momentumMagnitudeRankingExplanationReceiptSha256": "f" * 64,
            "completeAcademicProofGatesStillOpen": 90, "fullAcademicActivityPASS": 0,
            "publicationAuthorized": False, "newProviderCalls": 0,
        }
        for module in (first, admission):
            self.enterContext(patch.object(module, "read_long_horizon_development", side_effect=lambda _: self.ready))
        self.enterContext(patch.object(admission, "verify_momentum_magnitude_ranking_explanation_across_git_heads",
            side_effect=lambda *, private: {**self.prior, "currentGitHead": self.ready["gitHead"]}))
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

        with (patch.object(admission, "_v6_checkpoint", side_effect=interrupt),
              self.assertRaisesRegex(OSError, "injected interruption")):
            admission.admit_conservation_selection_explanation(private=self.private)
        receipt = self.folder / admission._RECEIPT
        sealed = receipt.read_bytes()
        self.assertFalse(self.frontier.exists())
        accepted = admission.admit_conservation_selection_explanation(private=self.private)
        self.assertEqual(accepted["acceptedAcademicTaskIds"], [*self.ids, self.task["taskId"]])
        self.assertEqual(accepted["independentlyAcceptedAcademicTasks"], 42)
        self.ready = self.current
        with (patch.object(admission, "_v6_checkpoint", side_effect=AssertionError("restart tried to write")),
              patch.object(admission, "_bound_inputs", wraps=first._bound_inputs) as bound):
            carried = admission.admit_conservation_selection_explanation(private=self.private)
        self.assertTrue(carried["carriedAcrossGitHead"])
        self.assertEqual(carried["acceptedAcademicTaskIds"], accepted["acceptedAcademicTaskIds"])
        self.assertEqual([call.kwargs["allow_historical"] for call in bound.call_args_list], [True, False])
        self.extract.side_effect = [("", LAYOUT, ""), ("", LAYOUT + " TEST: changed context", "")]
        with self.assertRaisesRegex(ValueError, "CHANGED_ACROSS_CODE_HEADS"):
            admission.verify_conservation_selection_explanation_across_git_heads(private=self.private)
        self.assertEqual(receipt.read_bytes(), sealed)

    def test_wrong_signed_row_cannot_create_receipt(self):
        self.prepare_signed_inputs(tamper=True)
        with self.assertRaisesRegex(ValueError, "V36_CONSERVATION_SELECTION_EXPLANATION_TASK_NOT_REPROVEN"):
            admission.admit_conservation_selection_explanation(private=self.private)
        self.assertFalse(self.frontier.exists())
        self.assertFalse((self.folder / admission._RECEIPT).exists())

    def test_duplicate_task_cannot_create_receipt(self):
        self.prepare_signed_inputs()
        self.ids[-1] = self.task["taskId"]
        with self.assertRaisesRegex(ValueError, "DUPLICATE_ACADEMIC_TASK"):
            admission.admit_conservation_selection_explanation(private=self.private)
        self.assertFalse(self.frontier.exists())

    def test_owner_cli_requires_independent_a43_readback(self):
        self.prepare_signed_inputs()
        result = {"currentGitHead": ORIGIN["gitHead"], "academicProofTasksAccepted": 42,
                  "fullAcademicProofTasksStillOpen": 387}
        with (patch.dict(os.environ, {"LOCALAPPDATA": str(self.private)}),
              patch.object(cli, "advance_all_eligible_academic_actions", return_value=result),
              patch.object(horizon, "read_long_horizon_development", return_value=self.origin),
              patch.object(cli, "verify_conservation_selection_explanation_across_git_heads",
                           side_effect=lambda *, private: admission.verify_conservation_selection_explanation_across_git_heads(
                               private=self.private,
                           ))):
            with redirect_stdout(StringIO()) as output:
                self.assertEqual(cli.main([]), 2)
            self.assertFalse(json.loads(output.getvalue())["academicAcceptanceAdvanced"])
            admission.admit_conservation_selection_explanation(private=self.private)
            with redirect_stdout(StringIO()) as output:
                self.assertEqual(cli.main([]), 0)
            self.assertEqual(json.loads(output.getvalue()), result)

    def test_bad_a43_preserves_independently_verified_a42(self):
        self.prepare_signed_inputs()
        self.frontier.write_text("corrupt test frontier", encoding="utf8")
        self.frontier.with_name(predecessor._FRONTIER).write_text("test A42", encoding="utf8")
        with (patch.object(progress, "read_long_horizon_development", return_value=self.origin),
              patch.object(predecessor, "verify_momentum_magnitude_ranking_explanation_across_git_heads",
                           return_value={**self.prior, "currentGitHead": ORIGIN["gitHead"]})):
            result = progress.reconcile_independent_science(
                private=self.private, state={}, head=ORIGIN["gitHead"], now="2026-11-29T00:00:00+00:00", cycle=1,
            )
        self.assertEqual(result["acceptedCount"], 41)
        self.assertEqual(result["higherFrontiersQuarantined"], [{"count": 42, "class": "ValueError"}])

    def test_active_registry_entry_has_executable_dispatch(self):
        registry = json.loads((ROOT / "docs/recurrence_registry.json").read_bytes())
        entry, = (row for row in registry["incidents"] if row["id"] == "BSA-20261129-329")
        self.assertEqual(_automatic_remedy_errors(entry, entry["id"], ROOT), [])


@skipUnless(os.name == "nt" and os.environ.get("BOSLA_OWNER_ACADEMIC_TESTS") == "1",
            "Original Serway and signed seventeenth V36 partition are owner-only")
class OwnerConservationSelection(TestCase):
    def test_original_serway_and_signed_seventeenth_partition(self):
        private = Path(os.environ["LOCALAPPDATA"]) / "Microvid" / "BoslaV3ReviewYoga6"
        checkpoint = admission.read_long_horizon_development(private)
        ready = {key: checkpoint[key] for key in ("gitHead", "proposalSha256")}
        _, v36, _, proof = admission._original_proof(private=private, ready=ready, historical=False)
        self.assertEqual(v36["integritySha256"], checkpoint["signedV36ReceiptSha256"])
        science.independently_check_conservation_selection_witness(proof)
        self.assertFalse(proof["academicTaskAccepted"])
