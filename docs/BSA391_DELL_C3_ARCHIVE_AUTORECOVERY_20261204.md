# BSA391 — Dell-115 original C3 archive self-recovery (4 December 2026)

## Root cause and verified recovery
The V17 original archived C3 handlers failed with ValueError because seven
immutable November 2026 campaign files were absent from
C:\Users\tlyoon\BoslaDevelopment (the parent of the authorized local repo).
The authentic originals were found in the user's Google Drive mount:
G:\My Drive\Projects\yoga 6\brilliant-project-continuity.
Their seven SHA256s are permanently pinned in
scripts/bosla_dell115_c3_archive_recovery.py. The original bytes have been
copied and independently verified on Dell-115. The original campaign remains
FAILED_LIMITED_CAMPAIGN; this is not a scientific pass.

## Retained repair mechanism
- The scheduled Dell-115 no-Codex runner invokes bounded C3 archive
  self-recovery before the owner/repair/science dispatcher.
- Every missing file is SHA-verified against the pinned original, staged on
  the local NTFS target and atomically linked into place without overwriting
  any existing evidence. An existing divergent file stops only the archive lane.
- After all seven are verified, independent original C3 evaluation and
  the two real frozen package digests are rechecked.
- At a code head verified with both hosted GitHub CI events, and only when the
  original source and signed history are present, the production Dell clone
  invokes the existing source-free V36 owner in a bounded no-model child.
- The attempt is checkpointed by exact code head, archive fingerprint and
  signed-history fingerprint. An unchanged failed signed attempt is not blindly
  replayed. A new verified Git head or new signed evidence permits a new try.
- This does not authorize Codex, Gemini, API spending, new PDF downloads,
  public deployment, or academic acceptance. Original signed source evidence
  remains mandatory; the count does not advance until independently verified.
- The prior per-head V17 failure receipt was immutable. A direct retry at the
  same head correctly stopped with V3_NATIVE_ADAPTER_V6_CHECKPOINT_CHANGED.
  BSA390 PR #237 was merged on the protected feature branch to isolate genuine
  C3 failure from independent Serway V18 without reclassifying C3 PASS.
  A fresh source-free run is required at the resulting new code head.

## Validation
On Dell-115, the genuine historical C3 preflight verified both original frozen
packages and the unchanged failed C3 evaluation.
Nine new BSA391 unit tests cover hashes, idempotence, tampering, absent
archive, traversal, no-provider owner dispatch and one-shot replay guards.
BSA384 (17 tests, 1 skipped) and BSA385 (11 tests) regression suites passed.

## Limits
Unattended source-free scientific continuation is possible only for
source-bound tasks the repository already knows how to produce and verify.
No unattended non-Codex *novel code authoring provider* is connected.
Never report scheduler cycles, previews, browser QA or failed C3 as
formal acceptance. Follow the same privately reviewed PR, green CI, protected
branch merge, and Dell exact-head readback for each repair.
