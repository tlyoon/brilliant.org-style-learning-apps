"""BSA437: one-shot *operator-mediated* renewal of the BSA400 Drive lease.

This file cannot authenticate to Google Drive. Only an authorized operator who
has just used the authenticated Drive connector may supply the observation.
Never run this from the read-only 15-minute scheduler or from model proposals.
It does not start a worker, click Chrome, sign science, or merge code.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path

from scripts import bosla_bsa400_continuation_supervisor as controller
from scripts import bosla_portable_development_governor as governor

MAX_OBSERVATION_AGE = timedelta(minutes=5)
LEASE_DURATION = timedelta(hours=23)
REQUIRED_SOURCE = "AUTHENTICATED_GOOGLE_DRIVE_CONNECTOR"


class RenewalHold(RuntimeError):
    """A failed authorization gate; leave the previous lease unchanged."""


def _utc(value: str) -> datetime:
    if type(value) is not str or not value or len(value) > 80:
        raise RenewalHold("BSA437_INVALID_OBSERVATION_TIME")
    try:
        result = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise RenewalHold("BSA437_INVALID_OBSERVATION_TIME") from exc
    if result.tzinfo is None:
        raise RenewalHold("BSA437_UNZONED_OBSERVATION_TIME")
    return result.astimezone(timezone.utc)


def prepare_receipt(*, root: Path, master: Path, metadata: dict,
                    now: datetime) -> dict:
    """Validate a *freshly operator-verified* connector observation and pins.

    The caller, NOT this function, must establish that metadata really came
    from the user's authenticated Drive connector. An arbitrary JSON file is
    not cryptographic evidence of Google authentication.
    """
    if now.tzinfo is None:
        raise RenewalHold("BSA437_UNZONED_LOCAL_CLOCK")
    now = now.astimezone(timezone.utc)
    if type(metadata) is not dict or metadata.get("verifiedVia") != REQUIRED_SOURCE:
        raise RenewalHold("BSA437_OPERATOR_AUTHENTICATED_CONNECTOR_REQUIRED")
    seen = _utc(metadata.get("observedAtUtc"))
    if not timedelta(0) <= now - seen <= MAX_OBSERVATION_AGE:
        raise RenewalHold("BSA437_STALE_OR_FUTURE_CONNECTOR_OBSERVATION")
    pin = governor._load_json(root, governor.SOURCE_PIN)
    if (metadata.get("masterFileId") != governor.MASTER_ID
            or metadata.get("masterSha256") != pin.get("verifiedSourceSha256")
            or metadata.get("masterRevision") != pin.get("liveSourceVerifiedAt")):
        raise RenewalHold("BSA437_REMOTE_MASTER_DOES_NOT_MATCH_REVIEWED_PIN")
    # Verify actual local master bytes too; no offline cache used as a
    # substitute for a newly authenticated remote observation.
    governor.validate_master(
        root, master, live_sha=metadata["masterSha256"],
        live_revision=metadata["masterRevision"])
    owner = controller._authorization(root)
    scope = governor.validate_project_policy(root)
    if (owner.get("newAIProviderCallsAllowed") is not False
            or owner.get("publicCoursePublicationAuthorized") is not False
            or scope.get("codexAllowed") is not False
            or scope.get("existingTaskCreativeBrokerAuthorized") is not True):
        raise RenewalHold("BSA437_OWNER_SCOPE_NOT_VERIFIED")
    git = governor.git_reconcile(root, fetch=False)
    if (git.get("localSha") != git.get("mainSha")
            or git.get("branch") not in ("", "main")):
        raise RenewalHold("BSA437_CLEAN_PROTECTED_MAIN_REQUIRED")
    body = {
        "taskName": controller.TASK_NAME,
        "masterFileId": governor.MASTER_ID,
        "verifiedVia": REQUIRED_SOURCE,
        "masterSha256": metadata["masterSha256"],
        "masterRevision": metadata["masterRevision"],
        "authenticatedAtUtc": now.isoformat(),
        "validUntilUtc": (now + LEASE_DURATION).isoformat(),
    }
    return {**body, "integritySha256": controller._digest(body)}


def renew(*, root: Path, master: Path, lease: Path, metadata: dict,
          now: datetime) -> dict:
    """Replace one old verified receipt atomically, never start any worker."""
    with controller._singleflight(lease.parent / "BSA437_lease_renewal.lock"):
        candidate = prepare_receipt(root=root, master=master,
                                    metadata=metadata, now=now)
        if not lease.is_file() or lease.is_symlink():
            raise RenewalHold("BSA437_EXISTING_OWNER_LEASE_REQUIRED")
        # Expired is allowed for read-only proof, corrupt or changed is not.
        prior = controller._live_lease(root, lease, now)
        if (prior.get("masterSha256") != candidate["masterSha256"]
                or prior.get("masterRevision") != candidate["masterRevision"]):
            raise RenewalHold("BSA437_PRIOR_MASTER_PIN_CHANGED")
        controller._write(lease, candidate)
        checked = controller._live_lease(root, lease, now)
        if checked.get("contractVerificationMode") != (
                "WITHIN_RECENT_LIVE_ATTESTATION_WINDOW"):
            raise RenewalHold("BSA437_NEW_RECEIPT_READBACK_NOT_FRESH")
        return {
            "status": "BSA437_OPERATOR_ATTESTED_LEASE_RENEWED",
            "masterSha256": checked["masterSha256"],
            "masterRevision": checked["masterRevision"],
            "validUntilUtc": checked["validUntilUtc"],
            "workerStarted": False,
            "newAcademicAdmissions": 0,
            "automaticCodeMerge": False,
            "publicationAuthorized": False,
        }


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--observation-json", required=True,
                   help="Fresh metadata supplied by an authenticated operator")
    p.add_argument("--apply", action="store_true",
                   help="Explicitly permit replacing only the verified lease")
    args = p.parse_args()
    if not args.apply:
        p.error("--apply is required; dry invocation never writes a lease")
    evidence = Path(args.observation_json)
    if (evidence.is_symlink() or not evidence.is_file()
            or evidence.stat().st_size > 4096):
        raise RenewalHold("BSA437_UNSAFE_OBSERVATION_FILE")
    metadata = json.loads(evidence.read_text(encoding="utf-8"))
    result = renew(root=controller.ROOT, master=controller.MASTER,
                   lease=controller.LEASE, metadata=metadata,
                   now=datetime.now(timezone.utc))
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
