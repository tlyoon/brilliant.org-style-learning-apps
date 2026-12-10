"""BSA433: persist actual creative-author state after the existing task's sweep.

The read-only BSA400 stage should retain its own original status in a
separate field, but the final native task checkpoint must not misleadingly
claim no code author when the independently verified BSA431 broker has an
actual PID. No academic signature, model code execution or GitHub merge.
"""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from copy import deepcopy

from scripts import bosla_bsa400_continuation_supervisor as s


class NativeAuthorStatusCheckpointTests(TestCase):
    def setUp(self):
        t=TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.state=Path(t.name)
        self.audited={
            "status":"BSA413_UNRESOLVED_CREATIVE_WORKER_ABSENT",
            "currentMainSha":"a"*40,
            "scientificAccepted":106,
            "completedUtc":"2026-12-07T15:34:12+00:00",
            "isolatedBlockers":[{"lane":"nextScientificProofAuthor",
                                 "errorClass":"NEED_CREATIVE_WORKER"}],
            "newAcademicAdmissions":0,"publicationAuthorized":False,
            "codexAllowed":False,
            "nextCreativeCodeWorkerStarted":False,
            "nextVerifiedUnsignedTask":{"taskId":"b"*64},
        }
        s._write(self.state/"last-completed.json",deepcopy(self.audited))
        s._write(self.state/"last.json",deepcopy(self.audited))

    def persist(self,dispatch):
        return s._checkpoint_verified_native_author(
            self.audited,dispatch,state_dir=self.state)

    def assert_durable_same(self,expected):
        self.assertEqual(s._read(self.state/"last-completed.json"),expected)
        self.assertEqual(s._read(self.state/"last.json"),expected)

    def test_native_scheduler_launch_is_durably_visible_to_next_cycle(self):
        d={"status":"BSA431_AUTHOR_PROCESS_LAUNCHED",
           "workerStarted":True,"startedPid":18896,
           "newAcademicAdmissions":0,"publicationAuthorized":False,
           "automaticCodeMerge":False,"codexUsed":False}
        result=self.persist(d)
        self.assertEqual(result["status"],
                         "BSA433_NATIVE_AUTHOR_LAUNCHED_SCIENCE_UNADMITTED")
        self.assertEqual(result["readOnlyScienceSweepStatus"],
                         "BSA413_UNRESOLVED_CREATIVE_WORKER_ABSENT")
        self.assertTrue(result["existingCreativeCodeWorkerActive"])
        self.assertTrue(result["nextCreativeCodeWorkerStarted"])
        self.assertEqual(result["nativeAuthorPid"],18896)
        self.assertEqual(result["scientificAccepted"],106)
        self.assertEqual(result["nextVerifiedUnsignedTask"],
                         {"taskId":"b"*64})
        self.assertEqual(result["isolatedBlockers"],
                         self.audited["isolatedBlockers"])
        self.assertFalse(result["verifiedCreativeCodeProgress"])
        self.assertEqual(result["newAcademicAdmissions"],0)
        self.assertFalse(result["publicationAuthorized"])
        self.assertFalse(result["codeMergedByScheduledController"])
        self.assert_durable_same(result)

    def test_existing_author_is_not_described_as_newly_started(self):
        d={"status":"BSA431_EXISTING_AUTHOR_PROCESS_VERIFIED",
           "workerStarted":False,"existingPid":18896,
           "newAcademicAdmissions":0,"publicationAuthorized":False,
           "automaticCodeMerge":False,"codexUsed":False}
        r=self.persist(d)
        self.assertEqual(r["status"],
                         "BSA433_NATIVE_AUTHOR_RUNNING_SCIENCE_UNADMITTED")
        self.assertTrue(r["existingCreativeCodeWorkerActive"])
        self.assertFalse(r["nextCreativeCodeWorkerStarted"])
        self.assertEqual(r["nativeAuthorPid"],18896)
        self.assert_durable_same(r)

    def test_aged_uncertain_repair_stays_uncertain_not_science_progress(self):
        d={"status":"BSA431_EXISTING_AUTHOR_REPAIR_UNCERTAIN",
           "workerStarted":False,"existingPid":18896,
           "observedAuthorStatus":"BSA419_REPAIR_OUTCOME_UNCERTAIN",
           "newAcademicAdmissions":0,"publicationAuthorized":False,
           "automaticCodeMerge":False,"codexUsed":False}
        r=self.persist(d)
        self.assertEqual(r["status"],
                         "BSA433_NATIVE_AUTHOR_RUNNING_REPAIR_UNCERTAIN")
        self.assertFalse(r["verifiedCreativeCodeProgress"])
        self.assertEqual(r["newAcademicAdmissions"],0)
        self.assertFalse(r["publicationAuthorized"])
        self.assert_durable_same(r)

    def test_alive_worker_with_shared_chrome_does_not_claim_creative_health(self):
        d={"status":"BSA431_EXISTING_AUTHOR_BROWSER_UNSAFE",
           "workerStarted":False,"existingPid":11200,
           "errorCode":"BSA416_REFUSE_SHARED_MULTI_TAB_BROWSER_WINDOW",
           "newAcademicAdmissions":0,"publicationAuthorized":False,
           "automaticCodeMerge":False,"codexUsed":False}
        r=self.persist(d)
        self.assertEqual(r["status"],
                         "BSA433_NATIVE_AUTHOR_PROCESS_ALIVE_BROWSER_UNSAFE")
        self.assertEqual(r["nativeAuthorPid"],11200)
        self.assertTrue(r["nativeAuthorProcessPresent"])
        self.assertFalse(r["existingCreativeCodeWorkerActive"])
        self.assertFalse(r["verifiedCreativeCodeProgress"])
        self.assertEqual(r["scientificAccepted"],106)
        self.assertEqual(r["newAcademicAdmissions"],0)
        self.assert_durable_same(r)

    def test_unsafe_worker_without_native_pid_is_rejected(self):
        d={"status":"BSA431_EXISTING_AUTHOR_BROWSER_UNSAFE",
           "errorCode":"BSA416_REFUSE_SHARED_MULTI_TAB_BROWSER_WINDOW",
           "newAcademicAdmissions":0,"publicationAuthorized":False,
           "automaticCodeMerge":False,"codexUsed":False}
        with self.assertRaisesRegex(s.Hold,
                                    "BSA436_UNVERIFIED_UNSAFE_AUTHOR_PID"):
            self.persist(d)
        self.assertEqual(
            s._read(self.state/"last.json")["scientificAccepted"],106)

    def test_failed_broker_does_not_claim_a_real_author(self):
        d={"status":"BSA431_EXISTING_TASK_AUTHOR_DISPATCH_HELD",
           "errorCode":"BSA431_EXPIRED_CREATIVE_AUTHOR_DRIVE_LEASE",
           "workerStarted":False,
           "newAcademicAdmissions":0,"publicationAuthorized":False,
           "automaticCodeMerge":False,"codexUsed":False}
        r=self.persist(d)
        self.assertEqual(r["status"],
                         "BSA413_UNRESOLVED_CREATIVE_WORKER_ABSENT")
        self.assertFalse(r["existingCreativeCodeWorkerActive"])
        self.assertEqual(r["nativeAuthorHold"],d["errorCode"])
        self.assert_durable_same(r)

    def test_changed_concurrent_scientific_checkpoint_cannot_be_overwritten(self):
        previous=s._read(self.state/"last-completed.json")
        previous["currentMainSha"]="c"*40
        s._write(self.state/"last-completed.json",previous)
        d={"status":"BSA431_AUTHOR_PROCESS_LAUNCHED",
           "workerStarted":True,"startedPid":18896,
           "newAcademicAdmissions":0,"publicationAuthorized":False,
           "automaticCodeMerge":False,"codexUsed":False}
        with self.assertRaisesRegex(s.Hold,
                                    "CONCURRENT_SCIENCE_CHECKPOINT_CHANGED"):
            self.persist(d)
        self.assertEqual(s._read(self.state/"last-completed.json")["currentMainSha"],
                         "c"*40)

    def test_missing_native_pid_never_produces_false_launched_checkpoint(self):
        d={"status":"BSA431_AUTHOR_PROCESS_LAUNCHED",
           "workerStarted":True,
           "newAcademicAdmissions":0,"publicationAuthorized":False,
           "automaticCodeMerge":False,"codexUsed":False}
        with self.assertRaisesRegex(s.Hold,"NATIVE_AUTHOR_PID_MISSING"):
            self.persist(d)
        self.assertEqual(s._read(self.state/"last-completed.json")["status"],
                         "BSA413_UNRESOLVED_CREATIVE_WORKER_ABSENT")

    def test_model_cannot_forge_academic_admission_or_code_merge(self):
        base={"status":"BSA431_AUTHOR_PROCESS_LAUNCHED",
              "workerStarted":True,"startedPid":18896,
              "newAcademicAdmissions":0,"publicationAuthorized":False,
              "automaticCodeMerge":False,"codexUsed":False}
        for change in ({"newAcademicAdmissions":1},
                       {"publicationAuthorized":True},
                       {"automaticCodeMerge":True},
                       {"codexUsed":True}):
            d={**base,**change}
            with self.subTest(change=change):
                with self.assertRaisesRegex(s.Hold,
                                            "UNVERIFIED_SCIENCE_OR_CODE_MERGE"):
                    self.persist(d)
        self.assertEqual(s._read(self.state/"last.json")["status"],
                         "BSA413_UNRESOLVED_CREATIVE_WORKER_ABSENT")

    def test_unknown_broker_result_fails_closed(self):
        with self.assertRaisesRegex(s.Hold,"UNKNOWN_BROKER"):
            self.persist({"status":"BSA433_FAKE_SUCCESS",
                          "newAcademicAdmissions":0,
                          "publicationAuthorized":False,
                          "automaticCodeMerge":False,
                          "codexUsed":False})


if __name__=="__main__":
    import unittest
    unittest.main()
