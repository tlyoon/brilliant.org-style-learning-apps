# BSA386 — Dell-115 original-archive evidence recovery (3 December 2026)

## Purpose and boundary
Bosla only. Dell-115 only for code development; no Codex or new paid/model
request. Preserve the original Serway PDF, original frozen course packages,
historical two-reviewer records, immutable academic acceptance receipts and
private-only release prohibition.

## Observed root cause
The frozen Section 9.2 source bytes in the original archived Windows record
have SHA-256 `cfe7bab820aa01ce71bd7a6a334c742101ebd10d8895cccd5f05d599030f971c`.
The same verified Git checkout has LF SHA-256
`327c9ae8add51fd95eb0d970ff89d3473c37965d232f5f51da7d051108301802`.
The existing strong frozen SHA + Git blob dual check already proves this
strict, whole-file EOL-only equivalence, but several V3 evidence readers
incorrectly looked for historic reviewer receipts under the LF checkout SHA
instead of the actual original review submission SHA. This caused false
missing-evidence errors and blocked exact original-source V36 rebuild work.

## Repairs
- Existing source-free review and course proposal readers now reuse the
  immutable archive identities only after the strong frozen-source dual hash
  preflight. If a current-checkout receipt exists but is corrupt, they fail
  closed instead of falling back to an older receipt.
- No original tracked source package is edited. Archive byte representation
  is reconstructed in memory when required for authentic historical proofs.
- Recovery restored the exact private corrected Section 9.2 draft,
  confirmed SHA-256 `49a7f18c7cc2b7c00e0b6b23838cca1ed7fe52262384e0c26bbc8360fa3e9174`,
  by existing deterministic original-scoped rules.
- Four historical Section 9.2 original one-activity review slices were
  rebuilt from their original SHA-bound inputs; all four genuine old reviews
  were independently reverified, with no provider request.
- Ten historical Section 9.6 successful supplemental review source-only
  slices were rebuilt from saved exact input IDs, checked against persisted
  assessments. One uncertain and one failed supplemental review remain
  unapproved and were not altered or replayed.
- The earlier V3 proposal can now be deterministically reconstructed on
  Dell-115, but the reconstructed proposal still reports
  `finalTwoScienceIntegrated=false`, so it must not be admitted as the
  former fully source-bound proposal or release-eligible.

## Verification and outstanding scientific blocker
Targeted regression suites were executed on Dell-115; see the associated
BSA386 branch CI and session run log for their exact outcomes.
The automatically scheduled Dell owner remains at **86/429 independently
signed academic tasks**. The A88 original-source preflight remains a preview,
not a new acceptance. Full exact-current-Git-head V36 receipt rebuilding,
source-bound final-two-science evidence recovery, A87→A88 continuity checks,
and an authorized unattended non-Codex science proof producer remain open.

Do not claim this migration repair completes A88 or closes any of the 90 full
academic proof gates. No model/paid calls, public merge into main, or
publication are authorized by this document. The existing Dell-115 scheduled
controller must remain enabled even if the science-specific lane is blocked.
