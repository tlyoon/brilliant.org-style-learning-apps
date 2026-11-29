"""A57 exact mechanics, complete locale meaning, and owner-path regressions."""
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

from app_generator.runtime import v3_equal_speed_explanation_meaning_academic_admission as admission
from app_generator.runtime import v3_first_academic_proof_admission as first
from app_generator.runtime import v3_incremental_signed_science_progress as progress
from app_generator.runtime import v3_post_v35_semantic_task_dispatch as dispatch
from app_generator.runtime import v3_third_law_prompt_meaning_academic_admission as predecessor
from app_generator.validation import section91_equal_speed_explanation_meaning_proof as science
from app_generator.validation import section91_semantic_task_executor as executor
from app_generator.validation.malay_conservation_lexicon import ROOTS, _replace_in_malay
from scripts import auto_advance_bosla_academic_frontier as cli
from scripts.check_regression_contract import (
    LEDGER_RE, _automatic_remedy_errors, _checkpoint_freshness_errors, _family_history_errors, _python_has_test,
)

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = {"gitHead": "a" * 40, "proposalSha256": "b" * 64}
CURRENT = {"gitHead": "c" * 40, "proposalSha256": "d" * 64}
POSITION = science._POSITION - 1
TEST_PAGES = ("Synthetic tokens: bowling ball / tennis ball", "test page two", "test page three")


class EqualSpeedExplanationMeaning(TestCase):
    def setUp(self):
        self.private = Path(self.enterContext(TemporaryDirectory(dir=ROOT)))
        self.frontier = self.private / "long-horizon-development" / admission._FRONTIER
        self.source = self.private / "synthetic-identity.bin"
        self.source.write_bytes(b"test identity only")
        self.source_sha = sha256(self.source.read_bytes()).hexdigest()
        draft = json.loads((ROOT / "content/chapter-9/section-9-1/package.json").read_bytes())
        self.package = _replace_in_malay(draft, "", [], dict.fromkeys((root for root, _, _ in ROOTS), 0))
        self.raw = (json.dumps(self.package, ensure_ascii=False, indent=2) + "\n").encode("utf8")
        self.assertEqual(sha256(self.raw).hexdigest(), science._CANDIDATE_SHA)
        self.candidate = self.private / "candidate.json"
        self.candidate.write_bytes(self.raw)
        self.anchor = {"activityId": science._ACTIVITY, "physicalPage": 1, "passageSha256": "e" * 64,
                       "uniquePagePassageLocated": True}
        self.enterContext(patch.object(science, "_SOURCE_SHA", self.source_sha))
        self.axioms = self.enterContext(patch.object(science, "_source_axioms", return_value=dict.fromkeys(science._PREMISES, 1)))
        self.pages = self.enterContext(patch.object(science, "extract_pages", return_value=TEST_PAGES))
        self.enterContext(patch.object(science, "_source_activity_anchors", return_value=[self.anchor]))

    def prove(self):
        return science.independently_prove_equal_speed_explanation_meaning(source_pdf=self.source, candidate_path=self.candidate)

    def test_complete_explanations_agree_with_exact_vector_and_scalar_models(self):
        proof = self.prove()
        self.assertEqual((proof["kind"], proof["surfacePath"]), ("TRILINGUAL_MEANING_EQUIVALENCE", "explanation"))
        self.assertEqual(proof["localeMeanings"], dict.fromkeys(("en", "ms", "zh"), proof["derivedMeaning"]))
        self.assertTrue(all(proof["derivedMeaning"].values()))
        self.assertFalse(proof["academicTaskAccepted"])
        self.assertNotIn("bowling ball", json.dumps(proof))
        models = proof["exactVectorModels"]
        self.assertEqual(models[0]["velocities"], [["0", "3"], ["3", "0"]])
        for model in models:
            truck, car = (tuple(map(F, p)) for p in model["momenta"])
            heavy, light = map(F, model["masses"])
            speed_sq = F(model["commonSpeedSquared"])
            self.assertEqual(sum(a * b for a, b in zip(truck, car, strict=True)), 0)
            self.assertGreater(sum(p * p for p in truck), sum(p * p for p in car))
            self.assertEqual(tuple(map(F, model["kineticEnergies"])), (heavy * speed_sq / 2, light * speed_sq / 2))
            self.assertEqual(tuple(map(F, model["reversedTruckMomentum"])), tuple(-p for p in truck))
            self.assertEqual(model["reversedTruckEnergy"], model["turnedTruckEnergy"])
            self.assertNotEqual(model["turnedTruckMomentum"], model["momenta"][0])

    def test_scalar_or_direction_regression_cannot_produce_proof(self):
        motion = science._motion

        def wrong_energy(mass, velocity):
            p, _ = motion(mass, velocity)
            return p, mass * velocity[0]

        def wrong_direction(mass, velocity):
            p, k = motion(mass, velocity)
            return (p[1], p[0]), k

        with (patch.object(science, "_motion", side_effect=wrong_energy),
              self.assertRaisesRegex(ValueError, "VECTOR_SCALAR_DIRECTION_CONTROLS_NOT_DERIVED")):
            self.prove()
        with (patch.object(science, "_motion", side_effect=wrong_direction),
              self.assertRaisesRegex(ValueError, "EQUAL_SPEED_MASS_ORDER_AND_VELOCITY_DIRECTION_NOT_DERIVED")):
            self.prove()
        self.axioms.assert_not_called()

    def test_locale_meaning_drift_fails_even_with_a_recomputed_candidate_pin(self):
        for locale, original, replacement in (
            ("en", "same speed", "different speed"),
            ("en", "vector quantity", "scalar quantity"),
            ("ms", "laju yang sama", "laju yang berbeza"),
            ("ms", "terlepas pandang", "memahami"),
            ("zh", "一个矢量", "一个标量"),
            ("zh", "速度的空间方向", "力的空间方向"),
        ):
            with self.subTest(locale=locale, original=original):
                package = deepcopy(self.package)
                explanation = package["activities"][POSITION]["explanation"]
                self.assertIn(original, explanation[locale])
                explanation[locale] = explanation[locale].replace(original, replacement, 1)
                raw = json.dumps(package).encode("utf8")
                self.candidate.write_bytes(raw)
                with self.assertRaisesRegex(ValueError, "EXACT_SERWAY_AND_V20_REQUIRED"):
                    self.prove()
                with (patch.object(science, "_CANDIDATE_SHA", sha256(raw).hexdigest()),
                      self.assertRaisesRegex(ValueError, "EXPLANATION_DISAGREES_WITH_EQUAL_SPEED_PHYSICS")):
                    self.prove()
        self.axioms.assert_not_called()

    def test_incomplete_or_extended_explanation_fails(self):
        explanation = self.package["activities"][POSITION]["explanation"]
        with self.assertRaisesRegex(ValueError, "COMPLETE_EQUAL_SPEED_EXPLANATION_LOCALES_REQUIRED"):
            science._parse_meanings({key: explanation[key] for key in ("en", "ms")})
        for text in ("", explanation["zh"] + "额外陈述。"):
            with self.assertRaisesRegex(ValueError, "UNSUPPORTED_COMPLETE_EQUAL_SPEED_EXPLANATION"):
                science._parse_meanings({**explanation, "zh": text})

    def test_exact_source_premises_anchor_and_cited_example_are_required(self):
        with (patch.object(science, "_SOURCE_SHA", admission._SOURCE_SHA),
              self.assertRaisesRegex(ValueError, "EXACT_SERWAY_AND_V20_REQUIRED")):
            self.prove()
        self.pages.assert_not_called()
        with (patch.object(science, "_source_axioms", return_value={}),
              self.assertRaisesRegex(ValueError, "ORIGINAL_VECTOR_AND_ENERGY_PREMISES_REQUIRED")):
            self.prove()
        with (patch.dict(self.anchor, uniquePagePassageLocated=False),
              self.assertRaisesRegex(ValueError, "ORIGINAL_EQUAL_SPEED_SOURCE_ANCHOR_REQUIRED")):
            self.prove()
        for pages in (("bowling ball", "tennis ball", ""), (TEST_PAGES[0], TEST_PAGES[0], "")):
            with (patch.object(science, "extract_pages", return_value=pages),
                  self.assertRaisesRegex(ValueError, "ORIGINAL_BALL_COMPARISON_LOCATION_REQUIRED")):
                self.prove()
        for path in (self.source, self.candidate):
            before = path.read_bytes()

            def change_bytes(_):
                path.write_bytes(b"modified during extraction")
                return TEST_PAGES

            with (self.subTest(path=path.name), patch.object(science, "extract_pages", side_effect=change_bytes),
                  self.assertRaisesRegex(ValueError, "SOURCE_OR_CANDIDATE_CHANGED_DURING_PROOF")):
                self.prove()
            path.write_bytes(before)

    def install_v36(self, ready, corrupt_row=False):
        folder = self.private / "owner-five-stage-completion" / ready["gitHead"] / ready["proposalSha256"]
        folder.mkdir(parents=True)
        (folder / dispatch._CANDIDATE).write_bytes(self.raw)
        v35 = admission._v6_checkpoint(folder / dispatch._V35, {
            **ready, "status": dispatch._STATUS35, "sourceSha256": self.source_sha,
            "revisedCandidateSha256": science._CANDIDATE_SHA, "trilingualPromptRoleCuesChecked": 27,
            "trilingualFirstItemRoleCuesChecked": 27, "fullAcademicPASS": 0, "publicationAuthorized": False,
        })

        def build_rows(**kwargs):
            evidence = executor.audit_semantic_backlog(**kwargs)
            rows = evidence["activityEvidenceRows"][POSITION]["evidenceRows"]
            target, = (row for row in rows if row["taskId"] == self.task["taskId"])
            scientific, = (row for row in rows if row["taskId"] == self.science_task_id)
            self.assertNotIn("surfacePath", target)
            self.assertEqual(target["surfaceSha256"], scientific["surfaceSha256"])
            if corrupt_row:
                target.update({**scientific, "taskId": target["taskId"]})
                evidence["activityEvidenceRowsSha256"] = science._digest(evidence["activityEvidenceRows"])
            return evidence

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

    def prepare_signed_inputs(self, *, corrupt_origin=False, corrupt_current=False):
        self.task = self.prove()
        (self.private / first._SOURCE_BINDING).write_text(json.dumps({"sourcePdf": str(self.source)}), encoding="utf8")
        tasks = science.plan_full_semantic_proofs(package=self.package, source_sha256=self.source_sha)["tasks"]
        self.science_task_id, = (row["taskId"] for row in tasks if row["activityId"] == science._ACTIVITY
                                 and row["kind"] == "COMPLETE_SCIENTIFIC_MEANING" and row["surfacePath"] == "explanation")
        a1 = next(row["taskId"] for row in tasks if row["activityId"] == "act-mcq-01-vector-nature"
                  and row["kind"] == "MCQ_DISTRACTOR_SCIENCE")
        self.enterContext(patch.object(first, "_ID", a1))
        for module in (executor, dispatch, first, admission):
            self.enterContext(patch.object(module, "_SOURCE_SHA", self.source_sha))
        with (patch.object(executor, "_source_axioms", return_value=dict.fromkeys(map(str, range(9)), 1)),
              patch.object(executor, "extract_pages", return_value=TEST_PAGES),
              patch.object(executor, "_source_activity_anchors", return_value=[self.anchor] * 18)):
            self.folder, self.origin, audit = self.install_v36(ORIGIN, corrupt_origin)
            _, self.current, _ = self.install_v36(CURRENT, corrupt_current)
        self.ready = self.origin
        for module in (first, admission, progress):
            self.enterContext(patch.object(module, "read_long_horizon_development", side_effect=lambda _: self.ready))
        self.prior = {
            "status": "SYNTHETIC_A56_REVERIFIED",
            "acceptedAcademicTaskIds": [*[f"{i:064x}" for i in range(54)], self.science_task_id],
            "independentlyAcceptedAcademicTasks": 55, "fullAcademicTasksStillOpen": 374,
            "thirdLawPromptMeaningReceiptSha256": "f" * 64, "completeAcademicProofGatesStillOpen": 90,
            "fullAcademicActivityPASS": 0, "publicationAuthorized": False, "newProviderCalls": 0,
        }
        for module in (admission, predecessor):
            self.enterContext(patch.object(
                module, "verify_third_law_prompt_meaning_across_git_heads",
                side_effect=lambda **_: {**self.prior, "currentGitHead": self.ready["gitHead"]},
            ))
        self.enterContext(patch.object(admission, "verify_registry_audit", return_value={
            "gitHead": ORIGIN["gitHead"], "independentlyAcceptedAcademicTasks": 2,
            "signedV36Sha256": self.origin["signedV36ReceiptSha256"], "registryReceiptSha256": audit["integritySha256"],
        }))

    def reconcile(self):
        return progress.reconcile_independent_science(
            private=self.private, state={}, head=CURRENT["gitHead"], now="2026-11-30T00:00:00+00:00", cycle=1,
        )

    def test_real_v36_row_shape_admits_then_read_only_restart_reproves_both_heads(self):
        self.prepare_signed_inputs()
        receipt = self.folder / admission._RECEIPT
        write = admission._v6_checkpoint

        def interrupt(path, body):
            if path == self.frontier:
                raise OSError("test interruption")
            return write(path, body)

        with (patch.object(admission, "_v6_checkpoint", side_effect=interrupt), self.assertRaises(OSError)):
            admission.admit_equal_speed_explanation_meaning(private=self.private)
        before = receipt.read_bytes()
        self.assertLess(len(before), 12000)
        self.assertFalse(self.frontier.exists())
        accepted = admission.admit_equal_speed_explanation_meaning(private=self.private)
        self.assertEqual(accepted["acceptedAcademicTaskIds"], [*self.prior["acceptedAcademicTaskIds"], self.task["taskId"]])
        self.ready = self.current
        with (patch.object(admission, "_v6_checkpoint", side_effect=AssertionError("readback wrote evidence")),
              patch.object(admission, "_original_proof", wraps=admission._original_proof) as prove):
            carried = admission.admit_equal_speed_explanation_meaning(private=self.private)
        self.assertTrue(carried["carriedAcrossGitHead"])
        self.assertEqual(carried["acceptedAcademicTaskIds"], accepted["acceptedAcademicTaskIds"])
        self.assertEqual([(call.kwargs["ready"], call.kwargs["historical"]) for call in prove.call_args_list],
                         [(ORIGIN, True), (CURRENT, False)])
        self.assertEqual(receipt.read_bytes(), before)
        result = self.reconcile()
        self.assertEqual((result["acceptedCount"], result["pendingCount"]), (56, 373))

    def test_same_surface_science_row_cannot_be_admitted_as_equivalence(self):
        self.prepare_signed_inputs(corrupt_origin=True)
        with self.assertRaisesRegex(ValueError, "V36_EQUAL_SPEED_EXPLANATION_MEANING_TASK_NOT_REPROVEN"):
            admission.admit_equal_speed_explanation_meaning(private=self.private)
        self.assertFalse((self.folder / admission._RECEIPT).exists())
        self.assertFalse(self.frontier.exists())

    def test_failed_current_head_isolates_a57_and_preserves_a56_progress(self):
        self.prepare_signed_inputs(corrupt_current=True)
        admission.admit_equal_speed_explanation_meaning(private=self.private)
        self.ready = self.current
        self.frontier.with_name(predecessor._FRONTIER).write_text("synthetic predecessor", encoding="utf8")
        result = self.reconcile()
        self.assertEqual(result["acceptedCount"], 55)
        self.assertEqual(result["higherFrontiersQuarantined"], [{"count": 56, "class": "ValueError"}])

    def test_predecessor_and_resealed_model_digest_are_rechecked(self):
        self.prepare_signed_inputs()
        receipt = self.folder / admission._RECEIPT
        with (patch.dict(self.prior, {"thirdLawPromptMeaningReceiptSha256": ""}),
              self.assertRaisesRegex(ValueError, "SIGNED_A56_PREDECESSOR_RECEIPT_REQUIRED")):
            admission.admit_equal_speed_explanation_meaning(private=self.private)
        self.assertFalse(receipt.exists())
        admission.admit_equal_speed_explanation_meaning(private=self.private)
        with (patch.dict(self.prior, {"thirdLawPromptMeaningReceiptSha256": "1" * 64}),
              self.assertRaisesRegex(ValueError, "SIGNED_EQUAL_SPEED_EXPLANATION_MEANING_CHANGED")):
            admission.verify_equal_speed_explanation_meaning_across_git_heads(private=self.private)
        forged = json.loads(receipt.read_bytes())
        forged["newMeaningProof"]["exactVectorModelsSha256"] = "0" * 64
        del forged["integritySha256"]
        forged["integritySha256"] = science._digest(forged)
        receipt.write_text(json.dumps(forged), encoding="utf8")
        with self.assertRaisesRegex(ValueError, "SIGNED_EQUAL_SPEED_EXPLANATION_MEANING_CHANGED"):
            admission.verify_equal_speed_explanation_meaning_across_git_heads(private=self.private)

    def test_owner_cli_requires_independent_a57_readback(self):
        self.prepare_signed_inputs()
        claimed = {"currentGitHead": ORIGIN["gitHead"], "academicProofTasksAccepted": 56, "fullAcademicProofTasksStillOpen": 373}
        with (patch.dict(os.environ, {"LOCALAPPDATA": str(self.private)}),
              patch.object(cli, "advance_all_eligible_academic_actions", return_value=claimed),
              patch("app_generator.runtime.v3_long_horizon_development.read_long_horizon_development", return_value=self.origin),
              patch.object(cli, "verify_equal_speed_explanation_meaning_across_git_heads",
                           side_effect=lambda **_: admission.verify_equal_speed_explanation_meaning_across_git_heads(private=self.private)),
              redirect_stdout(StringIO()) as output):
            self.assertEqual(cli.main([]), 2)
            self.assertFalse(json.loads(output.getvalue())["academicAcceptanceAdvanced"])
            admission.admit_equal_speed_explanation_meaning(private=self.private)
            output.seek(0)
            output.truncate()
            self.assertEqual(cli.main([]), 0)
            self.assertEqual(json.loads(output.getvalue()), claimed)

    def test_recurrence_contract_covers_normal_dispatch(self):
        entries = json.loads((ROOT / "docs/recurrence_registry.json").read_bytes())["incidents"]
        index, = (i for i, entry in enumerate(entries) if entry["id"] == "BSA-20261130-343")
        entry = entries[index]
        ledger = (ROOT / "docs/FAILURE_TO_FIX_LEDGER.md").read_text(encoding="utf8")
        self.assertEqual(LEDGER_RE.findall(ledger).count(entry["id"]), 1)
        self.assertEqual(_family_history_errors(entry, entry["id"], {row["id"]: row for row in entries[:index]}), [])
        self.assertEqual(_automatic_remedy_errors(entry, entry["id"], ROOT), [])
        for case in entry["regressions"]:
            with self.subTest(marker=case["marker"]):
                source = (ROOT / case["path"]).read_text(encoding="utf8")
                self.assertTrue(_python_has_test(source, case["marker"]))
        checkpoint = (ROOT / "docs/CONTINUATION_CHECKPOINT_LATEST.md").read_text(encoding="utf8")
        self.assertEqual(_checkpoint_freshness_errors(checkpoint, entries), [])


@skipUnless(os.name == "nt" and os.environ.get("BOSLA_OWNER_ACADEMIC_TESTS") == "1",
            "Original Serway and signed sixth V36 partition are owner-only")
class OwnerEqualSpeedExplanationMeaning(TestCase):
    def test_original_serway_and_signed_sixth_partition_reprove_equal_speed_explanation_meaning(self):
        private = Path(os.environ["LOCALAPPDATA"]) / "Microvid" / "BoslaV3ReviewYoga6"
        checkpoint = admission.read_long_horizon_development(private)
        ready = {key: checkpoint[key] for key in ("gitHead", "proposalSha256")}
        _, v36, partition, proof = admission._original_proof(private=private, ready=ready, historical=False)
        self.assertEqual(v36["integritySha256"], checkpoint["signedV36ReceiptSha256"])
        self.assertEqual(proof["sourceSha256"], science._SOURCE_SHA)
        self.assertEqual(proof["taskId"], "38a7565ca2dff90c1758c6ddd46638cfda1356fb63040f654ce0dd06b5242f72")
        self.assertEqual((proof["kind"], proof["surfacePath"]), ("TRILINGUAL_MEANING_EQUIVALENCE", "explanation"))
        self.assertTrue(all(all(meaning.values()) for meaning in proof["localeMeanings"].values()))
        self.assertFalse(proof["academicTaskAccepted"])
        self.assertEqual(sum(row["taskId"] == proof["taskId"] for row in partition["activity"]["evidenceRows"]), 1)
