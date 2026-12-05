# BSA401: non-expiring READ-ONLY verified master pin (5 Dec 2026)

## Failure observed
The BSA400 new independent no-Codex Dell-115 controller scheduled every 15 minutes, but the local BSA400 signed Google Drive attestation had a **24-hour live-freshness window** ending 2026-12-05 23:32:52 MYT. Before BSA401, `_live_lease` stopped all deterministic inspection after that window, including original Serway evidence, regression gates, content checks, and PR inventory. This was a new infrastructure stall not required by the live master Section 23.

## Narrow repair
The owner asked directly to eliminate unnecessary expiry barriers and reuse the existing registered repair route. This version keeps the first authenticated Drive SHA+revision attestation, verifies the local master against the **independently reviewed repository pin on every cycle**, validates integrity/time schema and origin, and checks current `origin/main`. A formerly expiring 24-hour `validUntilUtc` is now a **remote-freshness label only**, not a deadline for strictly read-only deterministic verification.

Past this window the supervisor explicitly records `contractVerificationMode=OFFLINE_PINNED_MASTER_READ_ONLY_NOT_REMOTE_FRESH`, `remoteFreshnessVerifiedThisCycle=false`, and `sourceMutationAuthorizedByThisCycle=false`. No source writing, new signed evidence, external provider request, Codex, course release, or main merge is authorized by this scheduled task. Old local bytes alone can NEVER count as live verified Drive freshness for a new code-development session. Such sessions must fetch the live Drive master and independently check source pin, PR inventory, contracts and reviewed branch/main as Section 23 requires.

If the local reviewed master bytes, pinned source ID or signed attestation change, fail closed; if the remote master changes but local mirror does not, a read-only old-pin task may continue its safe checks, but any new source code mutation must independently detect that change using the live authenticated connector and undergo a reviewed pin update. This is not a distributed master-change notification service.

## Distinct verification gates
1. Reproduce the old expired-window error using the previous BSA400 test.
2. Replace it with a real expired-window read-only continuation test; independently rerun `validate_master` on the reviewed source pin and require no remote-freshness assertion.
3. Fault-inject a future attestation, altered signed hash, wrong provider identity and changed reviewed master; all must still fail closed.
4. Run focused unit tests, recurrence-policy gate, lint, exact-head hosted PR and push CI.
5. Merge reviewed code into protected `main`, refresh a clean Dell-115 executor checkout and verify first real post-expiry scheduled cycle. Do not claim this last gate early.

## Separate academic blocker
A routine successful reread of 89/429 previously signed original-Serway tasks is **not new academic advancement**. The next source-bound proof requires a genuinely new reviewed semantic/physics producer, independently signed owner V36/current-head and verification; BSA401 does not forge these results or silently activate a model code-writing backend.
