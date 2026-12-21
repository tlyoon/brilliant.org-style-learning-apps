"""BSA467: deterministic, fail-closed three-way merge of BOSLA recurrence records.

This is a candidate helper only. It neither approves a PR nor performs GitHub
mutations. A protected integration controller must revalidate independent
technical authorization and fresh exact-head CI separately.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from hashlib import sha256
import json
import re
from typing import Any


_INCIDENT = re.compile(r"^BSA-\d{8}-\d{3}$")


class RegistryConflict(ValueError):
    """A source, schema, incident or metadata conflict requires review."""


@dataclass(frozen=True)
class RegistryMergeProof:
    base_sha256: str
    left_sha256: str
    right_sha256: str
    result_sha256: str
    added_ids: tuple[str, ...]


def _canonical(data: Any) -> bytes:
    return json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")


def _parse(src: dict | str | bytes, label: str) -> dict:
    try:
        doc = json.loads(src) if isinstance(src, (str, bytes)) else deepcopy(src)
    except (ValueError, TypeError) as exc:
        raise RegistryConflict(f"{label}: invalid JSON") from exc
    if not isinstance(doc, dict) or doc.get("schemaVersion") != 1:
        raise RegistryConflict(f"{label}: unrecognized registry schema")
    rows = doc.get("incidents")
    if not isinstance(rows, list):
        raise RegistryConflict(f"{label}: incidents must be an array")
    seen = set()
    for row in rows:
        if not isinstance(row, dict):
            raise RegistryConflict(f"{label}: non-object incident")
        ident = row.get("id")
        if not isinstance(ident, str) or not _INCIDENT.fullmatch(ident):
            raise RegistryConflict(f"{label}: invalid incident ID")
        if ident in seen:
            raise RegistryConflict(f"{label}: duplicate incident {ident}")
        seen.add(ident)
    return doc


def merge_registry(
    base: dict | str | bytes,
    left: dict | str | bytes,
    right: dict | str | bytes,
) -> tuple[dict, RegistryMergeProof]:
    """Union strictly additive incident records; reject all ambiguous changes.

    The common base must be the actual Git merge-base. Metadata and existing
    incident content must be identical on both branches. Only distinct new
    incidents are joined. Equal same-ID additions are deduplicated; different
    same-ID additions are rejected. Nothing is signed or submitted.
    """
    b = _parse(base, "base")
    l = _parse(left, "left")
    r = _parse(right, "right")
    meta = lambda doc: {k: v for k, v in doc.items() if k != "incidents"}
    if meta(l) != meta(b) or meta(r) != meta(b):
        raise RegistryConflict("registry metadata modified; automatic merge forbidden")
    originals = {x["id"]: x for x in b["incidents"]}
    extra: dict[str, dict] = {}
    for branch, doc in (("left", l), ("right", r)):
        current = {x["id"]: x for x in doc["incidents"]}
        for ident, old in originals.items():
            if ident not in current or current[ident] != old:
                raise RegistryConflict(f"{branch}: historic incident changed or removed: {ident}")
        for ident, row in current.items():
            if ident in originals:
                continue
            if ident in extra and extra[ident] != row:
                raise RegistryConflict(f"{branch}: conflicting new incident: {ident}")
            extra[ident] = row
    result = deepcopy(b)
    result["incidents"].extend(deepcopy(extra[k]) for k in sorted(extra))
    proof = RegistryMergeProof(
        base_sha256=sha256(_canonical(b)).hexdigest(),
        left_sha256=sha256(_canonical(l)).hexdigest(),
        right_sha256=sha256(_canonical(r)).hexdigest(),
        result_sha256=sha256(_canonical(result)).hexdigest(),
        added_ids=tuple(sorted(extra)),
    )
    return result, proof


def require_revalidation_after_rebase(*, old_head: str, new_head: str,
                                      old_base: str, new_base: str,
                                      push_ci_sha: str, pr_ci_sha: str,
                                      owner_receipt_sha: str | None = None) -> None:
    """Reject reused CI or owner-exact releases after any SHA/base change.

    This only rejects unsafe state; it never issues authority or claims review.
    A caller still must independently verify the actual CI, PR and BSA456
    authorization receipts at the protected merge boundary.
    """
    sha = re.compile(r"^[0-9a-f]{40}$")
    fields = (old_head, new_head, old_base, new_base, push_ci_sha, pr_ci_sha)
    if any(not isinstance(x, str) or not sha.fullmatch(x) for x in fields):
        raise RegistryConflict("invalid immutable commit identity")
    if old_head != new_head or old_base != new_base:
        raise RegistryConflict("rebase changes source identity; all CI and owner authorization must be renewed")
    if push_ci_sha != new_head or pr_ci_sha != new_head:
        raise RegistryConflict("push and pull-request CI must match the exact current head")
    if owner_receipt_sha is not None and owner_receipt_sha != new_head:
        raise RegistryConflict("owner release identity does not match the current head")
