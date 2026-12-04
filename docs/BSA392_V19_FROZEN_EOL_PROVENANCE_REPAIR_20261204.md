# BSA392 — Original V19 review identity, CRLF archive vs LF Git checkout

Date: 4 December 2026. Host: Dell-115. Codex disabled.

## Verified root cause
The signed V18 Serway Section 9.1 audit uses Git checkout SHA-256:
050918f50d5fa961a6ea7d57a0d4fe27bbace25ae4954fa25ab9b8c982a64858.
The historical 17 original V19 review pairs are bound to archival SHA-256:
aa7b82fa8f256d02e7af1bb0ddfa8b91020b82d100175c14a37834eedb51ff7e.

The checkout has 2,156 LF and zero CRLF newlines, and its exact LF-to-CRLF
byte transform has the old archived SHA-256. The pre-existing frozen
candidate manifest independently attests EOL_NORMALIZED_GIT_BLOB identity,
the old archived SHA, and 18 original activities. The historical review
pairs have 17 distinct hashes and match the archived identities.

## Permanent pipeline remedy
The normal V19 stage still verifies signed immutable V18, original
reviewer receipt identities, the 90-open-gate academic gap audit, and the
17 original review pairs. Its additional identity verifier accepts:
- exactly identical V18 and archival package SHA-256 values, or
- SHA-verified checkout LF to archival CRLF conversion, only if the frozen
  candidate manifest attests that exact origin and 18-activity roster.

Changed science, changed checkout bytes, forged archive SHA, missing
manifest status, changed publication flags or altered original review
claims fail closed. The V19 result receipt signs both package SHA values
and the exact verified identity basis, preserving the genuine old reviewer
source identity without rewriting any historical provider evidence.

No historical ambiguous reviewer role is replayed; these model consensus
records are NOT independent academic proof. All 90 academic gates remain
unaccepted and no public publication, Codex, API calls or new PDF occurs.

## Tests and recovery sequence
Ten new BSA392 tests and nine existing V19 tests pass. Authentic Dell-115
source bytes were checked directly and satisfy the strict EOL witness.
After code and hosted CI validation, integrate by protected private PR.
Allow the Dell no-Codex controller to fast-forward to the new head and
execute a fresh source-free V36 owner run. Academic acceptance increases
only after independent signed A87-A88 readback.
