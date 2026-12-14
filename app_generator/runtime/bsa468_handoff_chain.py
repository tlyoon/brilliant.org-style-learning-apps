"""BSA468 durable BOSLA session handoff: immutable causal receipts, not authority.

The source-tree controller and ChatGPT UI never serve as the source of truth for
native worker status, GitHub reviews, CI, signing identity or protected merges.
This module records and validates claims; a *new* session must re-open originals.
No network, provider call, GitHub mutation, credential use or task scheduling.
"""
from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
import json
import os
import re
import stat
from typing import Any

PROJECT = "tlyoon/brilliant.org-style-learning-apps"
SCHEMA = "BOSLA_DURABLE_HANDOFF_V1"
HEX40 = re.compile(r"[0-9a-f]{40}\Z")
HEX64 = re.compile(r"[0-9a-f]{64}\Z")
FILE = re.compile(r"([0-9a-f]{64})\.handoff\.json\Z")
MAX_FILE = 64 * 1024
MAX_CHAIN = 2000
STATES = {"ACTIVE", "COMPLETED", "HELD", "FAILED", "UNKNOWN"}


class HandoffHold(ValueError):
    """Unverifiable causal history: do not replay an uncertain side effect."""


def canonical(value: Any) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":"),
                       ensure_ascii=True, allow_nan=False) + "\n").encode("utf-8")


def digest(raw: bytes) -> str:
    return sha256(raw).hexdigest()


def _require(predicate: bool, message: str) -> None:
    if not predicate:
        raise HandoffHold(message)


def _safe_dir(root: Path) -> Path:
    _require(not root.is_symlink() and root.exists() and root.is_dir(), "UNSAFE_HANDOFF_ROOT")
    return root


def _safe_path(path: Path) -> None:
    _require(not path.is_symlink() and path.is_file(), "UNSAFE_HANDOFF_PATH")
    metadata = path.stat()
    _require(stat.S_ISREG(metadata.st_mode) and metadata.st_size <= MAX_FILE
             and metadata.st_size > 0 and metadata.st_nlink == 1, "UNSAFE_HANDOFF_BYTES")


def _validate(record: Any) -> dict:
    _require(isinstance(record, dict), "HANDOFF_NOT_OBJECT")
    _require(record.get("schema") == SCHEMA and record.get("project") == PROJECT,
             "WRONG_PROJECT_OR_SCHEMA")
    _require(type(record.get("sequence")) is int and record["sequence"] >= 0,
             "INVALID_HANDOFF_SEQUENCE")
    parent = record.get("parentSha256")
    _require((parent is None if record["sequence"] == 0
              else isinstance(parent, str) and HEX64.fullmatch(parent) is not None),
             "INVALID_HANDOFF_PARENT")
    for key in ("contractSha256", "policySha256"):
        _require(isinstance(record.get(key), str)
                 and HEX64.fullmatch(record[key]) is not None,
                 "MISSING_CONTRACT_OR_POLICY_DIGEST")
    _require(record.get("status") in STATES, "INVALID_HANDOFF_STATUS")
    try:
        timestamp = datetime.fromisoformat(record["recordedUtc"].replace("Z", "+00:00"))
    except (TypeError, ValueError, KeyError) as exc:
        raise HandoffHold("HANDOFF_TIMESTAMP_MALFORMED") from exc
    _require(timestamp.tzinfo is not None, "HANDOFF_TIMESTAMP_NO_ZONE")
    payload = record.get("evidence")
    _require(isinstance(payload, dict), "HANDOFF_EVIDENCE_NOT_OBJECT")
    _require(payload.get("project") == PROJECT, "HANDOFF_EVIDENCE_CROSS_PROJECT")
    # Records are an inventory, not proof of authority; explicit false-by-default flags.
    _require(record.get("grantsOwnerAuthority") is False
             and record.get("grantsAcademicSigning") is False
             and record.get("grantsPublication") is False,
             "HANDOFF_SELF_AUTHORIZATION_FORBIDDEN")
    # Secrets must NEVER be copied into transport receipts.
    bad_words = ("password", "access_token", "refresh_token", "private_key",
                 "cookie", "dpapi", "bearer ", "api_key")
    flat = canonical(record).decode("utf-8").lower()
    _require(not any(word in flat for word in bad_words), "HANDOFF_CONTAINS_SECRET_FIELD")
    return record


def load_receipt(path: Path) -> tuple[dict, str]:
    _safe_path(path)
    match = FILE.fullmatch(path.name)
    _require(match is not None, "HANDOFF_NOT_SHA_NAMED")
    raw = path.read_bytes()
    _require(digest(raw) == match.group(1), "HANDOFF_FILE_HASH_MISMATCH")
    try:
        data = json.loads(raw)
    except (ValueError, UnicodeDecodeError) as exc:
        raise HandoffHold("HANDOFF_INVALID_JSON") from exc
    _require(canonical(data) == raw, "HANDOFF_NONCANONICAL_BYTES")
    return _validate(data), match.group(1)


def verify_chain(root: Path, *, expected_policy_sha: str | None = None,
                 expected_contract_sha: str | None = None) -> dict:
    """Return the unique causal tip, never select merely by modification time.

    A fork/duplicate sequence/corrupt record halts automatic effect replay. The
    caller separately verifies live GitHub main, worker PID, and native receipts.
    """
    _safe_dir(root)
    paths = sorted(root.glob("*.handoff.json"))
    _require(0 < len(paths) <= MAX_CHAIN, "HANDOFF_MISSING_OR_UNBOUNDED")
    by_sha = {}
    children = {}
    sequences = {}
    for path in paths:
        record, sha = load_receipt(path)
        _require(sha not in by_sha, "HANDOFF_DUPLICATE_SHA")
        _require(record["sequence"] not in sequences, "HANDOFF_FORKED_SEQUENCE")
        if expected_policy_sha is not None:
            _require(record["policySha256"] == expected_policy_sha,
                     "HANDOFF_POLICY_DRIFT")
        if expected_contract_sha is not None:
            _require(record["contractSha256"] == expected_contract_sha,
                     "HANDOFF_CONTRACT_DRIFT")
        by_sha[sha] = record
        sequences[record["sequence"]] = sha
        if record["parentSha256"]:
            children.setdefault(record["parentSha256"], []).append(sha)
    _require(len(sequences) == len(by_sha), "HANDOFF_FORKED_SEQUENCE")
    roots = [sha for sha, rec in by_sha.items() if rec["parentSha256"] is None]
    _require(len(roots) == 1 and by_sha[roots[0]]["sequence"] == 0,
             "HANDOFF_GENESIS_NOT_UNIQUE")
    cursor = roots[0]
    for index in range(len(by_sha)):
        _require(by_sha[cursor]["sequence"] == index, "HANDOFF_CHAIN_SEQUENCE_GAP")
        descendants = children.get(cursor, [])
        _require(len(descendants) <= 1, "HANDOFF_FORKED_PARENT")
        if not descendants:
            _require(index + 1 == len(by_sha), "HANDOFF_ORPHAN_OR_FORK")
            break
        cursor = descendants[0]
    else:
        raise HandoffHold("HANDOFF_CHAIN_CYCLE")
    return {"status": "BSA468_CHAIN_VERIFIED", "headSha256": cursor,
            "sequence": by_sha[cursor]["sequence"],
            "tip": by_sha[cursor], "count": len(by_sha),
            "authenticatedAuthority": False, "runtimeFreshnessVerified": False}


def append_receipt(root: Path, *, policy_sha: str, contract_sha: str,
                   evidence: dict, status: str, parent: dict | None = None,
                   now: datetime | None = None) -> dict:
    """Write one immutable checkpoint after live evidence was separately read.

    Creation is not an authorization; competing writers must singleflight in
    the externally reviewed controller. Every append revalidates the chain.
    """
    _safe_dir(root)
    _require(bool(HEX64.fullmatch(policy_sha)) and bool(HEX64.fullmatch(contract_sha)),
             "HANDOFF_UNPINNED_CONTRACT")
    if parent is None:
        _require(not any(root.glob("*.handoff.json")), "HANDOFF_GENESIS_EXISTS")
        prev, seq = None, 0
    else:
        verified = verify_chain(root, expected_policy_sha=policy_sha,
                                expected_contract_sha=contract_sha)
        _require(verified["headSha256"] == parent.get("headSha256")
                 and verified["sequence"] == parent.get("sequence"),
                 "HANDOFF_STALE_PARENT")
        prev, seq = verified["headSha256"], verified["sequence"] + 1
    moment = now or datetime.now(timezone.utc)
    _require(moment.tzinfo is not None, "HANDOFF_TIME_ZONE_REQUIRED")
    record = {"schema": SCHEMA, "project": PROJECT, "sequence": seq,
              "parentSha256": prev, "recordedUtc": moment.isoformat(),
              "policySha256": policy_sha, "contractSha256": contract_sha,
              "status": status, "evidence": evidence,
              "grantsOwnerAuthority": False, "grantsAcademicSigning": False,
              "grantsPublication": False}
    _validate(record)
    raw = canonical(record)
    _require(len(raw) <= MAX_FILE, "HANDOFF_TOO_LARGE")
    sha = digest(raw)
    target = root / f"{sha}.handoff.json"
    try:
        with target.open("xb") as handle:
            handle.write(raw)
            handle.flush()
            os.fsync(handle.fileno())
    except FileExistsError as exc:
        raise HandoffHold("HANDOFF_REPLAY_OR_COLLISION") from exc
    _require(load_receipt(target)[1] == sha, "HANDOFF_WRITE_READBACK_FAILED")
    out = verify_chain(root, expected_policy_sha=policy_sha,
                       expected_contract_sha=contract_sha)
    _require(out["headSha256"] == sha, "HANDOFF_CONCURRENT_FORK")
    return out


def resume_decision(chain: dict, *, live_main: str | None,
                    active_worker_verified: bool | None,
                    uncertain_effect: bool) -> dict:
    """No model/merge side effect is replayed on a missing witness."""
    rec = chain.get("tip", {})
    recorded_main = rec.get("evidence", {}).get("protectedMainSha")
    if (not isinstance(live_main, str) or HEX40.fullmatch(live_main) is None
            or live_main != recorded_main):
        return {"action": "REBASE_AND_REVERIFY", "effectAuthorized": False,
                "reason": "LIVE_MAIN_UNVERIFIED_OR_DRIFTED"}
    if uncertain_effect:
        return {"action": "RECONCILE_ORIGINAL_EFFECT", "effectAuthorized": False,
                "reason": "PENDING_EFFECT_NO_REPLAY"}
    if active_worker_verified is None:
        return {"action": "VERIFY_NATIVE_WORKER", "effectAuthorized": False,
                "reason": "WORKER_IDENTITY_UNKNOWN"}
    if active_worker_verified:
        return {"action": "OBSERVE_EXISTING_WORKER", "effectAuthorized": False,
                "reason": "ACTIVE_WORKER_MUST_NOT_DUPLICATE"}
    return {"action": "SELECT_INDEPENDENT_AUTHORIZED_TASK",
            "effectAuthorized": False,
            "reason": "NEW_CLAIM_REQUIRES_EXTERNAL_NATIVE_PORT"}
