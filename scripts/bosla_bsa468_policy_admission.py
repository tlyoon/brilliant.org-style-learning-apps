"""BSA468 independent source admission for BOSLA 3-layer continuation.

This check deliberately does not import BSA400 or inspect its live runtime. It
must still work when the supervisor is absent, damaged or stopped. Source-only
acceptance is not code merge, activation, Codex entitlement or scientific QA.
"""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
POLICY = Path("docs/bosla_three_layer_continuation_policy_v1.json")
CONTRACT = Path("docs/BOSLA_Three_Layer_Continuation_Contract_20261212.md")
START = Path("START_HERE_BOSLA.md")

REQUIRED_TRUE = (
    "l1IndependentOfL2Runtime", "l1SourcePromotionWithoutL2Witness",
    "l2ProviderFree", "l2HistoricalRepairFirst", "l2NoEmptyQueueSpin",
    "l2DistinctDispatchReceiptRequired", "l2HealthyWorkerNeverNudged",
    "l3ConditionalOnly", "l3RequireVerifiedBudgetAndSourceBoundTask",
    "l3RequirePhysicalNoPopupNoFocusAcceptance", "l3SingleActiveWorker",
    "l3NoSelfApproval", "l3NoUncertainReplay", "handoffSha256FileNames",
    "handoffParentChain", "handoffStateOutsideCheckout",
    "handoffVerifyOriginalStateOnFreshSession", "handoffDriveIsNotAuthority",
    "noCredentialTransport", "noSelfIssuedOwnerAuthority",
    "noAcademicSigningFromCodeIntegration", "noStudentPublication",
    "existingReviewAndProtectedMainRulesPreserved",
    "separateSourceCIFromRuntimeActivation", "pendingSourceOnlyAdoption",
)
REQUIRED_PATHS = (
    CONTRACT, POLICY, START,
    Path("app_generator/runtime/bsa468_recovery_graph.py"),
    Path("app_generator/runtime/bsa468_handoff_chain.py"),
    Path("scripts/bosla_bsa468_handoff_writer.py"),
    Path("tests/test_bsa468_three_layer_handover.py"),
)


class ContractHold(ValueError):
    """Tracked policy/source is not the accepted and fully pinned source."""


def verify_source_policy(root: Path = ROOT) -> dict:
    """No L2 state or authority required for L1 *source* admission."""
    if any(p.is_symlink() or not p.is_file() for p in (root / x for x in REQUIRED_PATHS)):
        raise ContractHold("BSA468_THREE_LAYER_SOURCE_INCOMPLETE")
    raw = (root / POLICY).read_bytes()
    if len(raw) > 16000:
        raise ContractHold("BSA468_POLICY_OVERSIZE")
    try:
        p = json.loads(raw)
    except ValueError as exc:
        raise ContractHold("BSA468_POLICY_MALFORMED") from exc
    expected = {
        "schemaVersion": 1,
        "amendmentId": "BOSLA_THREE_LAYER_CONTINUATION_20261212_V1",
        "project": "tlyoon/brilliant.org-style-learning-apps",
        "contractPath": CONTRACT.as_posix(),
        "layers": ["INDEPENDENT_BOOTSTRAP_RECOVERY", "LOCAL_FIRST_900_SECOND_SUPERVISOR",
                   "CONDITIONAL_CODEX_WORKER"],
        "l2ExistingTask": "BoslaBSA400-NoCodex-Dell115",
        "l2CheckIntervalSeconds": 900,
        "l3DefaultLauncherEnabled": False,
        "handoffSchema": "BOSLA_DURABLE_HANDOFF_V1",
        "bootstrapModule": "app_generator/runtime/bsa468_recovery_graph.py",
        "handoffModule": "app_generator/runtime/bsa468_handoff_chain.py",
        "admissionEntry": "scripts/bosla_bsa468_policy_admission.py",
        "startHere": START.as_posix(),
    }
    if not isinstance(p, dict) or any(p.get(k) != v for k, v in expected.items()) or any(p.get(k) is not True for k in REQUIRED_TRUE):
        raise ContractHold("BSA468_POLICY_PRECEDENCE_OR_THREE_LAYERS_CHANGED")
    contract_bytes = (root / CONTRACT).read_bytes()
    if p.get("contractSha256") != sha256(contract_bytes).hexdigest():
        raise ContractHold("BSA468_CONTRACT_BYTES_CHANGED")
    # Direct script invocation sets sys.path[0] to scripts/, not repository root.
    # Admit only this source tree; a live L2 supervisor is never required.
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    from app_generator.runtime.bsa468_recovery_graph import STAGES
    from app_generator.runtime.bsa468_handoff_chain import SCHEMA
    if list(STAGES) != p.get("l1FiniteSourceStages") or SCHEMA != p["handoffSchema"]:
        raise ContractHold("BSA468_EXECUTABLE_ENTRYPOINT_MISMATCH")
    return {"status": "BSA468_INDEPENDENT_SOURCE_POLICY_VERIFIED",
            "contractSha256": p["contractSha256"],
            "policySha256": sha256(raw).hexdigest(),
            "liveSupervisorRequired": False, "runtimeActivated": False,
            "protectedMainMerged": False, "codexInvocation": False,
            "newAcademicAdmissions": 0, "publicationAuthorized": False}


def main() -> int:
    try:
        print(json.dumps(verify_source_policy(), sort_keys=True))
        return 0
    except (ContractHold, OSError, ValueError) as exc:
        print(json.dumps({"status": "BSA468_INDEPENDENT_SOURCE_POLICY_HELD",
                          "reason": str(exc)}))
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
