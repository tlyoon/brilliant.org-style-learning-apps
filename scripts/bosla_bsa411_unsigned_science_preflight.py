"""BSA411: authenticated, read-only original Serway next-task preflight.

New development sessions must run before authoring a source-science proof.
The historical duplicate of three already signed task IDs is excluded by
exact live HMAC verifier readback. This never creates a model, a schedule,
an academic admission, a PR, or a student publication.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from importlib import import_module
import json
from pathlib import Path

from app_generator.runtime.v3_long_horizon_development import (
    read_long_horizon_development,
)
from app_generator.runtime.v3_incremental_signed_science_progress import (
    current_stage_catalog, validate_independent_stage,
)
from app_generator.runtime.v3_verified_unsigned_science_selector import (
    select_original_serway_unsigned_tasks,
)
from scripts import bosla_portable_development_governor as governor


def independently_reopen_latest_signed_stage(private: Path) -> dict:
    cp = read_long_horizon_development(private)
    head = cp.get("gitHead")
    if not isinstance(head, str) or not governor.SHA40.fullmatch(head):
        raise ValueError("BSA411_INDEPENDENT_OWNER_SOURCE_HEAD_REQUIRED")
    # Reopen the reviewed catalog at each call rather than capture a
    # stale stage tuple when this Python worker first imported the module.
    # A GitHub update during a long-running Chrome session cannot cause
    # a previous signed high-water to be silently reused.
    for count, modname, frontier_key, method_name in current_stage_catalog():
        module = import_module(modname)
        frontier = private / "long-horizon-development" / getattr(
            module, frontier_key)
        if frontier.is_symlink():
            raise ValueError("BSA411_UNSAFE_SIGNED_FRONTIER")
        if not frontier.is_file():
            continue
        # Do not silently descend below a broken latest signed frontier.
        result = getattr(module, method_name)(private=private)
        validate_independent_stage(
            result=result, head=head, expected_count=count)
        return {"stage":result,"verifiedCount":count,"sourceHead":head}
    raise ValueError("BSA411_NO_CURRENT_HMAC_SIGNED_SCIENCE_FOUND")


def run(*, root: Path, private: Path, master: Path,
        live_sha: str, live_revision: str,
        source: Path, candidate: Path,
        requested_ids: tuple[str, ...] = ()) -> dict:
    boot = governor.bootstrap(
        root, master, live_sha=live_sha,
        live_revision=live_revision,tool="chatgpt-web")
    if boot.get("status") != "BSA396_PORTABLE_FIVE_GATE_BOOTSTRAP_VERIFIED":
        raise governor.GateStop("BSA411_AUTHENTICATED_CODE_BOOTSTRAP_REQUIRED")
    signed = independently_reopen_latest_signed_stage(private)
    decision = select_original_serway_unsigned_tasks(
        source_pdf=source, candidate_path=candidate,
        verified_stage=signed["stage"], current_head=signed["sourceHead"],
        requested_task_ids=requested_ids)
    if decision["signedAcademicCount"]!=signed["verifiedCount"]:
        raise ValueError("BSA411_SIGNED_COUNT_CHANGED_DURING_PLANNING")
    return {
        **decision,
        "ownerVerifiedScienceHead":signed["sourceHead"],
        "currentCodeHead":boot["git"]["localSha"],
        "currentProtectedMain":boot["git"]["mainSha"],
        "authenticatedMasterSha256":live_sha,
        "authenticatedMasterRevision":live_revision,
        "generatedAtUtc":datetime.now(timezone.utc).isoformat(),
        "nextProofWorkerStarted":False,
    }


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--bootstrap-root",type=Path,default=governor.ROOT)
    p.add_argument("--master",type=Path,required=True)
    p.add_argument("--live-sha",required=True)
    p.add_argument("--live-revision",required=True)
    p.add_argument("--private-root",type=Path,required=True)
    p.add_argument("--source-pdf",type=Path,required=True)
    p.add_argument("--candidate",type=Path,required=True)
    p.add_argument("--requested-id",action="append",default=[])
    p.add_argument("--out",type=Path)
    a=p.parse_args(argv)
    try:
        result=run(
            root=a.bootstrap_root,private=a.private_root,
            master=a.master,live_sha=a.live_sha,
            live_revision=a.live_revision,source=a.source_pdf,
            candidate=a.candidate,requested_ids=tuple(a.requested_id))
        if a.out:
            if a.out.is_symlink():
                raise ValueError("BSA411_UNSAFE_NEXT_TASK_HANDOFF_PATH")
            governor._durable_write(
                a.out,json.dumps(result,sort_keys=True,indent=2)+"\n")
        print(json.dumps(result,sort_keys=True),flush=True)
        return 0
    except (governor.GateStop, ValueError, OSError, KeyError,
            TypeError, IndexError) as exc:
        print(json.dumps({
            "status":"BSA411_SOURCE_SELECTION_HELD_NO_DUPLICATE_ADMISSION",
            "failureCode":(exc.code if isinstance(exc,governor.GateStop)
                           else str(exc)[:140]),
            "newAcademicAdmissions":0,"nextProofWorkerStarted":False,
            "publicationAuthorized":False,
        },sort_keys=True),flush=True)
        return 3


if __name__=="__main__":
    raise SystemExit(main())
