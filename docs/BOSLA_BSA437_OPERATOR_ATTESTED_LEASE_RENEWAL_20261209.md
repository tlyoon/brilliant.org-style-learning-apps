# BSA437: authenticated-Drive master lease renewal handoff

**Incident:** On 9 December 2026 the Dell-115 BSA400 15-minute scheduler continued read-only source/HMAC verification at signed **106/429** but BSA431 refused creative dispatch with `BSA431_EXPIRED_CREATIVE_AUTHOR_DRIVE_LEASE`. The existing lease expired 2026-12-09T02:42:56Z. Main remains `07d196ab3b981643ac767ef77c5a1ddf9065a96c`; browser recovery PR #282/#283 are separate, unmerged and lack independent review. Dell-115 was reported offline again at the latest attempt to renew.

## Narrow development change

`scripts/bosla_bsa437_operator_attested_lease_renewal.py` defines a one-shot operator-mediated renewal that is **not** installed in the running Dell controller. An independently authenticated *operator* must first fetch the exact master file metadata through the logged-in Google Drive connector. The program **cannot** log into Drive, verify the origin of an arbitrary JSON file, or automatically renew from the old lease. It must never be run by an untrusted code-proposal worker or by BSA400's 15-minute read-only scheduled loop.

The operator-supplied, non-secret JSON observation has exact keys `verifiedVia` (literal `AUTHENTICATED_GOOGLE_DRIVE_CONNECTOR`), `observedAtUtc` (actual UTC time of that connector request), `masterFileId`, `masterSha256`, `masterRevision`. The observation is valid for at most **five minutes** after its real authenticated retrieval, never for a future timestamp. The reviewed local `docs/universal_master_source_pin.json` must match ID, SHA-256 and exact remote revision, and the original local 73-kB master must match the source SHA byte-for-byte through the existing `governor.validate_master` path. Check the existing owner scope and clean pinned protected `main`. Only then, preserving the old receipt on every failed gate, atomically replace the previously verified expired receipt with a locally time-bounded **23-hour** receipt and read back through the original `BSA400._live_lease` verifier.

No new scheduler, GitHub merge, Chrome navigation, worker start, AI provider call, scientific HMAC signature, model Send, student publication, or source mutation is authorized by renewing a lease. Any later BSA431 dispatch still independently re-checks fresh lease, signed 106 science, protected main and safe one-tab authenticated browser identity.

## Application (only after independent code review, protected merge and clean Dell installation)

1. From an authenticated, active Google Drive connector retrieve exact metadata for file ID `17g84vOa3B0GNRgle294BzpR8HQfe48ev`. Check against the reviewed pin; do not write a receipt based on old metadata, screenshots, offline caches or guessed timing.
2. Record the verified connector result with its actual `observedAtUtc` using the five JSON fields specified above, under a private, non-symlinked operator-owned path. This file alone is not proof of connector authentication: its provenance must be established by the session operator.
3. On the authorized Dell-115 checkout, while still within five minutes of that request, run the reviewed module `python -m scripts.bosla_bsa437_operator_attested_lease_renewal --observation-json <private_path> --apply`. The code applies only the exact lease and returns `workerStarted:false`.
4. Inspect live lease readback and independently rerun the existing controller after verifying the task is not already active. If browser scope/identity is unsafe, classify HOLD rather than retrying model Sends. Academic acceptance remains **106/429** until a separate original-source scientific review/HMAC admits new tasks.

## Explicit limitation

This **does not solve credential-less perpetual unattended renewal**. A scheduler cannot truthfully claim it has authenticated Google Drive merely by timestamping or signing its own old cache. Long-horizon unattended renewal requires a separately reviewed least-privilege Drive metadata authentication channel, owner-scoped credentials with revocation and audit, and adversarial fault-injection; none is included or activated here.

Acceptance requires source-grounded independent review, Windows-only historical and adversarial tests, latest-head push+PR Windows CI, guarded merge and clean owner deployment. This is an unreviewed candidate until those gates complete.
