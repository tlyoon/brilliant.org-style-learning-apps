# BSA442 — prevent two-task oversized-repair ping-pong across BSA400 cycles

Date: 10 December 2026. **Source-grounded isolated code candidate, not live.** Stacked on BSA441 PR #288 exact head `17202674604c7aad9a5b42b8317d949a5fafda0d`.

## Historical root cause
- BSA419's rejected original model text can exceed the authenticated browser composer limit. BSA441 correctly detects and defers the original pre-Send oversize, but in its _select_independent_lane only the *current* source task is excluded.
- With two independently eligible oversized tasks A and B, BSA441's A -> B handoff can next choose A again after B errors; on the next scheduled BSA400 invocation, the temporary exclusion is lost. This violates the Universal Contract despite a successful single-handoff test.
- No second model Send, academic HMAC sign, shared Chrome window mutation, or student publication is justified by a pre-Send size hold.

## Normal path BSA442 repair
- On exactly `BSA441_OVERSIZED_FRESH_REPAIR_DEFERRED_NO_SEND`, require `sendAttempted: false`, the original complete reply SHA, original job identity and exact `repairIdentity` matching the immutable local original rejection. Store a bounded atomic `bsa442-oversized-repair-deferrals.json` in the existing worker state directory.
- Each source task selection re-verifies the eligible roster, original source+candidate hashes, signed academic count, historical code-head provenance, original rejection journal, raw reply SHA, and repair identity before excluding the technical deferral. A protected Git merge alone does NOT erase the old technical hold: BSA418 reopens the authentic original Send at its historical base head. A changed source/candidate/signed frontier resets the technical scope. A valid one-time repair journal or independently changed outcome makes the original eligible for normal separate review.
- For A, B both deferred, select the distinct verified C within the existing 3-lane budget; on restart the same verified exclusions remain. If no eligible work remains, report an explicit bounded hold instead of pretending progress. On the real Dell-115 original response, the first rejected model Send was made at main `3e3fe69`; after BSA441/442 are merged the new main SHA changes. The BSA442 registry must resolve that original old-head receipt rather than computing repair identity from the new-head task.
- Never truncate original evidence, retry uncertain Sends, accept altered receipts, sign science, add a scheduled task, use Codex or paid model APIs, or publish coursework.

## QA gates
- At first focused run the new code revealed fixture incompatibility (legacy tests use a valid 40-hex Git head, not 64-hex; unittest's internal _outcome name collided with a test helper). Both issues were repaired without relaxing real source validation.
- Isolated focused BSA442+BSA441+BSA426: **36/36 passed** on Dell-115 after historical cross-head fix with real test interpreter. Includes A -> B -> C across restarts, signed scope invalidation, tampering, uncertain Send, no source task, and completed repair journal.
- Need full historical BSA4 regression, recurrence/manifest check, and exact hosted Windows CI on final branch head. This proposal is **not merged or deployed**; original science remains **106/429**, 323 remaining.

## Integration
- Protected main currently `3e3fe69a912409ab0fe6bd62725e5d309f90283e`. PR #288 BSA441 remains open, unmerged with no submitted independent review. This BSA442 branch is dependent on BSA441; require legitimate protected review and correct dependency order.
- Verify clean/idle Dell BSA400/BSA415 before switching live tree; do not kill user Chrome or active source-bound workers.
- Only after independently approved guarded merge, verify live scheduled BSA400 creates BSA415 and dispatches a genuinely different source-verified task rather than repeating BSA419. Scientific high-water cannot advance without distinct original Serway independent proof.
