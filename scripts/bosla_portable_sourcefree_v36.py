"""BSA398: portable, no-provider source-free V36 authority and finite runner.

Use only through an actual authenticated live-master/CI bootstrap. The legacy
Dell/Yoga owner guard stays unchanged for legacy entrypoints; the special
process grant covers ONLY --source-free-advance (provider flags prohibited).
This module never creates a scheduler or allows model calls/publication.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import time
from typing import Any

from app_generator.runtime.v3_yoga6_recovery import checked_private_root
from app_generator.validation.section91_formal_physics import (
    _SOURCE_SHA, _CANDIDATE_SHA,
)
from scripts import bosla_portable_development_governor as g
from scripts.bosla_portable_main_integrator import exact_hosted_ci

_ENV_GRANT = "BOSLA_BSA398_SOURCEFREE_GRANT"
_ENV_GRANT_SHA = "BOSLA_BSA398_SOURCEFREE_GRANT_SHA256"
_MAX_AGE = 1200
_FIELDS = {
    "schemaVersion", "project", "repo", "private", "sourcePdf",
    "frozenCandidate", "masterPath", "masterSha256", "masterRevision",
    "gitHead", "gitBranch", "sourceSha256", "candidateSha256",
    "issuedUnixSeconds", "nonce", "providerCallsAllowed",
    "publicReleaseAllowed", "codexAllowed",
}


def _hash_file(path: Path) -> str:
    if (path.is_symlink() or not path.is_file()
            or path.stat().st_size > 90_000_000):
        raise g.GateStop("BSA398_UNSAFE_OR_MISSING_SELECTED_SOURCE")
    h = sha256()
    with path.open("rb") as stream:
        while True:
            block = stream.read(1024 * 1024)
            if not block:
                break
            h.update(block)
    return h.hexdigest()


def _trusted_private(private: Path) -> Path:
    local = os.environ.get("LOCALAPPDATA")
    if not local:
        raise g.GateStop("BSA398_LOCAL_MICROVID_OWNER_REQUIRED")
    try:
        candidate = checked_private_root(private, localappdata=Path(local))
    except (ValueError, OSError) as exc:
        raise g.GateStop("BSA398_PRIVATE_OWNER_OUTSIDE_MICROVID") from exc
    if not candidate.is_dir() or candidate.is_symlink():
        raise g.GateStop("BSA398_OWNER_PRIVATE_DIRECTORY_NOT_FOUND")
    return candidate


def construct_grant(*, root: Path, private: Path, master: Path,
                    live_sha: str, live_revision: str,
                    source: Path, candidate: Path, git: dict) -> str:
    """Construct a short-lived in-process claim after actual bootstrap."""
    owner = _trusted_private(private)
    paths = [root, master, source, candidate]
    if any(not p.is_absolute() or p.is_symlink() for p in paths):
        raise g.GateStop("BSA398_SYMLINK_OR_NONABSOLUTE_AUTHORITY_PATH")
    if (_hash_file(source) != _SOURCE_SHA or
            _hash_file(candidate) != _CANDIDATE_SHA):
        raise g.GateStop("BSA398_SELECTED_ORIGINAL_SOURCE_SHA_CHANGED")
    binding = g._load_json(owner, "bosla-selected-textbook-source-binding.json")
    if (binding.get("sourceSha256") != _SOURCE_SHA
            or Path(str(binding.get("sourcePdf",""))).resolve() != source.resolve()):
        raise g.GateStop("BSA398_SELECTED_SOURCE_BINDING_CHANGED")
    payload = {
        "schemaVersion": 1, "project": g.REPO,
        "repo": str(root.resolve()), "private": str(owner),
        "sourcePdf": str(source.resolve()),
        "frozenCandidate": str(candidate.resolve()),
        "masterPath": str(master.resolve()), "masterSha256": live_sha,
        "masterRevision": live_revision,
        "gitHead": git["localSha"], "gitBranch": git["branch"],
        "sourceSha256": _SOURCE_SHA, "candidateSha256": _CANDIDATE_SHA,
        "issuedUnixSeconds": int(time.time()), "nonce": secrets.token_hex(16),
        "providerCallsAllowed": False, "publicReleaseAllowed": False,
        "codexAllowed": False,
    }
    raw = json.dumps(payload, sort_keys=True, separators=(",",":"),
                     ensure_ascii=True)
    if not 50 < len(raw) < 4096:
        raise g.GateStop("BSA398_OWNER_SESSION_GRANT_SIZE_INVALID")
    return raw


def verify_grant(root: Path, environ: dict[str,str] | None = None) -> dict:
    """Revalidate source, policy and Git identity at the inner worker boundary.

    No PC hostname check: original single selected source and local private
    ownership, not a Dell machine label, are the scientific prerequisites.
    """
    env = environ if environ is not None else os.environ
    raw = env.get(_ENV_GRANT, "")
    digest = env.get(_ENV_GRANT_SHA,"")
    if (not 50 < len(raw) < 4096 or
            not g.SHA64.fullmatch(digest) or
            sha256(raw.encode("utf8")).hexdigest() != digest):
        raise g.GateStop("BSA398_PORTABLE_PROCESS_GRANT_NOT_AUTHENTICATED")
    try:
        content = json.loads(raw)
    except (UnicodeError, ValueError) as exc:
        raise g.GateStop("BSA398_GRANT_MALFORMED") from exc
    if (not isinstance(content, dict) or set(content) != _FIELDS
            or content.get("schemaVersion") != 1
            or content.get("project") != g.REPO
            or content.get("providerCallsAllowed") is not False
            or content.get("publicReleaseAllowed") is not False
            or content.get("codexAllowed") is not False
            or type(content.get("issuedUnixSeconds")) is not int
            or not isinstance(content.get("nonce"),str)
            or len(content["nonce"]) != 32):
        raise g.GateStop("BSA398_OWNER_GRANT_INVARIANTS_CHANGED")
    if not 0 <= time.time() - content["issuedUnixSeconds"] <= _MAX_AGE:
        raise g.GateStop("BSA398_EXPIRED_OR_FUTURE_PORTABLE_GRANT")
    if Path(content["repo"]).resolve() != root.resolve():
        raise g.GateStop("BSA398_GRANT_WRONG_REPOSITORY_CHECKOUT")
    project = g.validate_project_policy(root,tool="source-free-v36-worker")
    if project["hostRestricted"] or project["codexAllowed"]:
        raise g.GateStop("BSA398_PORTABILITY_OR_NO_CODEX_POLICY_LOST")
    g.validate_master(
        root,Path(content["masterPath"]),
        live_sha=content["masterSha256"],
        live_revision=content["masterRevision"],
    )
    git = g.git_reconcile(root,fetch=False)
    if (git["localSha"] != content["gitHead"]
            or git["branch"] != content["gitBranch"]
            or not git["branch"].startswith("feature/")):
        raise g.GateStop("BSA398_EXACT_SOURCEFREE_GIT_HEAD_CHANGED")
    # Even if a process environment string is forged, the inner worker still
    # requires both independent hosted CI events for its EXACT code revision.
    exact_hosted_ci(root,git["branch"],git["localSha"])
    owner = _trusted_private(Path(content["private"]))
    source = Path(content["sourcePdf"])
    candidate = Path(content["frozenCandidate"])
    if (owner.is_symlink()
            or not source.is_absolute() or not candidate.is_absolute()
            or source.is_symlink() or candidate.is_symlink()
            or content["sourceSha256"] != _SOURCE_SHA
            or content["candidateSha256"] != _CANDIDATE_SHA
            or _hash_file(source) != _SOURCE_SHA
            or _hash_file(candidate) != _CANDIDATE_SHA):
        raise g.GateStop("BSA398_ORIGINAL_SELECTED_TEXTBOOK_REVALIDATION_FAILED")
    binding = g._load_json(owner,"bosla-selected-textbook-source-binding.json")
    if (binding.get("sourceSha256") != _SOURCE_SHA
            or Path(str(binding.get("sourcePdf",""))).resolve() != source.resolve()):
        raise g.GateStop("BSA398_SOURCE_BINDING_RECHECK_FAILED")
    return {
        "status":"BSA398_PORTABLE_ORIGINAL_SOURCEFREE_WORKER_AUTHORIZED",
        "gitHead":git["localSha"], "branch":git["branch"],
        "sourceSha256":_SOURCE_SHA,
        "noProviderCalls":True, "noPublication":True,
        "host":project["host"], "hostRestricted":False,
        "private":owner,
    }


def run_once(*, root: Path, private: Path, master: Path,
             live_sha: str, live_revision: str, source: Path,
             candidate: Path, admit_hints: bool = False,
             execute: bool = False) -> dict:
    """Explicit manual one-cycle; source-free worker is finite/singleflight."""
    boot = g.bootstrap(root,master,live_sha=live_sha,
                       live_revision=live_revision,tool="chatgpt-web")
    git = boot["git"]
    branch = git["branch"]
    if not branch or not branch.startswith("feature/"):
        raise g.GateStop("BSA398_SOURCEFREE_MUST_RUN_ON_REVIEWED_FEATURE_HEAD")
    exact_hosted_ci(root,branch,git["localSha"])
    raw = construct_grant(root=root,private=private,master=master,
                          live_sha=live_sha,live_revision=live_revision,
                          source=source,candidate=candidate,git=git)
    env = os.environ.copy()
    env[_ENV_GRANT] = raw
    env[_ENV_GRANT_SHA] = sha256(raw.encode("utf8")).hexdigest()
    verified = verify_grant(root,env)
    if not execute:
        return {
            "status":"BSA398_SOURCE_FREE_OWNER_READY_BUT_NOT_STARTED",
            "head":git["localSha"],
            "hostRestricted":False, "selectedTextbookSha256":_SOURCE_SHA,
            "workerStarted":False,
            "academicAcceptanceAdvanced":False,
            "publicationAuthorized":False,
        }
    # Solely the mode-exclusive, provider-free V36 progression. The worker
    # enforces native singleflight and uses its pinned Chrome Python if needed.
    try:
        proc = subprocess.run(
            [sys.executable,"-u","-m",
             "scripts.run_v3_yoga6_recovery_worker",
             "--source-free-advance","--private-root",str(verified["private"])],
            cwd=root,env=env,check=False,timeout=1500,
        )
    except (OSError,subprocess.TimeoutExpired) as exc:
        raise g.GateStop("BSA398_SOURCE_FREE_WORKER_NOT_COMPLETED") from exc
    if proc.returncode:
        raise g.GateStop("BSA398_SOURCE_FREE_WORKER_FAILED_NO_SCIENCE_CLAIM")
    if _hash_file(source) != _SOURCE_SHA or _hash_file(candidate) != _CANDIDATE_SHA:
        raise g.GateStop("BSA398_SELECTED_SOURCE_CHANGED_DURING_WORKER")
    from app_generator.runtime.v3_long_horizon_development import (
        read_long_horizon_development,
    )
    signed = read_long_horizon_development(verified["private"])
    if (signed.get("gitHead") != git["localSha"]
            or not g.SHA64.fullmatch(str(signed.get("signedV36ReceiptSha256","")))):
        raise g.GateStop("BSA398_SIGNED_CURRENT_V36_NOT_ESTABLISHED")
    if not admit_hints:
        return {
            "status":"BSA398_SOURCE_FREE_WORKER_CURRENT_HEAD_VERIFIED",
            "head":git["localSha"], "signedV36Sha256":signed.get("signedV36ReceiptSha256"),
            "academicAcceptanceAdvanced":False,
            "hintAdmissionAttempted":False,
            "publicationAuthorized":False,
        }
    from scripts.bosla_portable_hints_admission import advance_hints
    return advance_hints(
        root=root,private=verified["private"],
        project=boot["project"],git=git,max_steps=2,
    )


def main(argv: list[str] | None = None) -> int:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--master",required=True,type=Path)
    parser.add_argument("--live-sha",required=True)
    parser.add_argument("--live-revision",required=True)
    parser.add_argument("--private-root",required=True,type=Path)
    parser.add_argument("--source-pdf",required=True,type=Path)
    parser.add_argument("--frozen-candidate",required=True,type=Path)
    parser.add_argument("--run",action="store_true")
    parser.add_argument("--admit-hints",action="store_true")
    a=parser.parse_args(argv)
    try:
        if a.admit_hints and not a.run:
            raise g.GateStop("BSA398_CANNOT_ADMIT_HINTS_WITHOUT_SOURCE_FREE_RUN")
        result=run_once(root=g.ROOT,private=a.private_root,master=a.master,
                        live_sha=a.live_sha,live_revision=a.live_revision,
                        source=a.source_pdf,candidate=a.frozen_candidate,
                        admit_hints=a.admit_hints,execute=a.run)
        print(json.dumps(result,sort_keys=True,default=str))
        return 0
    except (g.GateStop,ValueError,OSError,KeyError,TypeError) as exc:
        code=(exc.code if isinstance(exc,g.GateStop) else
              "BSA398_LOCAL_OR_SIGNED_SOURCE_OWNER_NOT_VERIFIED")
        print(json.dumps({"status":"BSA398_SOURCEFREE_OWNER_BLOCKED",
                          "errorCode":code,
                          "academicAcceptanceAdvanced":False,
                          "publicationAuthorized":False},sort_keys=True))
        return 3


if __name__=="__main__":
    raise SystemExit(main())
