"""MCQ05 locale semantics and production V36 admission regressions."""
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
from app_generator.runtime import v3_glider_option_meaning_academic_admission as predecessor
from app_generator.runtime import v3_incremental_signed_science_progress as progress
from app_generator.runtime import v3_post_v35_semantic_task_dispatch as dispatch
from app_generator.runtime import v3_third_law_explanation_meaning_academic_admission as admission
from app_generator.runtime.v3_persistent_academic_failure_recovery import classify_owner_failure
from app_generator.validation import section91_semantic_task_executor as executor
from app_generator.validation import section91_third_law_explanation_meaning_proof as science
from app_generator.validation.malay_conservation_lexicon import ROOTS, _replace_in_malay
from scripts import auto_advance_bosla_academic_frontier as cli
from scripts.check_regression_contract import (
    LEDGER_RE, _automatic_remedy_errors, _checkpoint_freshness_errors, _family_history_errors, _python_has_test,
)

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = {"gitHead": "a" * 40, "proposalSha256": "b" * 64}
CURRENT = {"gitHead": "c" * 40, "proposalSha256": "d" * 64}
POSITION = science._POSITION - 1


class ThirdLawExplanationMeaning(TestCase):
    def setUp(self):
        self.private = Path(self.enterContext(TemporaryDirectory(dir=ROOT)))
        self.frontier = self.private / "long-horizon-development" / admission._FRONTIER
        self.source = self.private / "source-identity.bin"
        self.source.write_bytes(b"synthetic identity only")
        self.source_sha = sha256(self.source.read_bytes()).hexdigest()
        draft = json.loads((ROOT / "content/chapter-9/section-9-1/package.json").read_bytes())
        self.package = _replace_in_malay(draft, "", [], {root: 0 for root, _, _ in ROOTS})
        self.raw = (json.dumps(self.package, ensure_ascii=False, indent=2) + "\n").encode("utf8")
        self.assertEqual(sha256(self.raw).hexdigest(), science._CANDIDATE_SHA)
        self.candidate = self.private / "candidate.json"
        self.candidate.write_bytes(self.raw)
        self.anchor = {"activityId": science._ACTIVITY, "physicalPage": 1, "passageSha256": "e" * 64,
                       "uniquePagePassageLocated": True}
        self.enterContext(patch.object(science, "_SOURCE_SHA", self.source_sha))
        self.axioms = self.enterContext(patch.object(science, "_source_axioms", return_value=science._PREMISES))
        self.pages = self.enterContext(patch.object(
            science, "extract_pages", return_value=("equal in magnitude; opposite in direction", "", ""),
        ))
        self.enterContext(patch.object(science, "_source_activity_anchors", return_value=[self.anchor]))
        self.pitfall = self.enterContext(patch.object(science, "_pitfall_location", return_value=(1, "f" * 64)))

    def prove(self):
        return science.independently_prove_third_law_explanation_meaning(
            source_pdf=self.source, candidate_path=self.candidate,
        )

    def test_complete_locale_equivalence_and_exact_pair_physics(self):
        proof = self.prove()
        self.assertEqual(proof["kind"], "TRILINGUAL_MEANING_EQUIVALENCE")
        self.assertEqual(proof["surfacePath"], "explanation")
        self.assertEqual(proof["localeMeanings"], dict.fromkeys(("en", "ms", "zh"), proof["derivedMeaning"]))
        self.assertTrue(all(proof["derivedMeaning"].values()))
        self.assertFalse(proof["academicTaskAccepted"])
        self.assertEqual(proof["pitfallContextSha256"], "f" * 64)
        models = proof["exactVectorModels"]
        self.assertEqual(models["vectorRateCoefficients"]["systemRate"], [0, 1, 1])
        for case in (*models["isolatedPairs"], models["zeroInteractionControl"], models["externalForceControl"]):
            dt = F(case["duration"])
            masses = list(map(F, case["masses"]))
            velocities = [tuple(map(F, v)) for v in case["initialVelocities"]]
            force = tuple(map(F, case["mutualForceOnParticle1"]))
            ext1, ext2 = (tuple(map(F, ext)) for ext in case["externalForces"])
            forces = (tuple(f + e for f, e in zip(force, ext1)), tuple(-f + e for f, e in zip(force, ext2)))
            changes = [tuple(f * dt for f in net) for net in forces]
            before = [tuple(m * v for v in vector) for m, vector in zip(masses, velocities)]
            after = [tuple(p + dp for p, dp in zip(vector, delta)) for vector, delta in zip(before, changes)]
            self.assertEqual([tuple(map(F, row)) for row in case["particleMomentumChanges"]], changes)
            self.assertEqual(tuple(map(F, case["systemMomentumBefore"])), tuple(map(sum, zip(*before))))
            self.assertEqual(tuple(map(F, case["systemMomentumAfter"])), tuple(map(sum, zip(*after))))
        for case in models["isolatedPairs"]:
            self.assertNotIn(["0", "0"], case["particleMomentumChanges"])
            self.assertNotEqual(case["systemMomentumBefore"], ["0", "0"])
            self.assertEqual(case["systemMomentumBefore"], case["systemMomentumAfter"])
        ext = models["externalForceControl"]
        self.assertNotEqual(ext["systemMomentumBefore"], ext["systemMomentumAfter"])

    def test_nonopposing_impulse_cannot_support_the_explanation(self):
        evolve = science._evolve

        def copy_first_change_to_second(*args):
            case = evolve(*args)
            case["particleMomentumChanges"][1] = case["particleMomentumChanges"][0]
            return case

        with (patch.object(science, "_evolve", side_effect=copy_first_change_to_second),
              self.assertRaisesRegex(ValueError, "ISOLATED_PAIR_MOMENTUM_EXCHANGE_NOT_DERIVED")):
            self.prove()
        self.axioms.assert_not_called()

    def test_changed_law_causal_relation_and_scope_fail_even_with_recomputed_digest(self):
        cases = (
            ("en", "third law", "first law"),
            ("en", "common misconception", "common conclusion"),
            ("en", "precisely because", "precisely even though"),
            ("ms", "memecut dan", "bergerak pada halaju malar dan"),
            ("ms", "bertukar momentum", "mengekalkan momentum"),
            ("ms", "kepada keseluruhan sistem terpencil", "kepada zarah individu"),
            ("zh", "第三运动定律", "第一运动定律"),
            ("zh", "正是因为", "即使"),
            ("zh", "适用于孤立系统整体", "适用于单个粒子"),
        )
        for locale, old, new in cases:
            changed = deepcopy(self.package)
            explanation = changed["activities"][POSITION]["explanation"]
            with self.subTest(locale=locale, old=old):
                self.assertIn(old, explanation[locale])
                explanation[locale] = explanation[locale].replace(old, new)
                raw = json.dumps(changed).encode("utf8")
                self.candidate.write_bytes(raw)
                with self.assertRaisesRegex(ValueError, "EXACT_SERWAY_AND_V20_REQUIRED"):
                    self.prove()
                with (patch.object(science, "_CANDIDATE_SHA", sha256(raw).hexdigest()),
                      self.assertRaisesRegex(ValueError, "EXPLANATION_DISAGREES_WITH_ISOLATED_PAIR_PHYSICS")):
                    self.prove()
        self.axioms.assert_not_called()

    def test_incomplete_locales_wrong_citation_and_legacy_malay_wording_are_rejected(self):
        revised = self.package["activities"][POSITION]["explanation"]
        draft = json.loads((ROOT / "content/chapter-9/section-9-1/package.json").read_bytes())
        legacy = draft["activities"][POSITION]["explanation"]["ms"]
        with self.assertRaisesRegex(ValueError, "COMPLETE_THIRD_LAW_EXPLANATION_LOCALES_REQUIRED"):
            science._parse_meanings({"en": revised["en"], "zh": revised["zh"]})
        for locale, variant in (("ms", legacy), ("zh", revised["zh"].replace("9.1）", "9.2）")),
                                ("en", revised["en"].rsplit(". ", 1)[0] + ".")):
            with (self.subTest(locale=locale),
                  self.assertRaisesRegex(ValueError, "UNSUPPORTED_COMPLETE_THIRD_LAW_EXPLANATION")):
                science._parse_meanings({**revised, locale: variant})

    def test_source_premises_pitfall_and_both_pins_fail_closed(self):
        with (patch.object(science, "_SOURCE_SHA", admission._SOURCE_SHA),
              self.assertRaisesRegex(ValueError, "EXACT_SERWAY_AND_V20_REQUIRED") as failure):
            self.prove()
        self.assertEqual(classify_owner_failure(exit_code=2, log_excerpt=str(failure.exception)),
                         "SOURCE_OR_SIGNATURE_UNTRUSTED")
        self.pages.assert_not_called()
        for premise in science._PREMISES:
            self.axioms.return_value = {key: value for key, value in science._PREMISES.items() if key != premise}
            with self.subTest(premise=premise), self.assertRaisesRegex(ValueError, "ORIGINAL_MUTUAL_FORCE_PREMISES_REQUIRED"):
                self.prove()
        self.axioms.return_value = science._PREMISES
        with (patch.dict(self.anchor, physicalPage=2),
              self.assertRaisesRegex(ValueError, "ORIGINAL_THIRD_LAW_SOURCE_ANCHOR_REQUIRED")):
            self.prove()
        self.pitfall.side_effect = ValueError("BSA329_ORIGINAL_PITFALL_9_1_NOT_UNIQUELY_LOCATED")
        with self.assertRaisesRegex(ValueError, "ORIGINAL_PITFALL_9_1_NOT_UNIQUELY_LOCATED"):
            self.prove()
        self.pitfall.side_effect = None
        pages = self.pages.return_value
        self.pages.return_value = ("equal in magnitude", "", "")
        with self.assertRaisesRegex(ValueError, "ORIGINAL_MUTUAL_FORCE_CLAUSE_REQUIRED"):
            self.prove()
        self.pages.return_value = pages
        for path in (self.source, self.candidate):
            original = path.read_bytes()

            def mutate(_):
                path.write_bytes(b"changed during extraction")
                return pages

            with (self.subTest(file=path.name), patch.object(science, "extract_pages", side_effect=mutate),
                  self.assertRaisesRegex(ValueError, "SOURCE_OR_CANDIDATE_CHANGED_DURING_PROOF")):
                self.prove()
            path.write_bytes(original)

    def install_v36(self, ready, mutate_rows):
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
            meaning, = (row for row in rows if row["taskId"] == self.task["taskId"])
            science_row, = (row for row in rows if row["taskId"] == self.explanation_science_id)
            self.assertNotIn("surfacePath", meaning)
            self.assertEqual(meaning["surfaceSha256"], science_row["surfaceSha256"])
            if mutate_rows:
                mutate_rows(meaning, science_row)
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

    def prepare_signed_inputs(self, *, mutate_origin=None, mutate_current=None):
        self.task = self.prove()
        (self.private / first._SOURCE_BINDING).write_text(json.dumps({"sourcePdf": str(self.source)}), encoding="utf8")
        tasks = science.plan_full_semantic_proofs(package=self.package, source_sha256=self.source_sha)["tasks"]
        self.explanation_science_id, = (
            row["taskId"] for row in tasks if row["activityId"] == science._ACTIVITY
            and row["kind"] == "COMPLETE_SCIENTIFIC_MEANING" and row["surfacePath"] == "explanation"
        )
        a1 = next(row["taskId"] for row in tasks if row["activityId"] == "act-mcq-01-vector-nature"
                  and row["kind"] == "MCQ_DISTRACTOR_SCIENCE")
        self.enterContext(patch.object(first, "_ID", a1))
        for module in (executor, dispatch, first, admission):
            self.enterContext(patch.object(module, "_SOURCE_SHA", self.source_sha))
        with (patch.object(executor, "_source_axioms", return_value=dict.fromkeys(map(str, range(9)), 1)),
              patch.object(executor, "extract_pages", return_value=("", "", "")),
              patch.object(executor, "_source_activity_anchors", return_value=[self.anchor] * 18)):
            self.folder, self.origin, audit = self.install_v36(ORIGIN, mutate_origin)
            _, self.current, _ = self.install_v36(CURRENT, mutate_current)
        self.ready = self.origin
        for module in (first, admission, progress):
            self.enterContext(patch.object(module, "read_long_horizon_development", side_effect=lambda _: self.ready))
        self.prior = {
            "status": "SYNTHETIC_A53_REVERIFIED",
            "acceptedAcademicTaskIds": [self.explanation_science_id, *[f"{i:064x}" for i in range(51)]],
            "independentlyAcceptedAcademicTasks": 52, "fullAcademicTasksStillOpen": 377,
            "gliderOptionMeaningReceiptSha256": "f" * 64, "completeAcademicProofGatesStillOpen": 90,
            "fullAcademicActivityPASS": 0, "publicationAuthorized": False, "newProviderCalls": 0,
        }
        for module in (admission, predecessor):
            self.enterContext(patch.object(
                module, "verify_glider_option_meaning_across_git_heads",
                side_effect=lambda **_: {**self.prior, "currentGitHead": self.ready["gitHead"]},
            ))
        self.enterContext(patch.object(admission, "verify_registry_audit", return_value={
            "gitHead": ORIGIN["gitHead"], "independentlyAcceptedAcademicTasks": 2,
            "signedV36Sha256": self.origin["signedV36ReceiptSha256"], "registryReceiptSha256": audit["integritySha256"],
        }))

    def test_production_v36_restart_reproves_both_heads_without_rewriting(self):
        self.prepare_signed_inputs()
        receipt = self.folder / admission._RECEIPT
        write = admission._v6_checkpoint

        def interrupt(path, body):
            if path == self.frontier:
                raise OSError("synthetic interruption")
            return write(path, body)

        with (patch.object(admission, "_v6_checkpoint", side_effect=interrupt), self.assertRaises(OSError)):
            admission.admit_third_law_explanation_meaning(private=self.private)
        before = receipt.read_bytes()
        self.assertFalse(self.frontier.exists())
        admitted = admission.admit_third_law_explanation_meaning(private=self.private)
        self.assertEqual(admitted["acceptedAcademicTaskIds"], [*self.prior["acceptedAcademicTaskIds"], self.task["taskId"]])
        self.ready = self.current
        with (patch.object(admission, "_v6_checkpoint", side_effect=AssertionError("readback wrote evidence")),
              patch.object(admission, "_original_proof", wraps=admission._original_proof) as prove):
            carried = admission.admit_third_law_explanation_meaning(private=self.private)
        self.assertTrue(carried["carriedAcrossGitHead"])
        self.assertEqual(carried["acceptedAcademicTaskIds"], admitted["acceptedAcademicTaskIds"])
        self.assertEqual([(call.kwargs["ready"], call.kwargs["historical"]) for call in prove.call_args_list],
                         [(ORIGIN, True), (CURRENT, False)])
        self.assertEqual(receipt.read_bytes(), before)
        result = self.reconcile()
        self.assertEqual((result["acceptedCount"], result["pendingCount"]), (53, 376))

    def reconcile(self):
        return progress.reconcile_independent_science(
            private=self.private, state={}, head=CURRENT["gitHead"], now="2026-11-30T00:00:00+00:00", cycle=1,
        )

    def test_same_surface_a32_science_alias_cannot_create_a54_receipt(self):
        def alias(meaning, science_row):
            meaning.update({**science_row, "taskId": meaning["taskId"]})

        self.prepare_signed_inputs(mutate_origin=alias)
        with self.assertRaisesRegex(ValueError, "V36_THIRD_LAW_EXPLANATION_MEANING_TASK_NOT_REPROVEN"):
            admission.admit_third_law_explanation_meaning(private=self.private)
        self.assertFalse(self.frontier.exists())
        self.assertFalse((self.folder / admission._RECEIPT).exists())

    def test_duplicate_current_row_isolates_a54_and_preserves_a53(self):
        self.prepare_signed_inputs(mutate_current=lambda meaning, science_row: science_row.update(meaning))
        admission.admit_third_law_explanation_meaning(private=self.private)
        self.ready = self.current
        self.frontier.with_name(predecessor._FRONTIER).write_text("synthetic A53 frontier", encoding="utf8")
        result = self.reconcile()
        self.assertEqual(result["acceptedCount"], 52)
        self.assertEqual(result["higherFrontiersQuarantined"], [{"count": 53, "class": "ValueError"}])

    def test_predecessor_and_resealed_claim_are_rechecked(self):
        self.prepare_signed_inputs()
        receipt = self.folder / admission._RECEIPT
        with (patch.dict(self.prior, {"gliderOptionMeaningReceiptSha256": "missing"}),
              self.assertRaisesRegex(ValueError, "SIGNED_A53_PREDECESSOR_RECEIPT_REQUIRED")):
            admission.admit_third_law_explanation_meaning(private=self.private)
        self.assertFalse(receipt.exists())
        admission.admit_third_law_explanation_meaning(private=self.private)
        with (patch.dict(self.prior, {"gliderOptionMeaningReceiptSha256": "1" * 64}),
              self.assertRaisesRegex(ValueError, "SIGNED_THIRD_LAW_EXPLANATION_MEANING_CHANGED")):
            admission.verify_third_law_explanation_meaning_across_git_heads(private=self.private)
        forged = json.loads(receipt.read_bytes())
        forged["newMeaningProof"]["localeMeanings"]["zh"]["exchange"] = False
        del forged["integritySha256"]
        forged["integritySha256"] = science._digest(forged)
        receipt.write_text(json.dumps(forged), encoding="utf8")
        with self.assertRaisesRegex(ValueError, "SIGNED_THIRD_LAW_EXPLANATION_MEANING_CHANGED"):
            admission.verify_third_law_explanation_meaning_across_git_heads(private=self.private)

    def test_owner_cli_requires_independent_a54_readback(self):
        self.prepare_signed_inputs()
        claimed = {"currentGitHead": ORIGIN["gitHead"], "academicProofTasksAccepted": 53, "fullAcademicProofTasksStillOpen": 376}
        with (patch.dict(os.environ, {"LOCALAPPDATA": str(self.private)}),
              patch.object(cli, "advance_all_eligible_academic_actions", return_value=claimed),
              patch("app_generator.runtime.v3_long_horizon_development.read_long_horizon_development", return_value=self.origin),
              patch.object(cli, "verify_third_law_explanation_meaning_across_git_heads",
                           side_effect=lambda **_: admission.verify_third_law_explanation_meaning_across_git_heads(private=self.private)),
              redirect_stdout(StringIO()) as output):
            self.assertEqual(cli.main([]), 2)
            self.assertFalse(json.loads(output.getvalue())["academicAcceptanceAdvanced"])
            admission.admit_third_law_explanation_meaning(private=self.private)
            output.seek(0)
            output.truncate()
            self.assertEqual(cli.main([]), 0)
            self.assertEqual(json.loads(output.getvalue()), claimed)

    def test_active_registry_entry_has_executable_dispatch(self):
        entries = json.loads((ROOT / "docs/recurrence_registry.json").read_bytes())["incidents"]
        index, = (i for i, entry in enumerate(entries) if entry["id"] == "BSA-20261130-340")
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
            "Original Serway and signed fifth V36 partition are owner-only")
class OwnerThirdLawExplanationMeaning(TestCase):
    def test_original_serway_and_signed_fifth_partition_reprove_third_law_explanation_meaning(self):
        private = Path(os.environ["LOCALAPPDATA"]) / "Microvid" / "BoslaV3ReviewYoga6"
        checkpoint = admission.read_long_horizon_development(private)
        ready = {key: checkpoint[key] for key in ("gitHead", "proposalSha256")}
        _, v36, partition, proof = admission._original_proof(private=private, ready=ready, historical=False)
        self.assertEqual(v36["integritySha256"], checkpoint["signedV36ReceiptSha256"])
        self.assertEqual(proof["sourceSha256"], science._SOURCE_SHA)
        self.assertEqual(proof["kind"], "TRILINGUAL_MEANING_EQUIVALENCE")
        self.assertEqual(proof["surfacePath"], "explanation")
        self.assertTrue(all(proof["derivedMeaning"].values()))
        self.assertFalse(proof["academicTaskAccepted"])
        prior, = (row for row in partition["activity"]["evidenceRows"]
                  if row["surfaceSha256"] == proof["surfaceSha256"] and row["kind"] == "COMPLETE_SCIENTIFIC_MEANING")
        self.assertNotEqual(prior["taskId"], proof["taskId"])
