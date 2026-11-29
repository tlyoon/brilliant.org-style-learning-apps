"""Falsification and restart checks for the MCQ02 translation admission."""
from contextlib import redirect_stdout
from copy import deepcopy
from fractions import Fraction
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
from app_generator.runtime import v3_post_v35_semantic_task_dispatch as dispatch
from app_generator.runtime import v3_si_explanation_meaning_academic_admission as admission
from app_generator.runtime import v3_vector_option_meaning_academic_admission as predecessor
from app_generator.validation import section91_semantic_task_executor as executor
from app_generator.validation import section91_si_explanation_meaning_proof as science
from app_generator.validation.malay_conservation_lexicon import ROOTS, _replace_in_malay
from scripts import auto_advance_bosla_academic_frontier as cli
from scripts.check_regression_contract import LEDGER_RE, _automatic_remedy_errors, _checkpoint_freshness_errors, _family_history_errors

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = {"gitHead": "a" * 40, "proposalSha256": "b" * 64}
CURRENT = {"gitHead": "c" * 40, "proposalSha256": "d" * 64}


class SiExplanationMeaning(TestCase):
    def setUp(self):
        self.private = Path(self.enterContext(TemporaryDirectory(dir=ROOT)))
        self.frontier = self.private / "long-horizon-development" / admission._FRONTIER
        self.source = self.private / "source-identity-sentinel.bin"
        self.source.write_bytes(b"synthetic identity; source extraction injected")
        self.source_sha = sha256(self.source.read_bytes()).hexdigest()
        sample = json.loads((ROOT / "content/chapter-9/section-9-1/package.json").read_bytes())
        self.package = _replace_in_malay(sample, "", [], {root: 0 for root, _, _ in ROOTS})
        self.raw = (json.dumps(self.package, ensure_ascii=False, indent=2) + "\n").encode("utf8")
        self.assertEqual(sha256(self.raw).hexdigest(), science._CANDIDATE_SHA)
        self.candidate = self.private / "candidate.json"
        self.candidate.write_bytes(self.raw)
        self.enterContext(patch.object(science, "_SOURCE_SHA", self.source_sha))
        self.axioms = self.enterContext(patch.object(science, "_source_axioms", return_value=dict.fromkeys(science._PREMISES, 1)))
        self.pages = self.enterContext(patch.object(science, "extract_pages", return_value=("", "", "")))
        self.anchor = {"activityId": science._ACTIVITY, "physicalPage": 1, "passageSha256": "e" * 64,
                       "uniquePagePassageLocated": True}
        self.anchor_reader = self.enterContext(patch.object(science, "_source_activity_anchors", return_value=[self.anchor]))

    def prove(self):
        return science.independently_prove_si_explanation_meaning(source_pdf=self.source, candidate_path=self.candidate)

    def test_complete_explanation_matches_exact_si_and_vector_derivation(self):
        proof = self.prove()
        self.assertEqual(proof["kind"], "TRILINGUAL_MEANING_EQUIVALENCE")
        self.assertEqual(proof["surfacePath"], "explanation")
        self.assertEqual(set(proof["localeMeanings"]), {"en", "ms", "zh"})
        for meaning in proof["localeMeanings"].values():
            self.assertEqual(meaning, {
                "definition": ["p", "=", "m", "v"],
                "dimensions": {"mass": [1, 0, 0], "velocity": [0, 1, -1], "momentum": [1, 1, -1]},
                "siUnits": {"mass": [1, 0, 0], "velocity": [0, 1, -1], "momentum": [1, 1, -1]},
                "scalarTimesVectorIsVector": True, "hasMagnitudeAndDirection": True,
            })
        first_model, second_model = proof["exactVectorModels"]
        self.assertEqual(first_model["momentum"], ["6/5", "8/5"])
        self.assertEqual(first_model["reversedMomentum"], ["-6/5", "-8/5"])
        self.assertEqual(first_model["heavierMomentum"], ["9/5", "12/5"])
        self.assertEqual(second_model["momentum"], ["-5/3", "4"])
        self.assertEqual(second_model["momentumMagnitudeSquared"], "169/9")
        self.assertFalse(proof["academicTaskAccepted"])

    def test_wrong_meanings_and_extra_clauses_fail_even_with_recomputed_candidate_pin(self):
        for locale, old, new, reason in (
            ("zh", "p = m v", "F = m v", "MEANING_DISAGREES"),
            ("en", "dimension M", "dimension L", "MEANING_DISAGREES"),
            ("ms", "dimensi L/T", "dimensi T/L", "MEANING_DISAGREES"),
            ("zh", "量纲为 ML/T", "量纲为 MT/L", "MEANING_DISAGREES"),
            ("ms", "unit SI kg · m/s", "unit SI kg · s/m", "MEANING_DISAGREES"),
            ("zh", "SI 单位为 kg；", "SI 单位为 s；", "MEANING_DISAGREES"),
            ("en", "SI unit m/s", "SI unit s/m", "MEANING_DISAGREES"),
            ("en", "produces a vector", "produces a scalar", "MEANING_DISAGREES"),
            ("zh", "同时具有大小和方向", "只有大小", "MEANING_DISAGREES"),
            ("ms", "arah.", "arah. Momentum linear ialah skalar.", "UNSUPPORTED_COMPLETE_SI_EXPLANATION_MEANING"),
        ):
            with self.subTest(locale=locale, change=new):
                package = deepcopy(self.package)
                explanation = package["activities"][1]["explanation"]
                self.assertIn(old, explanation[locale])
                explanation[locale] = explanation[locale].replace(old, new)
                changed = json.dumps(package).encode("utf8")
                self.candidate.write_bytes(changed)
                with self.assertRaisesRegex(ValueError, "EXACT_SERWAY_AND_V20_REQUIRED"):
                    self.prove()
                with (patch.object(science, "_CANDIDATE_SHA", sha256(changed).hexdigest()),
                      self.assertRaisesRegex(ValueError, reason)):
                    self.prove()

    def test_mcq01_malay_explanation_allows_noncancelling_momenta(self):
        explanation = self.package["activities"][0]["explanation"]
        self.assertIn("two identical objects", explanation["en"])
        self.assertIn("dua objek serupa", explanation["ms"])
        self.assertNotIn("jisim yang sama", explanation["ms"])
        masses = (Fraction(2), Fraction(3))
        velocities = (Fraction(3, 2), Fraction(-3, 2))
        self.assertEqual(abs(velocities[0]), abs(velocities[1]))
        self.assertEqual(sum(m * v for m, v in zip(masses, velocities)), Fraction(-3, 2))

    def test_source_identity_premises_anchor_and_mid_read_mutation(self):
        with (patch.object(science, "_SOURCE_SHA", admission._SOURCE_SHA),
              self.assertRaisesRegex(ValueError, "EXACT_SERWAY_AND_V20_REQUIRED")):
            self.prove()
        self.axioms.assert_not_called()
        for premise in science._PREMISES:
            self.axioms.return_value = {key: 1 for key in science._PREMISES if key != premise}
            with self.subTest(premise=premise), self.assertRaisesRegex(ValueError, "ORIGINAL_SI_PREMISES_REQUIRED"):
                self.prove()
        self.axioms.return_value = dict.fromkeys(science._PREMISES, 1)
        with (patch.dict(self.anchor, {"uniquePagePassageLocated": False}),
              self.assertRaisesRegex(ValueError, "ORIGINAL_SI_SOURCE_ANCHOR_REQUIRED")):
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
            activity = result["activityEvidenceRows"][1]
            rows = activity["evidenceRows"]
            translation, = (row for row in rows if row["taskId"] == self.task["taskId"])
            scientific, = (row for row in rows if row["kind"] == "COMPLETE_SCIENTIFIC_MEANING"
                           and row["surfaceSha256"] == translation["surfaceSha256"])
            self.assertNotIn("surfacePath", translation)
            if mutate_rows:
                mutate_rows(rows, translation, scientific)
                activity["taskCount"] = len(rows)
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

    def prepare_signed_inputs(self, *, mutate_origin=None, mutate_current=None):
        self.task = self.prove()
        (self.private / first._SOURCE_BINDING).write_text(json.dumps({"sourcePdf": str(self.source)}), encoding="utf8")
        queue = science.plan_full_semantic_proofs(package=self.package, source_sha256=self.source_sha)["tasks"]
        a1 = next(row["taskId"] for row in queue if row["activityId"] == "act-mcq-01-vector-nature"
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
        for module in (first, admission, progress, horizon):
            self.enterContext(patch.object(module, "read_long_horizon_development", side_effect=lambda _: self.ready))
        self.prior = {
            "status": "TEST_A45_REVERIFIED", "acceptedAcademicTaskIds": [f"{i:064x}" for i in range(44)],
            "independentlyAcceptedAcademicTasks": 44, "fullAcademicTasksStillOpen": 385,
            "vectorOptionMeaningReceiptSha256": "f" * 64, "completeAcademicProofGatesStillOpen": 90,
            "fullAcademicActivityPASS": 0, "publicationAuthorized": False, "newProviderCalls": 0,
        }

        def read_predecessor(**_):
            return {**self.prior, "currentGitHead": self.ready["gitHead"]}

        self.enterContext(patch.object(admission, "verify_vector_option_meaning_across_git_heads", side_effect=read_predecessor))
        self.enterContext(patch.object(predecessor, "verify_vector_option_meaning_across_git_heads", side_effect=read_predecessor))
        self.enterContext(patch.object(admission, "verify_registry_audit", return_value={
            "gitHead": ORIGIN["gitHead"], "independentlyAcceptedAcademicTasks": 2,
            "signedV36Sha256": self.origin["signedV36ReceiptSha256"], "registryReceiptSha256": audit["integritySha256"],
        }))

    def test_production_v36_rows_restart_and_reproof_on_both_heads(self):
        self.prepare_signed_inputs()
        seal = admission._v6_checkpoint

        def interrupt(path, body):
            if path == self.frontier:
                raise OSError("injected interruption")
            return seal(path, body)

        with (patch.object(admission, "_v6_checkpoint", side_effect=interrupt), self.assertRaises(OSError)):
            admission.admit_si_explanation_meaning(private=self.private)
        receipt = self.folder / admission._RECEIPT
        before = receipt.read_bytes()
        self.assertFalse(self.frontier.exists())
        accepted = admission.admit_si_explanation_meaning(private=self.private)
        self.assertEqual(accepted["acceptedAcademicTaskIds"], [*self.prior["acceptedAcademicTaskIds"], self.task["taskId"]])
        self.ready = self.current
        with (patch.object(admission, "_v6_checkpoint", side_effect=AssertionError("restart wrote a receipt")),
              patch.object(admission, "_original_proof", wraps=admission._original_proof) as original):
            carried = admission.admit_si_explanation_meaning(private=self.private)
        self.assertTrue(carried["carriedAcrossGitHead"])
        self.assertEqual(carried["acceptedAcademicTaskIds"], accepted["acceptedAcademicTaskIds"])
        self.assertEqual([(call.kwargs["ready"], call.kwargs["historical"]) for call in original.call_args_list],
                         [(ORIGIN, True), (CURRENT, False)])
        self.assertEqual(receipt.read_bytes(), before)

    def test_signed_science_row_cannot_substitute_for_explanation_translation(self):
        self.prepare_signed_inputs(mutate_origin=lambda _, translation, scientific: translation.update(scientific))
        with self.assertRaisesRegex(ValueError, "V36_SI_EXPLANATION_MEANING_TASK_NOT_REPROVEN"):
            admission.admit_si_explanation_meaning(private=self.private)
        self.assertFalse(self.frontier.exists())
        self.assertFalse((self.folder / admission._RECEIPT).exists())

    def test_resealed_current_wrong_translation_digest_preserves_prior_frontier(self):
        self.prepare_signed_inputs(mutate_current=lambda _, row, __: row.update(surfaceSha256="7" * 64))
        admission.admit_si_explanation_meaning(private=self.private)
        self.ready = self.current
        self.frontier.with_name(predecessor._FRONTIER).write_text("synthetic A45 frontier", encoding="utf8")
        result = progress.reconcile_independent_science(
            private=self.private, state={}, head=CURRENT["gitHead"], now="2026-11-29T00:00:00+00:00", cycle=1,
        )
        self.assertEqual(result["acceptedCount"], 44)
        self.assertEqual(result["higherFrontiersQuarantined"], [{"count": 45, "class": "ValueError"}])

    def test_predecessor_and_resealed_locale_meaning_are_independently_checked(self):
        self.prepare_signed_inputs()
        receipt = self.folder / admission._RECEIPT
        with (patch.dict(self.prior, {"vectorOptionMeaningReceiptSha256": "unverified"}),
              self.assertRaisesRegex(ValueError, "SIGNED_A45_PREDECESSOR_RECEIPT_REQUIRED")):
            admission.admit_si_explanation_meaning(private=self.private)
        self.assertFalse(receipt.exists())
        admission.admit_si_explanation_meaning(private=self.private)
        forged = json.loads(receipt.read_bytes())
        forged["newMeaningProof"]["localeMeanings"]["zh"]["hasMagnitudeAndDirection"] = False
        del forged["integritySha256"]
        forged["integritySha256"] = science._digest(forged)
        receipt.write_text(json.dumps(forged), encoding="utf8")
        with self.assertRaisesRegex(ValueError, "SIGNED_SI_EXPLANATION_MEANING_CHANGED"):
            admission.verify_si_explanation_meaning_across_git_heads(private=self.private)

    def test_owner_cli_requires_independent_a46_readback(self):
        self.prepare_signed_inputs()
        fake_result = {"currentGitHead": ORIGIN["gitHead"], "academicProofTasksAccepted": 45, "fullAcademicProofTasksStillOpen": 384}
        with (patch.dict(os.environ, {"LOCALAPPDATA": str(self.private)}),
              patch.object(cli, "advance_all_eligible_academic_actions", return_value=fake_result),
              patch.object(cli, "verify_si_explanation_meaning_across_git_heads",
                           side_effect=lambda **_: admission.verify_si_explanation_meaning_across_git_heads(private=self.private)),
              redirect_stdout(StringIO()) as output):
            self.assertEqual(cli.main([]), 2)
            self.assertFalse(json.loads(output.getvalue())["academicAcceptanceAdvanced"])
            admission.admit_si_explanation_meaning(private=self.private)
            output.seek(0)
            output.truncate()
            self.assertEqual(cli.main([]), 0)
            self.assertEqual(json.loads(output.getvalue()), fake_result)

    def test_active_registry_entry_has_executable_dispatch(self):
        entries = json.loads((ROOT / "docs/recurrence_registry.json").read_bytes())["incidents"]
        index, = (i for i, entry in enumerate(entries) if entry["id"] == "BSA-20261129-332")
        entry = entries[index]
        ledger = (ROOT / "docs/FAILURE_TO_FIX_LEDGER.md").read_text(encoding="utf8")
        self.assertEqual(LEDGER_RE.findall(ledger).count(entry["id"]), 1)
        self.assertEqual(_family_history_errors(entry, entry["id"], {row["id"]: row for row in entries[:index]}), [])
        self.assertEqual(_automatic_remedy_errors(entry, entry["id"], ROOT), [])
        checkpoint = (ROOT / "docs/CONTINUATION_CHECKPOINT_LATEST.md").read_text(encoding="utf8")
        self.assertEqual(_checkpoint_freshness_errors(checkpoint, entries), [])


@skipUnless(os.name == "nt" and os.environ.get("BOSLA_OWNER_ACADEMIC_TESTS") == "1",
            "Original Serway and signed second V36 partition are owner-only")
class OwnerSiExplanationMeaning(TestCase):
    def test_original_serway_and_signed_second_partition_reprove_si_explanation(self):
        private = Path(os.environ["LOCALAPPDATA"]) / "Microvid" / "BoslaV3ReviewYoga6"
        checkpoint = admission.read_long_horizon_development(private)
        ready = {key: checkpoint[key] for key in ("gitHead", "proposalSha256")}
        _, v36, _, proof = admission._original_proof(private=private, ready=ready, historical=False)
        self.assertEqual(v36["integritySha256"], checkpoint["signedV36ReceiptSha256"])
        self.assertEqual(proof["surfacePath"], "explanation")
        self.assertEqual(proof["kind"], "TRILINGUAL_MEANING_EQUIVALENCE")
        self.assertFalse(proof["academicTaskAccepted"])
