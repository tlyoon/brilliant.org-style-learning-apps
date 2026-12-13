"""BSA456: GitHub collaborator count is not a BOSLA code-integration permission.

Peer approvals are one route. Owner-directed immutable PR/head/path authority
and narrowly standing-delegated new technical helpers are separate, auditable
routes. Neither grants academic HMAC signing, reviewer impersonation, Codex,
paid providers, publication, workflow edits or a protected-main bypass.
"""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import re

from scripts import bosla_portable_development_governor as g
from scripts import bosla_bsa473_owner_release_signature as issuer473

REPO = "tlyoon/brilliant.org-style-learning-apps"
POLICY = Path("docs/bosla_bsa456_owner_review_quorum_policy.json")
PIN = Path("docs/bosla_bsa456_owner_review_quorum_pin.json")
MASTER_SHA = "5fcf942631a34b466e7f00e0e8b0a9d5fc8702d9d40decc2bb75eba83b54d4fa"
SHA40 = re.compile(r"[a-f0-9]{40}\Z")
CODE = re.compile(r"(?:scripts/bosla_bsa|app_generator/runtime/bsa)\d{3}_[a-z0-9_]+\.py\Z")
FORBIDDEN_WORDS = (
    "sign", "hmac", "science", "academic", "admission", "review", "approval",
    "integrat", "policy", "permission", "credential", "secret", "security",
    "owner", "provider", "payment", "model_code", "browser", "source_pdf",
    "github", "token", "authorization", "governor", "bootstrap",
)
DOC_PREFIXES = ("docs/", "tests/")
SPECIAL_EXACT_ALLOWED = frozenset({
    "docs/bosla_portable_development_policy_v9.json",
    "docs/bosla_portable_contract_pin_v9.json",
    "docs/universal_master_source_pin.json",
    "docs/bosla_bsa456_owner_review_quorum_policy.json",
    "docs/bosla_bsa456_owner_review_quorum_pin.json",
})
DIRECTIVE = (
    "Proceed to implement the appropriate permanent correction to the "
    "number of collaborators into the universal contract and the code "
    "base development mechanism. Then proceed with the code development next."
)


# The independent owner trust root is NOT provisioned by a development
# branch. A genuine owner-controlled, separately authenticated activation
# must establish this key pin before any exact-owner release can succeed.
OWNER_RELEASE_PIN_SHA256: str | None = None
OWNER_RELEASE_PUBLIC_KEY_FILE = (
    Path.home() / "BoslaDevelopment" / "private" /
    "BSA473_OWNER_RELEASE_PUBLIC_KEY.b64")

def _verify_independent_owner_issuer(claim: dict) -> dict:
    return issuer473.verify_against_owner_key_file(
        claim, independent_key_path=OWNER_RELEASE_PUBLIC_KEY_FILE,
        independently_attested_key_sha256=OWNER_RELEASE_PIN_SHA256)

class AuthorizationHold(RuntimeError):
    """No claimed human or scientific review on failure."""


def _policy(root: Path) -> dict:
    try:
        raw = g._bytes(root, POLICY, limit=12000)
        pin = g._load_json(root, PIN)
        config = json.loads(raw)
        master = g._load_json(root, Path("docs/universal_master_source_pin.json"))
    except (OSError, ValueError, TypeError, g.GateStop) as exc:
        raise AuthorizationHold("BSA456_OWNER_ROUTE_POLICY_UNAVAILABLE") from exc
    expected = {
        "schemaVersion": 1,
        "project": REPO,
        "ownerLogin": "tlyoon",
        "authorizedDate": "2026-12-11",
        "masterSha256": MASTER_SHA,
        "mode": "peer-or-owner-exact-or-restricted-owner-delegated-ci",
        "standingSafeNewTechnicalModulesAuthorized": True,
        "ownerExactCurrentHeadAlternativeAuthorized": True,
        "requireExactPushAndPullRequestCI": True,
        "requireProtectedMainAndGuardedCheckout": True,
        "requireRegisteredAdversarialTechnicalTests": True,
        "maxNewTechnicalChangeFiles": 12,
        "noHumanReviewClaimFromOwnerDelegation": True,
        "rawModelCodeMayExecute": False,
        "academicScienceSignerGranted": False,
        "independentAcademicReviewerGranted": False,
        "studentPublicationAuthorized": False,
        "newSchedulerAuthorized": False,
        "paidApiAuthorized": False,
        "codexAuthorized": False,
        "forcePushAuthorized": False,
        "githubWorkflowChangeAuthorized": False,
    }
    if (pin.get("schemaVersion") != 1
            or pin.get("policyFile") != POLICY.as_posix()
            or pin.get("sha256") != sha256(raw).hexdigest()
            or any(config.get(k) != v for k, v in expected.items())
            or master.get("verifiedSourceSha256") != MASTER_SHA):
        raise AuthorizationHold("BSA456_OWNER_ROUTE_POLICY_OR_MASTER_PIN_MISMATCH")
    return config


def _pr_files(root: Path, pr: int) -> list[dict]:
    files = g._gh_json(root, [
        "api", f"repos/{REPO}/pulls/{pr}/files?per_page=100",
        "--jq", "[.[] | {filename,status}]"])
    if not isinstance(files, list) or not 1 <= len(files) <= 40:
        raise AuthorizationHold("BSA456_DIFF_SCOPE_UNAVAILABLE")
    names = []
    for f in files:
        if (not isinstance(f, dict) or not isinstance(f.get("filename"), str)
                or f.get("status") in ("removed", "renamed")
                or f["filename"].startswith("/")
                or ".." in f["filename"].split("/")):
            raise AuthorizationHold("BSA456_UNTRUSTED_OR_DESTRUCTIVE_CHANGED_PATH")
        names.append(f["filename"])
    if len(names) != len(set(names)):
        raise AuthorizationHold("BSA456_DUPLICATE_DIFF_PATH")
    return files


def _base_conditions(pr: dict, main_sha: str) -> None:
    if (not isinstance(pr, dict)
            or type(pr.get("number")) is not int
            or not isinstance(pr.get("headRefOid"), str)
            or not SHA40.fullmatch(pr["headRefOid"])
            or not SHA40.fullmatch(main_sha)
            or pr.get("baseRefName") != "main"
            or pr.get("baseRefOid") != main_sha
            or pr.get("isDraft") is not False
            or pr.get("mergeStateStatus") != "CLEAN"
            or not isinstance(pr.get("author"), dict)
            or pr["author"].get("login") != "tlyoon"):
        raise AuthorizationHold("BSA456_OWNER_OR_EXACT_CLEAN_PR_UNVERIFIED")


def _registered(files: list[dict]) -> None:
    names = {f["filename"] for f in files}
    if (not any(x.startswith("docs/code_pr_manifests/") and x.endswith(".json")
                for x in names)
            or "docs/FAILURE_TO_FIX_LEDGER.md" not in names
            or "docs/recurrence_registry.json" not in names
            or not any(x.startswith("tests/test_bsa") and x.endswith(".py")
                       for x in names)):
        raise AuthorizationHold("BSA456_REGISTERED_REPAIR_AND_ADVERSARIAL_TEST_MISSING")


def standing_safe_new_technical(
    *, root: Path, pr: dict, main_sha: str,
) -> dict:
    """Limited machine-CI route for *new*, non-security helper modules only."""
    policy = _policy(root)
    _base_conditions(pr, main_sha)
    files = _pr_files(root, pr["number"])
    _registered(files)
    if len(files) > policy["maxNewTechnicalChangeFiles"]:
        raise AuthorizationHold("BSA456_STANDING_TECHNICAL_DIFF_TOO_LARGE")
    has_code = False
    for f in files:
        name, action = f["filename"], f["status"]
        if name.startswith(("scripts/", "app_generator/runtime/")):
            has_code = True
            if (action != "added" or not CODE.fullmatch(name)
                    or any(word in name.lower() for word in FORBIDDEN_WORDS)
                    or name.startswith(("scripts/bosla_bsa415_",
                                         "app_generator/runtime/bsa415_"))):
                raise AuthorizationHold("BSA456_SENSITIVE_OR_MODIFIED_CORE_REQUIRES_OWNER_EXACT")
        elif name.startswith(DOC_PREFIXES):
            if (name.endswith(".py") and action != "added"):
                raise AuthorizationHold("BSA456_EXISTING_PYTHON_CANNOT_USE_STANDING_LANE")
            if (name.startswith("docs/bosla_")
                    and ("policy" in name or "authorization" in name
                         or "pin_" in name)):
                raise AuthorizationHold("BSA456_POLICY_SCOPE_REQUIRES_OWNER_EXACT")
        else:
            raise AuthorizationHold("BSA456_STANDING_PATH_OUTSIDE_SAFE_SCOPE")
    if not has_code:
        raise AuthorizationHold("BSA456_NO_NEW_SAFE_TECHNICAL_HELPER")
    return {"authorizationMode": "BSA456_OWNER_DELEGATED_BOUNDED_DUAL_CI",
            "ownerLogin": "tlyoon", "reviewers": [],
            "humanReviewClaimed": False}


def owner_exact(
    *, root: Path, state: Path, pr: dict, main_sha: str,
) -> dict:
    """Require a separate, immutable, owner-directed exact-head approval.

    This source never *creates* a release authorization. A plain user/chat
    directive is not a cryptographic signature and cannot sign science.
    """
    _policy(root)
    _base_conditions(pr, main_sha)
    files = _pr_files(root, pr["number"])
    _registered(files)
    head, number = pr["headRefOid"], pr["number"]
    receipt = state / f"bsa456-owner-exact-code-{number}-{head}.json"
    if receipt.is_symlink() or not receipt.is_file():
        raise AuthorizationHold("BSA456_EXPLICIT_OWNER_EXACT_HEAD_AUTHORIZATION_REQUIRED")
    try:
        raw = receipt.read_bytes()
        if len(raw) > 12000:
            raise ValueError("receipt oversized")
        claim = json.loads(raw)
    except (OSError, ValueError) as exc:
        raise AuthorizationHold("BSA456_OWNER_EXACT_RELEASE_INVALID") from exc
    expected_paths = sorted(x["filename"] for x in files)
    expected = {
        "schemaVersion": 1, "project": REPO, "ownerLogin": "tlyoon",
        "authorizationMode": "EXPLICIT_OWNER_EXACT_HEAD_DUAL_CI",
        "pr": number, "headSha": head, "mainSha": main_sha,
        "allowedPaths": expected_paths, "masterSha256": MASTER_SHA,
        "ownerDirective": DIRECTIVE, "technicalOnly": True,
        "academicReviewSigned": False, "publicationAuthorized": False,
    }
    if not isinstance(claim, dict) or any(claim.get(k) != v
                                           for k, v in expected.items()):
        raise AuthorizationHold("BSA456_OWNER_EXACT_SCOPE_OR_DIRECTIVE_MISMATCH")
    if (any(x.startswith((".github/", "private/", "secrets/", "credentials/"))
            for x in expected_paths)
            or any(x in (
                "docs/bosla_bsa444_reviewed_integration_authorization.json",
                "docs/bosla_bsa444_reviewed_integration_pin.json",
                "docs/bosla_bsa443_reviewed_integration_authorization.json",
                "docs/bosla_bsa443_reviewed_integration_pin.json",
            ) for x in expected_paths)):
        raise AuthorizationHold("BSA456_ALWAYS_DENIED_PATH")
    # A local JSON claim is never proof of who created it. The master-pinned
    # independent owner Ed25519 key verifies an exact-head detached signature.
    try:
        signed_issuer = _verify_independent_owner_issuer(claim)
    except issuer473.OwnerIssuerHold as exc:
        raise AuthorizationHold(str(exc)) from exc
    return {"authorizationMode": "BSA456_EXPLICIT_OWNER_EXACT_HEAD_DUAL_CI",
            "ownerIssuerVerification": signed_issuer,
            "ownerLogin": "tlyoon", "reviewers": [],
            "humanReviewClaimed": False, "ownerReceiptPath": str(receipt),
            "allowedExceptionalPaths": sorted(
                set(expected_paths) & SPECIAL_EXACT_ALLOWED)}
