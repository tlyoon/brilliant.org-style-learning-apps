"""BSA221 owner five-stage contract: fake-only functional and fault controls.

No mock results here are real Chapter9 science, institutional permission,
Genuine CI, Chrome release acceptance or production publication authority.
"""
from contextlib import ExitStack, redirect_stderr, redirect_stdout
from copy import deepcopy
from io import StringIO
from pathlib import Path
import json
import os
from subprocess import CompletedProcess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from app_generator.runtime import v3_five_stage_completion as v
from app_generator.runtime import v3_versioned_readiness as readiness_mod
from app_generator.runtime import v3_public_bundle_handoff as bundle_handoff
from app_generator.runtime import v3_public_deployment_scope as scope
from app_generator.runtime import v3_pinned_public_release_proposal as proposal
from app_generator.runtime import v3_public_release_browser_acceptance as browser_stage
from app_generator.runtime import v3_private_public_patch_rehearsal as v11_stage
from app_generator.runtime import v3_private_nonmerging_pr_readiness as v12_stage
from app_generator.runtime import v3_public_nonmerging_draft_pr as v13_stage
from app_generator.runtime import v3_public_pr_independent_browser_acceptance as v14_stage
from app_generator.runtime import v3_global_post_pr_readonly_roadmap as v15_stage
from app_generator.runtime import v3_public_pr_security_accessibility as v16_stage
from app_generator.runtime import v3_persistent_academic_failure_recovery as recovery
from scripts import run_v3_yoga6_acceptance as acceptance
from scripts import run_v3_yoga6_five_stage as child_worker
from scripts import run_v3_yoga6_recovery_worker as worker


class FiveStageSyntheticTests(unittest.TestCase):
    def setUp(self):
        folder=TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root=Path(folder.name)
        self.repo=self.root/"repo"
        self.repo.mkdir()
        # Mocked child process contract still requires a real mock script
        # entrypoint on disk: don't relax the production safety guard.
        child=self.repo/"scripts"/"run_v3_yoga6_five_stage.py"
        child.parent.mkdir()
        child.write_text("synthetic only")
        # Fake-only reference summaries with the later C3 status taking
        # precedence over obsolete HTTP402. Never copy real private PDFs.
        docs=self.repo/"docs"
        docs.mkdir()
        (docs/"FINITE_GLOBAL_CODEBASE_DISPOSITION_20261104.md").write_text(
            "CURRENT-STATUS CORRECTION: FAILED_LIMITED_CAMPAIGN")
        (docs/"C3_POST_BILLING_RECONCILIATION_20261104.md").write_text(
            "PROVIDER_ACCESS_RECOVERED, FAILED_LIMITED_CAMPAIGN, "
            "RESPONSE_CONTRACT_ERROR, No third campaign, "
            "zero responsive checks")
        gate=self.repo/"app_generator"/"runtime"
        gate.mkdir(parents=True)
        (gate/"academic_release.py").write_text(
            "def enforce_academic_release_gate(x): "
            "return read_private_release_receipt(x)")
        self.local=self.root/"local"
        self.private=self.local/"Microvid"/"owner"
        self.private.mkdir(parents=True)
        self.head="a"*40
        self.source="b"*64
        self.readiness={
            "status":"VERSIONED_SCIENCE_BROWSER_AND_CI_VERIFIED_UNADMITTED",
            "sourceVersionOnly":True,
            "publicationAuthorized":False,
            "exactHeadHostedCiSuccess":True,
            "codeWorkingTreeClean":True,
            "proposedContentScientificCoverage":108,
            "realChromeChecks":698,"realChromeActivities":108,
            "gitHead":self.head,"proposalSha256":self.source,
            "integritySha256":"c"*64,"browserReceiptSha256":"d"*64,
        }
        self.packages=[(n,json.dumps({"activities":[{"id":f"i{i}"} for i in range(18)]}).encode("utf8"),
                       [{"id":str(i)} for i in range(18)]) for n in range(1,7)]
        self.browser={"renderedChecks":698,"all108ActivitiesVisited":True,
                      "allLocaleViewportPromptChecks":648}
        self.calls={"stage":0,"browser":0}

    def _stage(self,path,packages):
        self.calls["stage"]+=1
        app=path/"app"
        app.mkdir()
        (app/"rc1-chapter9-draft.html").write_text("trusted test-only")
        for i in range(16):
            (app/f"module-{i}.js").write_text(f"fixture source {i}")
        for number,raw,_ in packages:
            dest=(path/"content"/"chapter-9"/f"section-9-{number}"/"package.json")
            dest.parent.mkdir(parents=True)
            dest.write_bytes(raw)
        roster=path/"local-pilot"
        roster.mkdir()
        (roster/"roster.json").write_text("{}")

    def _exercise(self,path,packages):
        self.calls["browser"]+=1
        # Real browser is tested separately in live Yoga6 normal path.
        return self.browser

    def invoke(self,*,exercise=True):
        with ExitStack() as stack:
            stack.enter_context(patch.dict(os.environ,
                {"LOCALAPPDATA":str(self.local)}))
            stack.enter_context(patch.object(v,"_read_previous",
                return_value=self.readiness))
            stack.enter_context(patch.object(v,"_source_bound_packages",
                return_value=(self.source,self.packages)))
            stack.enter_context(patch.object(v,"_static_privacy",
                return_value={
                    "sourceContentSensitiveFieldCount":0,
                    "checkedRuntimeSourceFiles":6,
                    "personalStudentRecordsUsed":False,
                    "institutionalPrivacyCertificationClaimed":False,
                    "technicalPrivacyChecksPassed":True,
                }))
            stack.enter_context(patch.object(v,"_stage_site",
                side_effect=self._stage))
            stack.enter_context(patch.object(v,"_exercise",
                side_effect=self._exercise))
            stack.enter_context(patch.object(readiness_mod,
                "_git_info",return_value=(self.head,"feature/test")))
            stack.enter_context(patch.object(readiness_mod,
                "_git_clean",return_value=True))
            return v.run_five_stage_completion(
                self.repo,self.private,self.readiness,
                exercise_candidate=exercise,native_release_adapter=False)

    def test_owner_five_stages_advance_without_publication(self):
        answer=self.invoke()
        self.assertEqual(answer["completedStageCount"],5)
        self.assertEqual(answer["realPrivateCandidateBrowserChecks"],698)
        self.assertTrue(answer["versionedCourseInternalAdmission"])
        self.assertFalse(answer["publicV3ReleaseReceiptMinted"])
        self.assertFalse(answer["publicationAuthorized"])
        self.assertEqual(self.calls["browser"],1)
        self.assertTrue(answer["sourceFreeDownstreamAdapterVerified"])
        self.assertEqual(
            answer["historicalFiniteC3Result"],
            "C3_FAILED_LIMITED_CAMPAIGN_RECONCILED_READ_ONLY")
        self.assertTrue(all(x["status"] in (
            "PASS_PRIVATE_ONLY","READY_FOR_NEXT_AUTHORIZED_STAGE")
            for x in answer["stages"]))

    def test_saved_checkpoints_resume_idempotently_without_second_browser(self):
        first=self.invoke()
        later=self.invoke(exercise=False)
        self.assertEqual(first,later)
        self.assertEqual(self.calls["browser"],1)

    def test_corrupt_source_content_in_staged_private_candidate_rejected(self):
        self.invoke()
        staged=v._candidate_dir(self.private,self.head,self.source)
        target=staged/"content"/"chapter-9"/"section-9-1"/"package.json"
        target.write_bytes(b"corruption")
        with self.assertRaisesRegex(ValueError,
                "STALE_EXISTING_CANDIDATE"):
            self.invoke(exercise=False)

    def test_corrupt_staged_javascript_rejected_on_restart(self):
        self.invoke()
        staged=v._candidate_dir(self.private,self.head,self.source)
        (staged/"app"/"module-6.js").write_text("malicious")
        with self.assertRaisesRegex(ValueError,
                "STALE_EXISTING_CANDIDATE"):
            self.invoke(exercise=False)

    def test_unauthorized_publication_rejected_before_checkpoint_write(self):
        with TemporaryDirectory() as root:
            folder=Path(root)
            payload={"gitHead":self.head,"proposalSha256":self.source,
                     "status":"PASS_PRIVATE_ONLY",
                     "publicationAuthorized":True,
                     "publicDeployExecuted":False}
            with self.assertRaisesRegex(ValueError,"UNSAFE_RELEASE_CLAIM"):
                v._save_stage(folder,v._STAGE_NAMES[0],payload)

    def test_tampered_signed_checkpoint_fails_closed(self):
        self.invoke()
        file=(self.private/v._BASE/self.head/self.source/
              (v._STAGE_NAMES[0]+".json"))
        saved=json.loads(file.read_text())
        saved["publicationAuthorized"]=True
        file.write_text(json.dumps(saved))
        with self.assertRaisesRegex(ValueError,"CHECKPOINT_INTEGRITY_ERROR"):
            self.invoke(exercise=False)

    def test_future_stage_executes_real_sourcefree_historical_c3_precedence(self):
        answer=self.invoke()
        self.assertTrue(answer["sourceFreeDownstreamAdapterVerified"])
        stage=(self.private/v._BASE/self.head/self.source/
               (v._STAGE_NAMES[4]+".json"))
        doc=json.loads(stage.read_text(encoding="utf8"))
        history=doc["historicalFiniteC3Reconciliation"]
        self.assertTrue(doc["sourceFreeDownstreamWorkExecuted"])
        self.assertEqual(history["completedDraftsInRecordedReconciliation"],2)
        self.assertTrue(history["historicalProvider402SupersededByAuthenticatedSourceFreeRecovery"])
        self.assertFalse(history["historicalThirdCampaignAllowed"])
        self.assertEqual(history["newSourceBearingPDFCalls"],0)
        self.assertFalse(doc["publicationAuthorized"])

    def test_older_http402_without_later_reconciliation_must_fail_closed(self):
        self.repo.joinpath(
            "docs","C3_POST_BILLING_RECONCILIATION_20261104.md"
        ).write_text("BLOCKED_EXTERNAL only")
        with self.assertRaisesRegex(ValueError,
                "C3_STALE_OR_CONTRADICTORY_HISTORY"):
            self.invoke()
        self.assertFalse((self.private/v._BASE/self.head/self.source/
                  (v._STAGE_NAMES[4]+".json")).exists())

    def test_existing_public_release_gate_must_remain_attested(self):
        gate=self.repo/"app_generator"/"runtime"/"academic_release.py"
        gate.write_text("def unsafe_release(): return True")
        with self.assertRaisesRegex(ValueError,
                "PUBLIC_V3_GATE_WEAKENED"):
            self.invoke()

    def test_broken_private_qa_does_not_become_real_acceptance(self):
        self.browser["renderedChecks"]=697
        with self.assertRaisesRegex(ValueError,
                "REAL_PREVIEW_BROWSER_DID_NOT_PASS"):
            self.invoke()
        self.assertFalse((self.private/v._BASE/self.head/self.source/
                (v._STAGE_NAMES[3]+".json")).exists())

    def test_missing_real_chrome_never_mock_accepted(self):
        with self.assertRaisesRegex(ValueError,
                "REAL_PREVIEW_BROWSER_REQUIRED"):
            self.invoke(exercise=False)

    def test_missing_model_source_readiness_fails_without_any_stage(self):
        self.readiness["proposedContentScientificCoverage"]=107
        with self.assertRaisesRegex(ValueError,
                "GENUINE_READINESS_REQUIRED"):
            self.invoke()
        self.assertEqual(self.calls["stage"],0)

    def test_stale_git_ci_fails_without_any_stage(self):
        self.readiness["exactHeadHostedCiSuccess"]=False
        with self.assertRaisesRegex(ValueError,
                "GENUINE_READINESS_REQUIRED"):
            self.invoke()
        self.assertEqual(self.calls["stage"],0)

    def test_source_repo_changed_during_run_fails_closed(self):
        with patch.dict(os.environ,{"LOCALAPPDATA":str(self.local)}):
            with patch.object(readiness_mod,"_git_clean",return_value=False):
                with self.assertRaisesRegex(ValueError,"GENUINE_READINESS_REQUIRED"):
                    v.run_five_stage_completion(
                        self.repo,self.private,
                        {**self.readiness,"codeWorkingTreeClean":False})

    def test_strict_private_root_refuses_repository_location(self):
        with patch.dict(os.environ,{"LOCALAPPDATA":str(self.local)}):
            with self.assertRaisesRegex(ValueError,
                    "UNSAFE_WORKSTATION_ROOT"):
                v.run_five_stage_completion(
                    self.repo,self.repo,self.readiness)

    def test_unauthorized_source_asset_extension_rejected(self):
        self.invoke()
        site=v._candidate_dir(self.private,self.head,self.source)
        (site/"copied-textbook.pdf").write_bytes(b"fake PDF")
        with self.assertRaisesRegex(ValueError,
                "UNAUTHORIZED_CANDIDATE_ASSET"):
            self.invoke(exercise=False)

    def test_private_student_field_detected(self):
        fake=self.packages
        fake[0][2][0]["studentEmail"]="secret"
        source=self.repo/"app"
        source.mkdir()
        for key in ("app.js","course-preview.js","rc1-chapter9-bridge.js",
                    "rc1-course-routing.js","rc1-course-diagnostic.js",
                    "visual-renderers.js"):
            (source/key).write_text("safe")
        with self.assertRaisesRegex(ValueError,
                "PRIVATE_STUDENT_FIELD_IN_CONTENT"):
            v._static_privacy(self.repo,fake)

    def test_nonlocal_exfiltration_api_detected(self):
        source=self.repo/"app"
        source.mkdir()
        for key in ("app.js","course-preview.js","rc1-chapter9-bridge.js",
                    "rc1-course-routing.js","rc1-course-diagnostic.js",
                    "visual-renderers.js"):
            (source/key).write_text("safe")
        (source/"app.js").write_text("navigator.sendBeacon('/outside', 'raw')")
        with self.assertRaisesRegex(ValueError,
                "UNAPPROVED_EXTERNAL_PRIVACY_API"):
            v._static_privacy(self.repo,self.packages)

    def test_existing_fake_status_cannot_claim_human_privacy_certification(self):
        self.invoke()
        receipt=(self.private/v._BASE/self.head/self.source/
                 (v._STAGE_NAMES[1]+".json"))
        doc=json.loads(receipt.read_text())
        self.assertFalse(doc["institutionalPrivacyCertificationClaimed"])
        self.assertFalse(doc["publicationAuthorized"])

    def test_normal_dispatcher_real_child_reused_without_api(self):
        outcome={"status":"FIVE_STAGE_PRIVATE_TECHNICAL_PATH_COMPLETE_NO_PUBLICATION",
            "completedStageCount":5,"proposalSha256":self.source,
            "gitHead":self.head,"publicationAuthorized":False,
            "paidGeminiCalls":0,"realPrivateCandidateBrowserChecks":698,
            "technicalV3ReleaseAttestationsVerified":True,
            "privateNativeV3Attestations":6}
        with ExitStack() as stack:
            from scripts import run_v3_yoga6_acceptance
            stack.enter_context(patch.object(
                run_v3_yoga6_acceptance,"_browser_python",
                return_value=Path("pinned-python")))
            stack.enter_context(patch.object(v.subprocess,"run",
                return_value=CompletedProcess(["pinned"],0,
                    json.dumps(outcome),"")))
            got=v.advance_five_stage_on_pinned_browser(
                self.repo,self.private,self.readiness)
        self.assertEqual(got["browserChildAttempts"],1)
        self.assertFalse(got["publicationAuthorized"])

    def test_transient_child_retry_at_most_once(self):
        denied={"status":"STOP_FIVE_STAGE_AUTONOMOUS_COMPLETION",
                "errorClass":"TimeoutException"}
        pass_result={
            "status":"FIVE_STAGE_PRIVATE_TECHNICAL_PATH_COMPLETE_NO_PUBLICATION",
            "completedStageCount":5,"proposalSha256":self.source,
            "gitHead":self.head,"publicationAuthorized":False,
            "paidGeminiCalls":0,"realPrivateCandidateBrowserChecks":698,
            "technicalV3ReleaseAttestationsVerified":True,
            "privateNativeV3Attestations":6}
        with ExitStack() as stack:
            from scripts import run_v3_yoga6_acceptance
            stack.enter_context(patch.object(
                run_v3_yoga6_acceptance,"_browser_python",
                return_value=Path("pinned-python")))
            trial=stack.enter_context(patch.object(v.subprocess,"run",
                side_effect=[
                    CompletedProcess([],3,json.dumps(denied),""),
                    CompletedProcess([],0,json.dumps(pass_result),""),
                ]))
            got=v.advance_five_stage_on_pinned_browser(
                self.repo,self.private,self.readiness)
        self.assertEqual(got["browserChildAttempts"],2)
        self.assertEqual(trial.call_count,2)

    def test_real_normal_sourcefree_worker_dispatches_all_five_without_model(self):
        with ExitStack() as stack:
            stack.enter_context(patch.dict(os.environ,
                {"LOCALAPPDATA":str(self.local)}))
            stack.enter_context(patch.object(
                worker,"checked_private_root",return_value=self.private))
            stack.enter_context(patch.object(
                worker,"require_authorized_native_review_host"))
            stack.enter_context(patch.object(
                worker,"advance_source_free_until_boundary",
                return_value={"publicationAuthorized":False}))
            browser={
                "status":"ACTUAL_UNADMITTED_CHAPTER9_BROWSER_QA_PASS",
                "proposalSha256":self.source,
                "renderedChecks":698,
                "all108ActivitiesVisited":True,
                "allLocaleViewportPromptChecks":648,
            }
            stack.enter_context(patch.object(
                worker,"_complete_source_free_with_browser",
                return_value={
                    "proposalSha256":self.source,
                    "finalTwoScienceIntegrated":True,
                    "paidGeminiCalls":0,
                    "publicationAuthorized":False,
                    "realCandidateBrowserAcceptance":browser,
                }))
            stack.enter_context(patch.object(
                readiness_mod,"evaluate_current_versioned_evidence",
                return_value=self.readiness))
            expected={
                "status":"FIVE_STAGE_PRIVATE_TECHNICAL_PATH_COMPLETE_NO_PUBLICATION",
                "completedStageCount":5,
                "publicationAuthorized":False,
                "paidGeminiCalls":0,
            }
            five=stack.enter_context(patch.object(
                v,"advance_five_stage_on_pinned_browser",
                return_value=expected))
            release=stack.enter_context(patch.object(
                bundle_handoff,"dispatch_private_public_bundle_build",
                return_value={
                    "status":"SIX_REAL_PUBLIC_BUNDLE_BUILDS_VERIFIED_PRIVATE_NO_DEPLOY",
                    "realOriginalPublicBuilderInvocations":6,
                    "publicationAuthorized":False,"publicDeployExecuted":False,
                }))
            audit=stack.enter_context(patch.object(
                scope,"verify_public_deployment_scope",
                return_value={
                    "status":"EXISTING_PUBLIC_SIX_SECTION_SCOPE_AND_PERMISSION_VERIFIED_NO_DEPLOY",
                    "packagesRequiringUpdates":3,
                    "individualChangedActivities":5,
                    "publicDeployExecuted":False,
                }))
            proposal_mock=stack.enter_context(patch.object(
                proposal,"stage_pinned_private_public_proposal",
                return_value={
                    "status":"THREE_ROUTE_PRIVATE_PINNED_RELEASE_PROPOSAL_READY_NO_PUBLIC_WRITE",
                    "productionReleaseBuilderInvocations":3,
                    "publicDeployExecuted":False,
                }))
            browser_mock=stack.enter_context(patch.object(
                browser_stage,"run_private_release_browser_acceptance",
                return_value={
                    "status":"THREE_PRIVATE_PRODUCTION_BUNDLES_REAL_CHROME_RENDERED_NO_PUBLIC_WRITE",
                    "realHeadlessChromeRoutesPassed":3,
                    "publicDeployExecuted":False,
                }))
            v11_mock=stack.enter_context(patch.object(
                v11_stage,"stage_exact_private_public_patch",
                return_value={
                    "status":"PINNED_THREE_SECTION_PRIVATE_PUBLIC_PATCH_REHEARSED_NO_PUBLIC_WRITE",
                    "changedFileCount":21,"publicDeployExecuted":False,
                }))
            v12_mock=stack.enter_context(patch.object(
                v12_stage,"stage_private_nonmerging_pr_draft",
                return_value={
                    "status":"PRIVATE_SCOPED_NONMERGING_PR_DRAFT_VERIFIED_NO_REMOTE_WRITE",
                    "changedFileCount":21,
                    "publicPRCreated":False,"publicDeployExecuted":False,
                }))
            v13_mock=stack.enter_context(patch.object(
                v13_stage,"dispatch_scoped_nonmerging_public_pr",
                return_value={
                    "status":"SCOPED_PUBLIC_DRAFT_PR_OPEN_UNMERGED_MAIN_UNCHANGED",
                    "publicPullRequestDraft":True,
                    "publicMergeExecuted":False,
                    "publicDeployExecuted":False,
                    "publicBaseMainPinnedSha":"eb86fe8eb94ec33f8c0c055d2423b245e5898241",
                }))
            v14_mock=stack.enter_context(patch.object(
                v14_stage,"independent_public_pr_browser_acceptance",
                return_value={
                    "status":"PR_EXACT_PUBLIC_GIT_BRANCH_NINE_ROUTES_ACTUAL_CHROME_PASS",
                    "realChromeRoutesPassed":9,
                    "changedFileCount":21,
                    "publicPrDraft":True,
                    "publicMergeExecuted":False,
                    "publicDeployExecuted":False,
                }))
            v15_mock=stack.enter_context(patch.object(
                v15_stage,"run_global_readonly_roadmap",
                return_value={
                    "status":"POST_PR_GLOBAL_READONLY_TASKS_EXECUTED_NO_RELEASE",
                    "taskDispatchCount":3,
                    "nextTaskDispatchActuallyExecuted":True,
                    "quarantinedTaskIds":[],
                    "publicMergeExecuted":False,
                    "publicDeployExecuted":False,
                }))
            v16_mock=stack.enter_context(patch.object(
                v16_stage,"run_public_pr_security_accessibility",
                return_value={
                    "status":"SOURCE_PINNED_PR_SECURITY_A11Y_TECHNICAL_PREFLIGHT_NO_RELEASE",
                    "technicalEvidence":{"changedFileCount":21,"totalActivities":54},
                    "publicationAuthorized":False,
                    "publicMergeExecuted":False,
                    "publicDeployExecuted":False,
                }))
            from app_generator.runtime import (
                v3_science_c3_independent_dispatch as v17_stage,
            )
            v17_mock=stack.enter_context(patch.object(
                v17_stage,"run_post_v16_science_c3",
                return_value={
                    "status":"V17_REAL_SCIENCE_C3_GAP_AUDITS_EXECUTED_NO_RELEASE",
                    "taskDispatchActuallyExecuted":True,
                    "quarantinedTaskIds":[],
                    "historicalC3":"FAILED_LIMITED_CAMPAIGN",
                    "publicationAuthorized":False,
                }))
            from app_generator.runtime import (
                v3_selected_textbook_scientific_provenance as v18_stage,
            )
            v18_mock=stack.enter_context(patch.object(
                v18_stage,"run_post_v17_selected_textbook",
                return_value={
                    "status":"V18_SINGLE_TEXTBOOK_REAL_PDF_EVIDENCE_VERIFIED_SCIENCE_STILL_PARTIAL",
                    "realSingleTextbookPdfOpened":True,
                    "nextTaskDispatchActuallyExecuted":True,
                    "academicGapAuditReceiptSha256":"a"*64,
                    "additionalExternalPdfsRequired":False,
                    "newModelCalls":0,
                    "publicationAuthorized":False,
                }))
            from app_generator.runtime import (
                v3_original_reviewer_evidence_reuse as v19_stage,
            )
            v19_mock=stack.enter_context(patch.object(
                v19_stage,"run_post_v18_original_review_reuse",
                return_value={
                    "status":"V19_17_EXISTING_REVIEW_PAIRS_RECONCILED_ACADEMIC_PROOFS_STILL_OPEN",
                    "nextTaskDispatchActuallyExecuted":True,
                    "reusedIndependentTwoRolePairs":17,
                    "oldUncertainRoleReplayed":False,
                    "independentAcademicProofsStillOpen":90,
                    "independentScientificAcceptanceComplete":False,
                    "newModelCalls":0,
                    "publicationAuthorized":False,
                }))
            from app_generator.runtime import (
                v3_historical_academic_audit as v20_stage,
            )
            v20_mock=stack.enter_context(patch.object(
                v20_stage,"run_post_v19_historical_academic_audit",
                return_value={
                    "status":"V20_REAL_ORIGINAL_FIVE_GATE_ACADEMIC_AUDIT_EXECUTED_NO_RELEASE",
                    "historicFiveGateVerifierActuallyExecuted":True,
                    "verifiedOriginalSourceLocations":18,
                    "verifiedActivityGateEvaluations":90,
                    "formalAcademicPASS":0,
                    "historicalUncertainReviewerReplayed":False,
                    "newModelCalls":0,
                    "publicationAuthorized":False,
                }))
            from app_generator.runtime import (
                v3_revised_source_proof_rebinding as v21_stage,
            )
            v21_mock=stack.enter_context(patch.object(
                v21_stage,"run_post_v20_revised_source_rebind",
                return_value={
                    "status":"V21_REVISED_18_SOURCE_LOCATIONS_REVERIFIED_SEMANTIC_PROOFS_OPEN",
                    "candidateSourceLocationsActuallyReverified":18,
                    "changedActivitiesReverified":4,
                    "priorModelReviewerClaimsTransferred":0,
                    "candidateFormalAcademicPASS":0,
                    "candidateDeterministicFAIL":0,
                    "newGeminiCalls":0,
                    "publicationAuthorized":False,
                }))
            from app_generator.runtime import (
                v3_exact_revised_review_reconciliation as v22_stage,
            )
            v22_mock=stack.enter_context(patch.object(
                v22_stage,"run_post_v21_exact_revised_history_reconciliation",
                return_value={
                    "status":"V22_13_UNCHANGED_REVIEW_PAIRS_VERIFIED_4_NEW_SCOPED_NOT_SUBMITTED",
                    "unchangedReviewerPairsReusedAsAdvisoryEvidence":13,
                    "revisedReviewerPairsThatRequireFreshAssessment":4,
                    "oldUncertainRoleReplayed":False,
                    "fourPrivateReviewInputsStaged":True,
                    "remainingIndependentAcademicProofSlots":90,
                    "formalAcademicPASS":0,
                    "newGeminiCalls":0,
                    "publicationAuthorized":False,
                }))
            from app_generator.runtime import (
                v3_autonomous_academic_recovery as v24_stage,
            )
            v24_mock=stack.enter_context(patch.object(
                v24_stage,"run_post_v22_autonomous_academic_recovery",
                return_value={
                    "status":"V24_BOUNDED_HISTORY_FIRST_ACADEMIC_DISPATCH_EXECUTED_PROOFS_OPEN",
                    "historicalRemedyHandlersActuallyExecuted":6,
                    "genuineTextbookPageRechecks":18,
                    "completeAcademicProofGapsStillOpen":90,
                    "autoRecoveryRounds":2,
                    "academicFixedPointReached":True,
                    "externalGeminiCalls":0,
                    "academicPASS":0,
                    "publicationAuthorized":False,
                }))
            from app_generator.runtime import (
                v3_section91_formal_academic_dispatch as v25_stage,
            )
            v25_mock=stack.enter_context(patch.object(
                v25_stage,"run_post_v24_formal_science",
                return_value={
                    "status":"V25_ALL_18_REAL_SOURCE_BOUND_FORMAL_ANSWER_MODELS_VERIFIED_PARTIAL_ACADEMIC",
                    "independentlyReextractedTextbookPhysicsPremises":9,
                    "boundedFormalAnswerItemWitnesses":68,
                    "formalModelledActivities":18,
                    "academicProofGatesStillOpen":90,
                    "formalAcademicPASS":0,
                    "newGeminiCalls":0,
                    "externalPdfAcquisition":False,
                    "publicationAuthorized":False,
                }))
            from app_generator.runtime import (
                v3_source_semantic_triage as v26_stage,
            )
            v26_mock=stack.enter_context(patch.object(
                v26_stage,"run_post_v25_source_scientific_semantic_triage",
                return_value={
                    "status":"V26_SOURCE_BOUND_EXPLANATION_AND_TRILINGUAL_CUE_TRIAGE_COMPLETE_NO_RELEASE",
                    "activitiesChecked":18,
                    "scientificLocalizedFieldsChecked":222,
                    "unresolvedTriLocaleSemanticReviewItems":20,
                    "deterministicScienceDefects":0,
                    "renderedDiagramSemanticsVerified":False,
                    "academicProofGatesStillOpen":90,
                    "formalAcademicPASS":0,
                    "newGeminiCalls":0,
                    "publicationAuthorized":False,
                }))
            from app_generator.runtime import (
                v3_full_semantic_proof_dispatch as v26_queue_stage,
            )
            v26_queue_mock=stack.enter_context(patch.object(
                v26_queue_stage,"run_post_v25_full_semantic_queue",
                return_value={
                    "status":"V26_FULL_EXPLANATION_DISTRACTOR_DIAGRAM_TRILINGUAL_TASKS_QUEUED",
                    "activityCount":18,
                    "completeAcademicGateSlotsStillOpen":90,
                    "independentSemanticPASS":0,
                    "newProviderCalls":0,
                    "externalPdfAcquisition":False,
                    "publicationAuthorized":False,
                }))
            from app_generator.runtime import (
                v3_post_v26_bounded_symbolic_recovery as v27_stage,
            )
            v27_mock=stack.enter_context(patch.object(
                v27_stage,"run_post_v26_bounded_symbolic_recovery",
                return_value={
                    "status":"V27_FIVE_FALSE_POSITIVE_SYMBOLIC_FLAGS_BOUNDED_NO_ACADEMIC_PASS",
                    "boundedParserFalsePositivesResolved":0,
                    "remainingAmbiguousSymbolicFields":2,
                    "remainingTechnicalReviewFlags":20,
                    "completeIndependentAcademicProofSlotsStillOpen":90,
                    "fullAcademicPASS":0,
                    "newGeminiCalls":0,
                    "outsideSourcePdfsRequired":False,
                    "publicationAuthorized":False,
                }))
            from app_generator.runtime import (
                v3_post_v27_five_proof_producers as v28_stage,
            )
            v28_mock=stack.enter_context(patch.object(
                v28_stage,"run_post_v27_five_proof_producers",
                return_value={
                    "status":"V28_FIVE_BOUNDED_PROOF_PRODUCERS_REAL_EXECUTION_NOT_FULL_ACADEMIC_PASS",
                    "realSourcePageAnchors":18,
                    "boundedScientificAnswerWitnesses":68,
                    "falseMcqOptionsProvenAgainstFormalModels":27,
                    "trilingualSurfacesNumericLiteralChecked":222,
                    "actualDiagramsAbsent":18,
                    "independentMeaningMicroproofsPending":429,
                    "completeAcademicProofGatesStillOpen":90,
                    "formalAcademicPASS":0,
                    "newProviderCalls":0,
                    "publicationAuthorized":False,
                }))
            from app_generator.runtime import (
                v3_auto_development_handoff as v29_auto,
            )
            v29_mock=stack.enter_context(patch.object(
                v29_auto,"advance_eligible_verified_development_stages",
                return_value={
                    "status":"AUTONOMOUSLY_ADVANCED_ALL_REGISTERED_SAFE_STAGES_TO_CURRENT_BOUNDARY",
                    "stagesExecutedThisRun":7,
                    "academicPASS":0,
                    "publicationAuthorized":False,
                    "newModelCalls":0,
                    "privateSourceVisualPilot":{
                        "status":"V29_ACTUAL_SOURCE_BOUND_PRIVATE_VECTOR_RENDERER_RECHECKED_NO_PUBLICATION",
                        "actualSourceGroundedDraftCount":1,
                        "actualRenderedSvgArrowsVerified":6,
                        "fullAcademicPASS":0,
                        "publicationAuthorized":False,
                    },
                    "privateBrowserPixelPilot":{
                        "status":"V30_REAL_BROWSER_SOURCE_BOUND_THREE_LOCALE_PIXELS_PRIVATE_NO_RELEASE",
                        "realChromeScreenshotPixelEvidenceCount":3,
                        "realChromeScreenshotVelocityArrowsVerified":6,
                        "fullAcademicPASS":0,
                        "publicationAuthorized":False,
                    },
                    "privateMcqSemanticsPilot":{
                        "status":"V31_BOUNDED_SOURCE_THREE_LOCALE_MCQ_SEMANTIC_WITNESS_PRIVATE",
                        "sourceBoundVerifiedMcqOptionLocalePairs":12,
                        "sourceBoundCounterexampledFalseChoices":3,
                        "fullAcademicPASS":0,
                        "publicationAuthorized":False,
                    },
                    "privateOtherMcqWitnessPilot":{
                        "status":"V32_OTHER_EIGHT_MCQS_SOURCE_BOUND_96_LOCALE_OPTION_CUES_PRIVATE",
                        "allNineMcqLocalizedOptionRolesChecked":108,
                        "allNineMcqFormalFalseAlternativeCounterexamples":27,
                        "fullAcademicPASS":0,
                        "publicationAuthorized":False,
                    },
                    "privateInteractiveMutationPilot":{
                        "status":"V34_NINE_SOURCE_BOUND_INTERACTIVE_MUTANTS_REJECTED_PRIVATE_NO_RELEASE",
                        "independentlyRejectedWrongAnswerMutants":9,
                        "fullAcademicPASS":0,
                        "publicationAuthorized":False,
                    },
                    "privateInteractiveSourceRolesPilot":{
                        "status":"V35_REAL_NINE_INTERACTIVE_TRILINGUAL_SOURCE_ROLE_CUES_PRIVATE",
                        "trilingualPromptRoleCuesChecked":27,
                        "trilingualFirstItemRoleCuesChecked":27,
                        "fullAcademicPASS":0,
                        "publicationAuthorized":False,
                    },
                    "privateSemanticTaskDispatch":{
                        "status":"V36_ALL_429_SEMANTIC_TASKS_BOUNDED_ATTEMPTED_PRIVATE",
                        "semanticTasksAutomaticallyDispatched":429,
                        "activitySignedPartitionCount":18,
                        "fullAcademicPASS":0,
                        "publicationAuthorized":False,
                    },
                    "isolatedDevelopmentLanes":{
                        "status":"INDEPENDENT_SAFE_LANES_ALL_VERIFIED",
                        "independentlyVerifiedLanes":3,
                        "quarantinedLaneCount":0,
                        "fullAcademicPASS":0,
                        "publicationAuthorized":False,
                    },
                }))
            observed=[]
            stack.enter_context(patch.object(worker,"_print",
                                              side_effect=observed.append))
            status=worker.main(["--source-free-advance"])
        self.assertEqual(status,0)
        self.assertEqual(five.call_count,1)
        self.assertEqual(release.call_count,1)
        self.assertEqual(audit.call_count,1)
        self.assertEqual(proposal_mock.call_count,1)
        self.assertEqual(browser_mock.call_count,1)
        self.assertEqual(v11_mock.call_count,1)
        self.assertEqual(v12_mock.call_count,1)
        self.assertEqual(v13_mock.call_count,1)
        self.assertEqual(v14_mock.call_count,1)
        self.assertEqual(v15_mock.call_count,1)
        self.assertEqual(v16_mock.call_count,1)
        self.assertEqual(v17_mock.call_count,1)
        self.assertEqual(v18_mock.call_count,1)
        self.assertEqual(v27_mock.call_count,1)
        self.assertEqual(v28_mock.call_count,1)
        self.assertEqual(v29_mock.call_count,1)
        self.assertEqual(observed[-1]["fiveStageAutonomousCompletion"],expected)
        self.assertEqual(observed[-1]["paidGeminiCalls"],0)
        self.assertFalse(observed[-1]["publicationAuthorized"])

    def test_real_normal_worker_refuses_fake_five_stage_success(self):
        for error, expected in (
            ("V6_GH_READ_TRANSIENT_HTTP_503", "V6_GH_READ_TRANSIENT_HTTP_503"),
            ("V3_NATIVE_ADAPTER_STAGED_PACKAGE_CHANGED", "V3_NATIVE_ADAPTER_STAGED_PACKAGE_CHANGED"),
            ("V3_FIVE_STAGE_BAD private source location", "BSA373_OWNER_V36_FIVE_STAGE_CHILD_UNVERIFIED"),
        ):
            with self.subTest(expected=expected):
                self.assert_five_stage_stop(error, expected)

    def assert_five_stage_stop(self, error, expected):
        def run_child(args, **_kwargs):
            output = StringIO()
            with redirect_stdout(output):
                code = child_worker.main(args[2:])
            return CompletedProcess(args, code, output.getvalue(), "")

        with ExitStack() as stack:
            stack.enter_context(patch.dict(os.environ,
                {"LOCALAPPDATA":str(self.local)}))
            stack.enter_context(patch.object(
                worker,"checked_private_root",return_value=self.private))
            stack.enter_context(patch.object(worker, "ROOT", self.repo))
            stack.enter_context(patch.object(acceptance, "_supported_python", return_value=True))
            stack.enter_context(patch.object(acceptance, "_browser_python", return_value=Path("pinned-python")))
            stack.enter_context(patch.object(
                worker,"require_authorized_native_review_host"))
            stack.enter_context(patch.object(
                worker,"advance_source_free_until_boundary",
                return_value={"publicationAuthorized":False}))
            stack.enter_context(patch.object(
                worker,"_complete_source_free_with_browser",
                return_value={
                    "proposalSha256":self.source,
                    "finalTwoScienceIntegrated":True,
                    "paidGeminiCalls":0,
                    "publicationAuthorized":False,
                    "realCandidateBrowserAcceptance":{
                        "status":"ACTUAL_UNADMITTED_CHAPTER9_BROWSER_QA_PASS",
                        "proposalSha256":self.source,"renderedChecks":698,
                        "all108ActivitiesVisited":True,
                        "allLocaleViewportPromptChecks":648,
                    },
                }))
            stack.enter_context(patch.object(
                readiness_mod,"evaluate_current_versioned_evidence",
                return_value=self.readiness))
            stack.enter_context(patch.object(
                v, "run_five_stage_completion", side_effect=ValueError(error)))
            child = stack.enter_context(patch.object(v.subprocess, "run", side_effect=run_child))
            v7 = stack.enter_context(patch.object(bundle_handoff, "dispatch_private_public_bundle_build"))
            output = stack.enter_context(redirect_stdout(StringIO()))
            events = stack.enter_context(redirect_stderr(StringIO()))
            self.assertEqual(worker._main_unlocked(["--source-free-advance"]), 3)

        child.assert_called_once()
        v7.assert_not_called()
        report = json.loads(output.getvalue())
        self.assertEqual(report["fiveStageAutonomousCompletion"]["status"], "STOP_FIVE_STAGE_NORMAL_PIPELINE")
        self.assertNotIn("private source location", output.getvalue() + events.getvalue())
        wrapper = json.dumps({
            "status": "BSA276_ELIGIBLE_ACADEMIC_STEP_UNVERIFIED", "errorClass": "ValueError",
            "errorCode": recovery.OWNER_V36_WRAPPER_CODE,
        })
        log = events.getvalue() + wrapper
        self.assertEqual(recovery.exact_owner_failure_code(log), expected)
        if expected == "V6_GH_READ_TRANSIENT_HTTP_503":
            self.assertEqual(recovery.classify_owner_failure(exit_code=2, log_excerpt=log),
                             "TRANSIENT_OWNER_DEPENDENCY")
        if expected == "V3_NATIVE_ADAPTER_STAGED_PACKAGE_CHANGED":
            self.assertEqual(recovery.classify_owner_failure(exit_code=2, log_excerpt=log),
                             "SOURCE_OR_SIGNATURE_UNTRUSTED")

    def test_semantic_privacy_source_error_never_retried(self):
        denied={"status":"STOP_FIVE_STAGE_AUTONOMOUS_COMPLETION",
                "errorClass":"ValueError",
                "errorCode":"V3_FIVE_STAGE_PRIVATE_STUDENT_FIELD_IN_CONTENT"}
        with ExitStack() as stack:
            from scripts import run_v3_yoga6_acceptance
            stack.enter_context(patch.object(
                run_v3_yoga6_acceptance,"_browser_python",
                return_value=Path("pinned-python")))
            trial=stack.enter_context(patch.object(v.subprocess,"run",
                return_value=CompletedProcess([],3,json.dumps(denied),"")))
            got=v.advance_five_stage_on_pinned_browser(
                self.repo,self.private,self.readiness)
        self.assertEqual(trial.call_count,1)
        self.assertEqual(got["status"],"STOP_FIVE_STAGE_NORMAL_PIPELINE")
        self.assertFalse(got["publicationAuthorized"])


if __name__=="__main__":
    unittest.main()
