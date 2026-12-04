# BSA394: Dell-115-exclusive Bosla development restart

4 December 2026. No Codex, no other PCs, no scheduled automation.

## Proven historical failure
The Dell controller reached cycle 210 at 86/429 accepted tasks. V19/V22
were repaired in PRs 239/240, hosted checks passed and current-head V36
was signed at 0a540e2. Yet the runner never called existing A87/A88
admission, repeatedly reporting successful no-progress cycles.
Native reviewer config still specified Yoga6. Canonical main was 6911b0d
and private development was 0a540e2 (33 dev-only versus one main-only).
The development branch had no native GitHub branch protection.

## Implemented mechanisms
- Mandatory version 8 SHA-pinned universal contract and required entry gate,
  with both host properties, exact local repo, no Codex and one-PC policy
- Retire conflicting Yoga6 native-review host authorization
- New Dell-only read-only session preflight checks repository branch, clean
  checkout, main integration debt, checkpoint, contract, registry and hash
- Normal runner checks preflight and detects three identical academic no-gain
  cycles, then takes a different A88 formal admission pathway instead of
  repeating V36; original source, A87 predecessor and signed receipts remain
  immutable and mandatory
- Old scheduled task remains removed; installer refuses resurrection while
  the explicit stop marker exists

## Verification and safeguards
A new targeted hostile test suite tests policy tampering, pin amendments,
cross-host attempts, source config, stale-head Git, repeated cycles and
no-schedule. Reconcile reviewed code into private branch and canonical main
only on both exact-head push and PR hosted CI green. Prove A88 separately
via real Dell source-bound signed readback before reporting beyond 86/429.

## Remaining risks
Active ChatGPT coding is not a true unattended creative model on Dell.
Host string checks are defense in depth, not cryptographic hardware trust.
No scheduler may be restarted without fresh explicit user approval. Main
branch protection must be enabled or equivalent CI/merge gates verified.
