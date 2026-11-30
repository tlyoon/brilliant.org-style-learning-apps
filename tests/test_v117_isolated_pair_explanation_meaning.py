"""A62 explanation semantics, signed V36 admission, and independent restart."""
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

from app_generator.runtime import v3_isolated_pair_explanation_meaning_academic_admission as admission
from app_generator.runtime import v3_equal_energy_option_meaning_academic_admission as predecessor
from app_generator.runtime import v3_first_academic_proof_admission as first
from app_generator.runtime import v3_incremental_signed_science_progress as progress
from app_generator.runtime import v3_post_v35_semantic_task_dispatch as dispatch
from app_generator.validation import section91_isolated_pair_explanation_proof as physics
from app_generator.validation import section91_isolated_pair_explanation_meaning_proof as science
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


class IsolatedPairExplanationMeaning(TestCase):
    def setUp(self):
        self.private = Path(self.enterContext(TemporaryDirectory(dir=ROOT)))
        self.frontier = self.private / "long-horizon-development" / admission._FRONTIER
        self.source = self.private / "synthetic-identity.bin"
        self.source.write_bytes(b"synthetic identity only")
        self.source_sha = sha256(self.source.read_bytes()).hexdigest()
        draft = json.loads((ROOT / "content/chapter-9/section-9-1/package.json").read_bytes())
        self.package = _replace_in_malay(draft, "", [], dict.fromkeys((root for root, _, _ in ROOTS), 0))
        self.candidate = self.private / "candidate.json"
        self.raw = self.write_candidate(self.package)
        self.assertEqual(sha256(self.raw).hexdigest(), science._CANDIDATE_SHA)
        self.anchor = {"activityId": science._ACTIVITY, "physicalPage": 1, "passageSha256": "e" * 64,
                       "uniquePagePassageLocated": True}
        for module in (science, physics):
            self.enterContext(patch.object(module, "_SOURCE_SHA", self.source_sha))
        self.enterContext(patch.object(physics, "_source_axioms", return_value=dict.fromkeys((
            "third law", "isolated system", "time rate of change of the linear momentum",
            "defined to be the product of the mass and velocity",
        ), 3)))
        self.extract = self.enterContext(patch.object(physics, "extract_pages", return_value=PAGES))
        self.enterContext(patch.object(physics, "_source_activity_anchors", return_value=[self.anchor] * 18))

    def write_candidate(self, package):
        raw = (json.dumps(package, ensure_ascii=False, indent=2) + "\n").encode("utf8")
        self.candidate.write_bytes(raw)
        return raw

    def prove(self):
        return science.independently_prove_isolated_pair_explanation_meaning(source_pdf=self.source, candidate_path=self.candidate)

    def test_complete_explanations_rederive_individual_and_system_momentum(self):
        proof = self.prove()
        self.assertFalse(proof["academicTaskAccepted"])
        self.assertEqual((proof["kind"], proof["surfacePath"]), (science._KIND, "explanation"))
        self.assertEqual(proof["localeMeanings"], dict.fromkeys(("en", "ms", "zh"), proof["derivedMeaning"]))
        original = physics.independently_prove_isolated_pair_explanation(
            source_pdf=self.source, candidate_path=self.candidate,
        )
        self.assertEqual(proof["independentScienceWitnessSha256"], original["witnessSha256"])
        self.assertEqual(proof["surfaceSha256"], original["surfaceSha256"])
        self.assertNotEqual(proof["taskId"], original["taskId"])
        models = proof["exactVectorModels"]
        self.assertEqual(models["vectorRateCoefficients"]["systemRate"], [0, 1, 1])
        cases = models["isolatedPushFromRest"]
        self.assertEqual(len(cases), 2)
        self.assertEqual([F(case["particleMomentumChanges"][0][0]) for case in cases], [F(-3, 2), F(1)])
        for case in cases:
            self.assertEqual(case["systemMomentumBefore"], ["0", "0"])
            self.assertEqual(case["systemMomentumAfter"], ["0", "0"])
            nadia, leo = (F(delta[0]) for delta in case["particleMomentumChanges"])
            self.assertEqual(nadia, -leo)
            self.assertEqual(nadia / F(case["duration"]), F(case["mutualForceOnParticle1"][0]))
        self.assertEqual(models["noPush"]["particleMomentumChanges"], [["0", "0"], ["0", "0"]])
        self.assertEqual(models["isolatedCoMovingPair"]["systemMomentumAfter"], ["29/6", "0"])
        self.assertEqual(models["externalForceOnLeo"]["systemMomentumAfter"], ["4/3", "0"])

    def test_rehashed_locale_changes_and_incomplete_explanations_fail(self):
        for locale, before, after in (
            ("en", "pitfall", "rule"), ("en", "Leo exerts", "Nadia exerts"),
            ("en", "equal and opposite", "equal and parallel"),
            ("ms", "bukan sifar", "sifar"), ("ms", "hukum kedua", "hukum ketiga"),
            ("zh", "线动量对时间的变化率", "线动量的数值"), ("zh", "保持为零", "保持为正值"),
        ):
            with self.subTest(locale=locale, mutation=after):
                package = deepcopy(self.package)
                explanations = package["activities"][POSITION]["explanation"]
                self.assertIn(before, explanations[locale])
                explanations[locale] = explanations[locale].replace(before, after, 1)
                raw = self.write_candidate(package)
                with self.assertRaisesRegex(ValueError, "EXACT_SERWAY_AND_V20_REQUIRED"):
                    self.prove()
                with (patch.object(science, "_CANDIDATE_SHA", sha256(raw).hexdigest()),
                      self.assertRaisesRegex(ValueError, "EXPLANATION_DISAGREES_WITH_ISOLATED_PAIR_PHYSICS")):
                    self.prove()
        explanations = self.package["activities"][POSITION]["explanation"]
        with self.assertRaisesRegex(ValueError, "COMPLETE_ISOLATED_PAIR_EXPLANATION_LOCALES_REQUIRED"):
            science._parse_meanings({key: explanations[key] for key in ("en", "ms")})
        with self.assertRaisesRegex(ValueError, "UNSUPPORTED_COMPLETE_ISOLATED_PAIR_EXPLANATION"):
            science._parse_meanings({**explanations, "zh": explanations["zh"] + "附加陈述。"})
        self.extract.assert_not_called()

    def test_same_body_force_cancellation_and_wrong_system_rate_fail(self):
        evolve = science._evolve

        def cancel_both_forces_on_nadia(*args):
            result = evolve(*args)
            result["particleMomentumChanges"][0] = ["0", "0"]
            return result

        with (patch.object(science, "_evolve", side_effect=cancel_both_forces_on_nadia),
              self.assertRaisesRegex(ValueError, "INDIVIDUAL_AND_SYSTEM_MOMENTUM_NOT_DERIVED")):
            self.prove()
        rates = {**science._derive_rate(), "systemRate": [1, 1, 1]}
        with (patch.object(science, "_derive_rate", return_value=rates),
              self.assertRaisesRegex(ValueError, "INDIVIDUAL_AND_SYSTEM_MOMENTUM_NOT_DERIVED")):
            self.prove()
        self.extract.assert_not_called()

    def test_source_pin_premises_anchor_and_changes_during_extraction(self):
        with (patch.object(science, "_SOURCE_SHA", admission._SOURCE_SHA),
              self.assertRaisesRegex(ValueError, "EXACT_SERWAY_AND_V20_REQUIRED")):
            self.prove()
        self.extract.assert_not_called()
        with (patch.object(physics, "_source_axioms", return_value={}),
              self.assertRaisesRegex(ValueError, "ORIGINAL_PAIR_FORCE_PREMISES_MISSING")):
            self.prove()
        with (patch.dict(self.anchor, {"uniquePagePassageLocated": False}),
              self.assertRaisesRegex(ValueError, "ORIGINAL_SOURCE_ANCHOR_MISSING")):
            self.prove()
        for path, error in ((self.source, "SOURCE_CHANGED_DURING_EXTRACTION"),
                            (self.candidate, "SOURCE_OR_CANDIDATE_CHANGED_DURING_PROOF")):
            original = path.read_bytes()

            def change_bytes(_):
                path.write_bytes(b"changed during extraction")
                return PAGES

            with (self.subTest(path=path.name), patch.object(physics, "extract_pages", side_effect=change_bytes),
                  self.assertRaisesRegex(ValueError, error)):
                self.prove()
            path.write_bytes(original)

    def install_v36(self, ready, corruption):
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
            other, = (row for row in rows if row["taskId"] == self.science_task_id)
            self.assertNotIn("surfacePath", target)
            if corruption == "replace_with_science":
                target.update(other)
            elif corruption == "duplicate":
                other.update(target)
            if corruption:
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

    def prepare_signed_inputs(self, *, corrupt_origin=None, corrupt_current=None):
        self.task = self.prove()
        (self.private / first._SOURCE_BINDING).write_text(json.dumps({"sourcePdf": str(self.source)}), encoding="utf8")
        tasks = science.plan_full_semantic_proofs(package=self.package, source_sha256=self.source_sha)["tasks"]
        a1 = next(row["taskId"] for row in tasks if row["activityId"] == "act-mcq-01-vector-nature"
                  and row["kind"] == "MCQ_DISTRACTOR_SCIENCE")
        self.science_task_id = next(row["taskId"] for row in tasks if row["activityId"] == science._ACTIVITY
                                        and row["kind"] == "COMPLETE_SCIENTIFIC_MEANING" and row["surfacePath"] == "explanation")
        self.predecessor_task_id = next(
            row["taskId"] for row in tasks if row["activityId"] == "act-mcq-07-equal-ke-momentum-relation"
            and row["kind"] == science._KIND and row["surfacePath"] == "answerKey/options/0/label"
        )
        self.enterContext(patch.object(first, "_ID", a1))
        for module in (executor, dispatch, first, admission):
            self.enterContext(patch.object(module, "_SOURCE_SHA", self.source_sha))
        with (patch.object(executor, "_source_axioms", return_value=dict.fromkeys(map(str, range(9)), 1)),
              patch.object(executor, "extract_pages", return_value=PAGES),
              patch.object(executor, "_source_activity_anchors", return_value=[self.anchor] * 18)):
            self.folder, self.origin, audit = self.install_v36(ORIGIN, corrupt_origin)
            _, self.current, _ = self.install_v36(CURRENT, corrupt_current)
        self.ready = self.origin
        for module in (first, admission, progress):
            self.enterContext(patch.object(module, "read_long_horizon_development", side_effect=lambda _: self.ready))
        self.prior = {
            "status": "SYNTHETIC_A61_REVERIFIED",
            "acceptedAcademicTaskIds": [*(f"{i:064x}" for i in range(59)), self.predecessor_task_id],
            "independentlyAcceptedAcademicTasks": 60, "fullAcademicTasksStillOpen": 369,
            "equalEnergyOptionMeaningReceiptSha256": "f" * 64, "completeAcademicProofGatesStillOpen": 90,
            "fullAcademicActivityPASS": 0, "publicationAuthorized": False, "newProviderCalls": 0,
        }
        for module in (admission, predecessor):
            self.enterContext(patch.object(module, "verify_equal_energy_option_meaning_across_git_heads",
                                         side_effect=lambda **_: {**self.prior, "currentGitHead": self.ready["gitHead"]}))
        self.enterContext(patch.object(admission, "verify_registry_audit", return_value={
            "gitHead": ORIGIN["gitHead"], "independentlyAcceptedAcademicTasks": 2,
            "signedV36Sha256": self.origin["signedV36ReceiptSha256"], "registryReceiptSha256": audit["integritySha256"],
        }))

    def reconcile(self):
        return progress.reconcile_independent_science(
            private=self.private, state={}, head=CURRENT["gitHead"], now="2026-11-30T00:00:00+00:00", cycle=1,
        )

    def test_interrupted_admission_and_read_only_cross_head_reproof(self):
        self.prepare_signed_inputs()
        receipt = self.folder / admission._RECEIPT
        write = admission._v6_checkpoint

        def interrupt(path, body):
            if path == self.frontier:
                raise OSError("test interruption")
            return write(path, body)

        with (patch.object(admission, "_v6_checkpoint", side_effect=interrupt), self.assertRaises(OSError)):
            admission.admit_isolated_pair_explanation_meaning(private=self.private)
        before = receipt.read_bytes()
        self.assertFalse(self.frontier.exists())
        accepted = admission.admit_isolated_pair_explanation_meaning(private=self.private)
        self.assertEqual(accepted["acceptedAcademicTaskIds"], [*self.prior["acceptedAcademicTaskIds"], self.task["taskId"]])
        self.ready = self.current
        with (patch.object(admission, "_v6_checkpoint", side_effect=AssertionError("readback wrote evidence")),
              patch.object(admission, "_original_proof", wraps=admission._original_proof) as prove):
            carried = admission.admit_isolated_pair_explanation_meaning(private=self.private)
        self.assertTrue(carried["carriedAcrossGitHead"])
        self.assertEqual(carried["isolatedPairExplanationMeaningReceiptSha256"], accepted["isolatedPairExplanationMeaningReceiptSha256"])
        self.assertEqual([(call.kwargs["ready"], call.kwargs["historical"]) for call in prove.call_args_list],
                         [(ORIGIN, True), (CURRENT, False)])
        self.assertEqual(receipt.read_bytes(), before)
        result = self.reconcile()
        self.assertEqual((result["acceptedCount"], result["pendingCount"]), (61, 368))

    def test_signed_same_surface_science_row_cannot_authorize_explanation_meaning(self):
        self.prepare_signed_inputs(corrupt_origin="replace_with_science")
        with self.assertRaisesRegex(ValueError, "V36_ISOLATED_PAIR_EXPLANATION_MEANING_TASK_NOT_REPROVEN"):
            admission.admit_isolated_pair_explanation_meaning(private=self.private)
        self.assertFalse((self.folder / admission._RECEIPT).exists())
        self.assertFalse(self.frontier.exists())

    def test_duplicate_current_meaning_row_isolated_without_losing_a61(self):
        self.prepare_signed_inputs(corrupt_current="duplicate")
        admission.admit_isolated_pair_explanation_meaning(private=self.private)
        self.ready = self.current
        self.frontier.with_name(predecessor._FRONTIER).write_text("synthetic predecessor", encoding="utf8")
        result = self.reconcile()
        self.assertEqual((result["acceptedCount"], result["pendingCount"]), (60, 369))
        self.assertEqual(result["higherFrontiersQuarantined"], [{"count": 61, "class": "ValueError"}])

    def test_predecessor_and_resealed_model_digest_are_reverified(self):
        self.prepare_signed_inputs()
        receipt = self.folder / admission._RECEIPT
        digest_key = "equalEnergyOptionMeaningReceiptSha256"
        with (patch.dict(self.prior, {digest_key: ""}),
              self.assertRaisesRegex(ValueError, "SIGNED_A61_PREDECESSOR_RECEIPT_REQUIRED")):
            admission.admit_isolated_pair_explanation_meaning(private=self.private)
        self.assertFalse(receipt.exists())
        admission.admit_isolated_pair_explanation_meaning(private=self.private)
        with (patch.dict(self.prior, {"acceptedAcademicTaskIds": self.prior["acceptedAcademicTaskIds"][::-1]}),
              self.assertRaisesRegex(ValueError, "SIGNED_ISOLATED_PAIR_EXPLANATION_MEANING_CHANGED")):
            admission.verify_isolated_pair_explanation_meaning_across_git_heads(private=self.private)
        forged = json.loads(receipt.read_bytes())
        forged["newMeaningProof"]["exactVectorModelsSha256"] = "0" * 64
        del forged["integritySha256"]
        forged["integritySha256"] = science._digest(forged)
        receipt.write_text(json.dumps(forged), encoding="utf8")
        with self.assertRaisesRegex(ValueError, "SIGNED_ISOLATED_PAIR_EXPLANATION_MEANING_CHANGED"):
            admission.verify_isolated_pair_explanation_meaning_across_git_heads(private=self.private)

    def test_cli_requires_a62_readback_and_horizon_requires_a61_chain(self):
        self.prepare_signed_inputs()
        claimed = {"currentGitHead": ORIGIN["gitHead"], "academicProofTasksAccepted": 61, "fullAcademicProofTasksStillOpen": 368}
        with (patch.dict(os.environ, {"LOCALAPPDATA": str(self.private)}),
              patch.object(cli, "advance_all_eligible_academic_actions", return_value=claimed),
              patch("app_generator.runtime.v3_long_horizon_development.read_long_horizon_development", return_value=self.origin),
              patch.object(cli, "verify_isolated_pair_explanation_meaning_across_git_heads",
                           side_effect=lambda **_: admission.verify_isolated_pair_explanation_meaning_across_git_heads(private=self.private)),
              redirect_stdout(StringIO()) as output):
            self.assertEqual(cli.main([]), 2)
            self.assertFalse(json.loads(output.getvalue())["academicAcceptanceAdvanced"])
            accepted = admission.admit_isolated_pair_explanation_meaning(private=self.private)
            output.seek(0)
            output.truncate()
            self.assertEqual(cli.main([]), 0)
            self.assertEqual(json.loads(output.getvalue()), claimed)
        horizon_private = self.private / "Microvid" / "BoslaV3ReviewYoga6"
        horizon_frontier = horizon_private / "long-horizon-development" / admission._FRONTIER
        horizon_frontier.parent.mkdir(parents=True)
        horizon_frontier.write_bytes(self.frontier.read_bytes())
        checkpoint = {
            **self.origin, "consecutiveZeroProofCodeHeads": 0, "nextUnfinishedDevelopmentAction": "TEST",
            "nextActionStatus": "TEST", "sourceFreeRecoveryMayContinue": True,
            "unboundedCodeWritingAgentConfiguredHere": False, "publicationAuthorized": False,
        }
        with (patch.dict(os.environ, {"LOCALAPPDATA": str(self.private)}),
              patch.object(horizon, "read_long_horizon_development", return_value=checkpoint),
              patch.object(horizon, "verify_isolated_pair_explanation_meaning_across_git_heads", return_value=accepted) as verify,
              redirect_stdout(StringIO()) as output):
            self.assertEqual(horizon.main(), 2)
        verify.assert_called_once_with(private=horizon_private)
        self.assertEqual(json.loads(output.getvalue())["status"], "BOSLA_ISOLATED_PAIR_EXPLANATION_MEANING_FRONTIER_UNTRUSTED")

    def test_recurrence_contract_covers_normal_dispatch(self):
        entries = json.loads((ROOT / "docs/recurrence_registry.json").read_bytes())["incidents"]
        index, = (i for i, entry in enumerate(entries) if entry["id"] == "BSA-20261130-348")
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
            "Original Serway and signed eighth V36 partition are owner-only")
class OwnerIsolatedPairExplanationMeaning(TestCase):
    def test_original_serway_and_signed_eighth_partition_reprove_isolated_pair_explanation_meaning(self):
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
