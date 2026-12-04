"""BSA384: supervised Dell-115 no-Codex owner + reviewed automatic repair.

Installed ONLY via the exact guarded Dell task upgrade. The original owner
runs first, then an independent static-source repair lane performs immutable
patch -> regression -> private PR -> exact hosted CI -> protected-branch merge
-> CI-gated owner FF. Any failure remains visible; never sign science in this
runner or invoke Codex / provider APIs / public deployment.
"""
from __future__ import annotations

import json
from pathlib import Path
import sys

from scripts import bosla_dell115_no_codex_controller as owner
from scripts.bosla_dell115_autorepair import RepairStop, tick, isolate_unresolved_blocker
from scripts.bosla_dell115_next_task_dispatch import DispatchStop, dispatch_next_tasks
from scripts.bosla_dell115_c3_archive_recovery import (
    ArchiveStop, restore_verified_c3, bounded_sourcefree_owner,
)
from scripts.bosla_dell115_session_gate import (
    ContractStop, preflight, _admit_explicitly,
)


def main() -> int:
    owner._host_guard()
    # BSA394: mandatory versioned contract, Dell-only host, and clean Git.
    try:
        gate=preflight()
    except (ContractStop,OSError,ValueError) as exc:
        code=exc.code if isinstance(exc,ContractStop) else "BSA394_ENTRY_PREFLIGHT_FAILED"
        print(json.dumps({"status":"BSA394_CONTRACT_PREFLIGHT_BLOCKED",
                          "errorCode":code,"academicAcceptanceAdvanced":False,
                          "noCodex":True,"publicationAuthorized":False},sort_keys=True))
        return 3
    no_gain=gate["progressDiagnosis"]
    if (no_gain["state"] == "BSA394_STALLED_SCIENTIFIC_FRONTIER_ARCHITECTURE_REVIEW_REQUIRED"
            and no_gain.get("verifiedHead") == gate["developmentHead"]):
        owner._atomic_json(owner.STATUS_DIR/"bsa394-last-stall.json",no_gain)
        state=owner._load_state()
        # Act on the *different* next step instead of repeating V36.
        if (state.get("lastSignedHead")==gate["developmentHead"]
                and state.get("academicCountConfirmedOnDell",0)<88):
            try:
                admission=_admit_explicitly()
                owner._atomic_json(owner.STATUS_DIR/"bsa394-last-admission.json",admission)
                print(json.dumps(admission,sort_keys=True))
                return owner.main(["--once"])
            except (ContractStop,ValueError,OSError) as exc:
                code=exc.code if isinstance(exc,ContractStop) else "BSA394_A88_ADMISSION_EVIDENCE_STOP"
                owner._atomic_json(owner.STATUS_DIR/"bsa394-last-admission.json",{
                    "status":"BSA394_A88_BLOCKER_ISOLATED","errorCode":code,
                    "academicAcceptanceAdvanced":False})
                print(json.dumps({"status":"BSA394_A88_BLOCKER_ISOLATED",
                                  "errorCode":code,"academicAcceptanceAdvanced":False},sort_keys=True))
                return 3
        print(json.dumps({"status":"BSA394_ZENO_RETRY_QUARANTINED",
                          "academicAcceptanceAdvanced":False,
                          "consecutiveNoGain":no_gain["consecutiveNoGain"]},sort_keys=True))
        return 3
    # BSA391: copy and verify exact old C3 evidence before owner continuation.
    # A genuine old failure remains failed, and only this lane is isolated
    # if immutable historical inputs are unavailable or altered.
    archive = None
    try:
        archive = restore_verified_c3()
        owner._atomic_json(owner.STATUS_DIR/"bsa391-last-archive.json",archive)
        print(json.dumps(archive,sort_keys=True))
    except (ArchiveStop,ValueError,OSError) as exc:
        report = {
            "status":"BSA391_AUTHENTIC_C3_ARCHIVE_QUARANTINED",
            "errorCode":exc.code if isinstance(exc,ArchiveStop)
                        else "BSA391_ORIGINAL_C3_INDEPENDENT_VERIFICATION_FAILED",
            "academicAcceptanceAdvanced":False,"publicationAuthorized":False,
            "noCodex":True,"reportedAt":owner.utcnow(),
        }
        owner._atomic_json(owner.STATUS_DIR/"bsa391-last-archive.json",report)
        print(json.dumps(report,sort_keys=True))
    baseline = owner.main(["--once"])
    if baseline not in (0,):
        # The core owner preserves the source/CI stop; isolate that blocker
        # and advance any unrelated source-free and local safety checks.
        try:
            report = isolate_unresolved_blocker()
            owner._atomic_json(owner.STATUS_DIR/"bsa384-last-repair.json",report)
            print(json.dumps(report,sort_keys=True))
        except (RepairStop,owner.SafetyStop) as exc:
            print(json.dumps({"status":"BSA384_BLOCKER_ISOLATION_FAILED",
                              "errorCode":exc.code,
                              "academicAcceptanceAdvanced":False},sort_keys=True))
        return baseline
    try:
        result = tick()
        owner._atomic_json(owner.STATUS_DIR/"bsa384-last-repair.json",result)
        print(json.dumps(result,sort_keys=True))
        # BSA385: completed repair is NOT the end of development. Execute
        # all independently eligible scientific proof producers immediately;
        # quarantine only unavailable owner/model-dependent acceptance.
        try:
            next_result=dispatch_next_tasks()
            owner._atomic_json(owner.STATUS_DIR/"bsa385-last-dispatch.json",next_result)
            print(json.dumps(next_result,sort_keys=True))
        except (DispatchStop,owner.SafetyStop) as exc:
            owner._atomic_json(owner.STATUS_DIR/"bsa385-last-dispatch.json",{
                "status":"BSA385_DISPATCH_BLOCKER_ISOLATED",
                "errorCode":exc.code,
                "academicAcceptanceAdvanced":False,
                "publicationAuthorized":False,
            })
            return 3
        # BSA391 bounded V36 source-free owner retry. Exact head and
        # signed-history fingerprint prevent replaying unchanged failures.
        # Never launch the real signed owner from test/repair worktrees,
        # even when a test has mocked the host guard.
        production = (Path(owner.ROOT).resolve() ==
                      (Path.home()/"BoslaDevelopment"/"repo").resolve())
        v36 = None
        if archive is not None and production:
            try:
                v36 = bounded_sourcefree_owner(archive)
                owner._atomic_json(owner.STATUS_DIR/"bsa391-last-owner.json",v36)
                print(json.dumps(v36,sort_keys=True))
                if v36.get("status") in (
                    "BSA391_SOURCEFREE_OWNER_REPORTED_STOP",
                    "BSA391_SOURCEFREE_OWNER_FAILED_OR_TIMEOUT",
                ):
                    return 3
            except (ArchiveStop,owner.SafetyStop,ValueError,OSError) as exc:
                result = {
                    "status":"BSA391_V36_OWNER_BLOCKER_ISOLATED",
                    "errorCode":exc.code if isinstance(exc,(ArchiveStop,owner.SafetyStop))
                                else "BSA391_V36_PRECONDITION_FAILED",
                    "academicAcceptanceAdvanced":False,
                    "publicationAuthorized":False,"reportedAt":owner.utcnow(),
                }
                owner._atomic_json(owner.STATUS_DIR/"bsa391-last-owner.json",result)
                print(json.dumps(result,sort_keys=True))
                return 3
        if production:
            state=owner._load_state()
            if (state.get("lastSignedHead") != state.get("lastHead")
                    and v36 is not None
                    and v36.get("status")=="BSA391_SOURCEFREE_OWNER_RAN_TO_COMPLETION"):
                owner.main(["--once"])
                state=owner._load_state()
            if (state.get("lastSignedHead")==state.get("lastHead")
                    and state.get("academicCountConfirmedOnDell",0)<88):
                try:
                    admission=_admit_explicitly()
                    owner._atomic_json(owner.STATUS_DIR/"bsa394-last-admission.json",admission)
                    print(json.dumps(admission,sort_keys=True))
                    return owner.main(["--once"])
                except (ContractStop,ValueError,OSError) as exc:
                    code=exc.code if isinstance(exc,ContractStop) else "BSA394_A88_ADMISSION_EVIDENCE_STOP"
                    owner._atomic_json(owner.STATUS_DIR/"bsa394-last-admission.json",{
                        "status":"BSA394_A88_BLOCKER_ISOLATED","errorCode":code,
                        "academicAcceptanceAdvanced":False})
                    return 3
        return 0
    except (RepairStop, owner.SafetyStop) as exc:
        code = exc.code
        snapshot = {
            "status":"BSA384_REPAIR_ISOLATED_CORE_OWNER_CONTINUES",
            "code":code,
            "noCodex":True,"publicationAuthorized":False,
            "academicAcceptanceAdvanced":False,"reportedAt":owner.utcnow(),
        }
        owner._atomic_json(owner.STATUS_DIR/"bsa384-last-repair.json",snapshot)
        print(json.dumps(snapshot,sort_keys=True))
        # Preserve a nonzero result so scheduler reports a recovery blocker,
        # but do not disable the repeating task or erase previous successes.
        return 3


if __name__=="__main__":
    raise SystemExit(main())
