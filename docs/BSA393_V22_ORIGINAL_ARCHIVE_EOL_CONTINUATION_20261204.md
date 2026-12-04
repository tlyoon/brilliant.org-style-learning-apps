# BSA393 ? V22 original archive identity continuation

Date: 4 December 2026. Host Dell-115. No Codex, paid model or publication.

## Failure proactively detected
BSA392 repaired the original Serway V19 reviewer audit by proving that
the signed LF Git checkout and immutable historical CRLF reviewer archive
differ by exactly the line-ending bytes. The downstream V22 stage still
contained a second direct hash equality test between these same two
legitimate representations. That would reintroduce an avoidable stall.

## Normal-pipeline repair
The V22 signed revised-history reconciliation calls the existing strict
BSA392 source identity verifier before reconciling the 17 original source
review receipts and before staging the four revised provider inputs.
The verifier requires the signed original checkout bytes and authenticated
frozen original manifest, or precisely equal hashes. The V22 signed result
stores the independently verified identity basis and both SHA-256 values.

The detailed V22 candidate planner still requires identical non-Malay
content, exactly four allowed Malay changes, 13 truly unchanged prior
reviewer pairs, four separate never-submitted review inputs, immutable
original index-0 uncertainty, and no scientific PASS or public release.
No old reviewer roles or provider calls are replayed.

## Tests and rollout
Fifteen V22 unit tests pass (three new archival/falsification/dispatch
checks), plus the BSA392 EOL source tests. This repair must be merged
only after BSA392 is integrated and both exact GitHub CI checks pass.
A new-head V36 and independent A87-A88 evidence readback remain necessary
before claiming any count beyond 86/429.
