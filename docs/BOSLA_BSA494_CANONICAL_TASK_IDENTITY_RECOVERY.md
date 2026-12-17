# BSA494: canonical task identity across protected Git revisions

## Actual cause, observed on Dell-115

BSA493 and PR #326 were protected merged as `5069c2fd9e489779d08a403a660b2e0ce7e5c681`; the existing BSA475 owner controller deployed the source without a popup. The native BSA491 resident (PID 7900, USM\\tlyoon) nevertheless held at `BSA490_MISSING_OR_UNSAFE_SOURCE_RECEIPT`. We reproduced that error read-only by running `_prior_claims_reconciled(owner_state, current_case_sha)`.

The source of the error is a defective notion of *task identity*: a BSA460 case SHA includes `currentProtectedMainSha`. After every protected merge, the case SHA changes even when the scientific and engineering task remains unchanged. BSA490 classified an older claim as a completely different task, then required a `completed-<claim>.json` terminal receipt that does not exist. An empty original Codex log is NEVER proof that the model was not contacted.

**Original A107 attempt:** old main `13fa039b0cdd4fdd48eb888ec9c2a3d3373a5444`, case SHA `d6898f07b5745da8886e81fab4db216e5f08ad88e1bce789e28ac0e90442eee8`, original BSA465 claim SHA `4c0e6615030e6523a14f429fd610a22b31b6f41574b1a28f33980a3afde04a21`. Original immutable outcome is `BSA465_CODEX_RESULT_MAY_BE_UNKNOWN`; there is no terminal receipt and the log is zero bytes.

**New main:** `5069c2fd9e489779d08a403a660b2e0ce7e5c681`, current case SHA `e301e62e9d3947c91baba8a50cba5d2d5345c68afd11e4af034c2142c71a90f6`. Both cases independently re-open with the exact same:
- `canonicalTaskId` = `66847a8e6236deb38f974aa73bef327868559e39affa63daac770053478de881`
- original instructor source SHA = `cdbea066436ace273b94aedc2eb1b22f94d0fd5b0b3f810d6bfc27469a5e7b50`
- frozen candidate SHA = `454715ec1a3e23ce19099d4f1ed56babb1de3c8561473b9072c6e01ffbae9c38`
- scientific high-water 106/429 and exact unchanged engineering defect.

Changing the protected-main SHA, case digest, incident description or a caller-provided task name is **not** new independently authorized engineering work.

## Non-recursive repair

`scripts/bosla_bsa494_cross_revision_task_reconciliation.py` reuses the historical BSA415/BSA431/BSA432 no-replay rule already ported to BSA493. On every production source-bound task:

1. Re-open the current BSA460 immutable SHA-verified case under `owner_state/BoslaBSA400`, not an unverified path or a copied model claim.
2. Validate `canonicalTaskId`, original source, frozen candidate, source-proof hash, accepted scientific frontier and engineering issue.
3. Re-open **every previous BSA465 claim** through the original case from its own protected main, verify original issue and no-publication authority, and classify real process liveness and original journal with BSA493. Never assume `psutil` or process evidence is available.
4. Quarantine any same canonical task, even when the new `caseSha256` differs. Treat the same scientific source/candidate/frontier as the same task even if its name or ID was changed. If a canonical ID is reused with incompatible content, or a source is reused with a different frozen candidate, fail closed.
5. For a *genuinely distinct* task, require verified protected-main ancestry (through native no-popup Git) and either an already authenticated successful terminal receipt or the original age-qualified BSA493 immutable uncertainty deferral. An unresolved/active prior worker holds; an old unknown Send can never be replayed.
6. Write an immutable SHA-bound BSA493 receipt, then one separate `BoslaBSA494/reconciled/task-<current-case>.json` no-replay record for the *same task*. Verify exact bytes on repetition, never silently rewrite provenance or infer a new model budget.

BSA494 has **no code to call a model, query a credential, create a PR, sign scientific acceptance, merge GitHub or publish student material**. Its `maySelectDifferentSourceBoundTask` output is a non-authorizing suggestion requiring a distinct independently selected original scientific task.

## Integration into the working controller, not another dead branch

- **BSA465 selector** checks cross-revision task identity before interpreting source or budget and returns `RECONCILE_PREVIOUS_REVISION_SAME_CANONICAL_TASK` instead of reissuing the same A107 task after each GitHub merge.
- **BSA489 handoff** reopens the original case and persists the historical no-replay classification rather than producing another `BSA489_UNCONSUMED_SOURCE_BOUND_REPAIR_REQUEST`.
- **BSA490 native worker** dynamically reloaded in the running BSA491 resident detects the same canonical task before fresh provider access, model claim, worktree or new Codex request. It writes a truthful `BSA490_CROSS_HEAD_TASK_QUARANTINED_NO_SEND` owner-private receipt and returns without any model/send action.
- **BSA491 resident** reports a clear quarantined task state rather than misreporting a creative worker result. The existing owner PID can consume the new BSA490 source dynamically after protected refresh; it need not be restarted.
- **BSA492 owner bootstrap** can restart an absent resident after a verified canonical no-replay BSA489 handoff, even when there is intentionally no new BSA489 request on disk. Every role, fresh master, no-popup proof, owner Windows SID, clean protected main and process singleflight check remains enforced.

No new scheduler, Startup shortcut, visible PowerShell, self-authorized Codex, protected merge, fabricated reviewer, academic HMAC or video publication is permitted.

## Acceptance gates and scope limits

The source and adversarial tests are a technical candidate until exact-head dual CI, owner/reviewer technical authorization, protected merge, existing BSA475 owner-context source refresh, and actual BSA449/BSA489/BSA490/BSA491/BSA492/BSA493/BSA494 readbacks. Do not claim deployment or long-horizon autonomy based on a PR or mocked tests.

Confirm under real Dell-115 owner execution that the original claim, global GitHub claim, unknown outcome, zero-byte log and nonexistent completed receipt remain unchanged; exactly one correct BSA493 and one BSA494 immutable classification are produced without an A107 retry. Verify no new scheduled task or focus change. A separate source-grounded task must then actually progress through code output, independent QA and protected integration. The A107 science frontier remains **106/429** unless separately and genuinely signed.

**Known limitation:** BSA494 cannot generate a new independent academic task, complete an unknown model Send, invent a reviewer, or authorize an actual Codex request. If BSA482 keeps selecting only the same A107 task, the controller must truthfully report `same task quarantined, no distinct eligible task` rather than poll, recursively reattempt, or pretend new code development.
