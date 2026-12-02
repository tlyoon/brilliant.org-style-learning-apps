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


def main() -> int:
    owner._host_guard()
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
