# BSA395: immutable Universal Contract Windows EOL identity

4 December 2026. Dell-115-only, no Codex and no scheduler.

The normal BSA394 v8 contract SHA pin was the SHA-256 of the LF
Git checkout, 3476641509d1a60cb29df7d2d6f75d6a27e9338b5ff4d244493f9f0902655fcc.
A newly cloned Dell-115 main-integration checkout used Git
core.autocrlf=true: all 114 line endings became CRLF, changing its raw
SHA to 4620602115811723f0d200ae5d6fe6ac475546aa5e7068cf9a172f3406086513.
After transforming only those CRLF bytes back to LF, the entire
original text reverified to precisely the pinned SHA; no scientific,
security, or authorization words changed. This recurs from the
BSA392/BSA393 original review EOL identity defects.

The normal BSA394 session preflight now permits either byte-exact LF
or the exact normalized Git-blob equivalent. Any changed text, lost
pin, unpaired carriage return, unsafe provenance or policy mutation
fails closed. It reports BOTH the canonical pinned digest and the
checkout-byte digest, plus a versioned provenance basis. Tracked
.gitattributes pins the three contract-bearing files to LF in new
Git checkouts. Existing checkout bytes do not need to be rewritten.

Three negative/positive tests extend BSA394 to 26 cases. Follow with
real fresh-clone test, source-free CI and guarded PR integration to
development and authoritative main. Never count source text conversion
as scientific acceptance; only original signed A87/A88 may increase 86/429.
