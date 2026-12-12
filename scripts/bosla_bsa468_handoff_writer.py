"""BSA468 normal BOSLA cycle-to-session handoff, distinct from authorization.

Writes an immutable, SHA-named source-pinned checkpoint outside the checkout.
No model invocation, owner consent, private signer, CI approval or merge.
An observer/new session must reopen original native and GitHub evidence.
"""
from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import re

from app_generator.runtime.bsa468_handoff_chain import (
    HandoffHold, append_receipt, verify_chain,
)
from scripts.bosla_bsa468_policy_admission import verify_source_policy

MAIN = re.compile(r"[0-9a-f]{40}\Z")
DEFAULT_HANDOFFS = (Path.home() / "BoslaDevelopment"
                    / "BOSLA_Three_Layer_Contract_20261212" / "handoffs")
EVENTS = frozenset(("CYCLE_COMPLETED", "PROTECTED_MERGE_READBACK",
                    "NATIVE_AUTHOR_TERMINAL", "TERMINAL_HOLD"))


def record_native_event(*, root: Path, handoff_dir: Path, report: dict,
                        event: str, original_receipt: Path | None = None) -> dict:
    if event not in EVENTS or not isinstance(report, dict):
        raise HandoffHold("BSA468_HANDOFF_UNREVIEWED_EVENT")
    main = report.get("currentMainSha")
    if (not isinstance(main, str) or MAIN.fullmatch(main) is None
            or report.get("newAcademicAdmissions") != 0
            or report.get("publicationAuthorized") is not False):
        raise HandoffHold("BSA468_HANDOFF_UNVERIFIED_NATIVE_SOURCE_OR_SCOPE")
    policy = verify_source_policy(root)
    if handoff_dir.is_symlink():
        raise HandoffHold("BSA468_HANDOFF_REDIRECTED_STATE_ROOT")
    handoff_dir.mkdir(parents=True, exist_ok=True)
    # Independent MAW lesson: simulated test evidence can NEVER be the
    # predecessor of an original native machine execution. Preserve older
    # epochs verbatim, and keep fixture and native causal chains distinct.
    original_hash = None
    lineage = "fixture"
    if original_receipt is not None:
        if original_receipt.is_symlink() or not original_receipt.is_file():
            raise HandoffHold("BSA468_ORIGINAL_NATIVE_RECEIPT_MISSING")
        if event == "CYCLE_COMPLETED" and original_receipt.name != "last-completed.json":
            raise HandoffHold("BSA468_WRONG_ORIGINAL_NATIVE_CYCLE_RECEIPT")
        raw = original_receipt.read_bytes()
        if not 0 < len(raw) <= 4_000_000:
            raise HandoffHold("BSA468_ORIGINAL_RECEIPT_UNBOUNDED")
        try:
            original = json.loads(raw)
        except (ValueError, TypeError) as exc:
            raise HandoffHold("BSA468_ORIGINAL_RECEIPT_JSON_INVALID") from exc
        if not isinstance(original, dict) or any(
            original.get(key) != report.get(key)
            for key in ("currentMainSha", "status", "scientificAccepted",
                        "completedUtc", "newAcademicAdmissions", "publicationAuthorized")
        ):
            raise HandoffHold("BSA468_REPORTED_CYCLE_NOT_ORIGINAL_RECEIPT")
        original_hash = sha256(raw).hexdigest()
        lineage = "native"
    chain_dir = handoff_dir / (lineage + "-policy-" + policy["policySha256"][:16])
    if chain_dir.is_symlink():
        raise HandoffHold("BSA468_HANDOFF_REDIRECTED_POLICY_EPOCH")
    chain_dir.mkdir(parents=True, exist_ok=True)
    count = report.get("scientificAccepted")
    if type(count) is not int or not 0 <= count <= 429:
        raise HandoffHold("BSA468_SCIENTIFIC_COUNT_NOT_NUMERIC_EVIDENCE")
    evidence = {
        "project": "tlyoon/brilliant.org-style-learning-apps",
        "protectedMainSha": main,
        "nativeControllerEvent": event,
        "nativeControllerStatus": str(report.get("status", "UNKNOWN"))[:120],
        "nativeCycleUtc": report.get("completedUtc"),
        "nativeHostObserved": os.getenv("COMPUTERNAME", "UNKNOWN"),
        "originalReceiptSha256": original_hash,
        "originalReceiptLocation": (str(original_receipt) if original_receipt else None),
        "academicCountReported": count,
        "academicIndependentlyReverifiedThisCycle": (
            (report.get("scienceEvidence") or {}).get("status")
            == "BSA400_ORIGINAL_SERWAY_SIGNED_SCIENCE_REVERIFIED"
        ),
        "activeWorkerClaim": "UNVERIFIED_NOT_AUTHORITY",
        "nextEligibleStage": str(report.get("nextDeterministicExecution", "UNKNOWN"))[:100],
        "automaticCodeMergeClaim": False,
        "newProviderCalls": 0,
        "codexInvoked": False,
        "protectedCodeReleaseAuthorizedByHandoff": False,
        "academicSigningAuthorizedByHandoff": False,
    }
    parent = None
    if list(chain_dir.glob("*.handoff.json")):
        parent = verify_chain(chain_dir,
                              expected_policy_sha=policy["policySha256"],
                              expected_contract_sha=policy["contractSha256"])
    new = append_receipt(chain_dir, policy_sha=policy["policySha256"],
                         contract_sha=policy["contractSha256"],
                         evidence=evidence,
                         status=("HELD" if event == "TERMINAL_HOLD"
                                 else "COMPLETED"), parent=parent)
    return {"status": ("BSA468_NATIVE_HANDOFF_RECORDED_NO_AUTHORITY"
                       if lineage == "native" else "BSA468_FIXTURE_HANDOFF_NO_AUTHORITY"),
            "checkpointSha256": new["headSha256"],
            "sequence": new["sequence"],
            "nativeEvent": event, "newAcademicAdmissions": 0,
            "codexInvoked": False, "studentPublicationAuthorized": False}
