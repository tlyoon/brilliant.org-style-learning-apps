# BSA404: recover verified signed academic proof after JSON tuple/list round-trip

## Original failure and root cause

On 5 December 2026, the user-directed BOSLA original Serway scientific continuation produced a *new valid original-source academic proof candidate* under reviewed BSA402 feature HEAD `a2de9bd9a608d1c8edee0ef6edf7bfb89e771cb5`, now merged via PR #250. The real source-bound V36 was regenerated and independently signed; BSA399 restored the missing per-head BSA274 academic registry, and 89 predecessor tasks were independently reopened.

The new first matching-target academic admission created an owner-private receipt but its final stage stopped: `V3_NATIVE_ADAPTER_V6_CHECKPOINT_CHANGED`. Source and predecessor verification were not the cause. The target proof's SI dimensions used Python tuples, which JSON stores as lists. `_v6_checkpoint` compared the unnormalized in-memory result to its stored JSON form and incorrectly called a mathematically unchanged, correctly HMAC-signed proof receipt altered.

**Independent recovery:** Before any further writing, the signed existing receipt was independently reopened with `_verify_receipt`, original Serway/V20/V36 and all 89 predecessors reverified, its integrity SHA matched the reconstructed expected canonical JSON, and both tested registry SHA paths agreed. The receipt was not overwritten or quarantined. Only the missing frontier was then signed via the already existing `_v6_checkpoint(frontier, _frontier_body(...))` and independently reopened with `verify_target0`. Result: **90/429 genuinely accepted**, **339 remaining**, original source-proof head `a2de9bd9a608d1c8edee0ef6edf7bfb89e771cb5`, target0 task ID `8ff9b260dda832e5cd0bf7c5b4af089d37dc0bde3b40d734647fffee3a2260b4`, source receipt SHA `b3f18d290490fed38abd27944a94a5012c3167152b8edc964fd846af932fc321`. No new provider calls, no other PDF, no public publication, **0/90 full academic activity passes**.

## Permanent reviewed repair
In `app_generator/runtime/v3_mechanics_models_targets_meaning_academic_admission.py`, `_receipt_body` now normalizes the nested new target meaning proof through the same standard JSON serializer BEFORE immutable receipt writing and future idempotent compare. This changes neither the canonical bytes nor the receipt digest of existing valid evidence; it only prevents a tuple-vs-list Python type mismatch when reopening JSON. The original signed HMAC evidence remains independently readable across code heads. The strict existing bad/altered receipt fail-closed rule is unchanged.

New adversarial regressions:
1. Valid nested SI tuples are normalized to JSON-native lists in the body before signing.
2. A signed proof receipt written to disk can be re-signed idempotently without changing its bytes or integrity digest.
3. Modified/corrupted signed source receipt remains rejected, never overwritten.
4. The existing signed 89 predecessor and current-V36 source conditions remain required for any new admission.

The BSA400 native, no-Codex deterministic supervisor was genuinely run on merged PR#250 current `main` `f3af59fff777fd4f528d798d689debff54bc61c2`, independently read back **90** accepted original-Serway tasks and preserved 339 outstanding, five independent stages verified with zero blockers and no source mutation. Full academic activity gates stay 0/90.

The BSA404 **code change** still requires independently green hosted push+PR CI, guarded protected-main integration and Dell refresh. Do not confuse this code PR with the already accepted 90th academic proof.
