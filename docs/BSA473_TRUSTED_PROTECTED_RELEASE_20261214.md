# BSA473 — trusted owner release and exact-decision binding

Status: source-level repair candidate; not installed in protected main.
Academic frontier: 106/429. No new signer, reviewer, scheduler, provider or publication.

## Repeated architectural defect

BSA456 previously accepted a self-consistent owner-exact JSON claim stored under
a local agent-writable state directory. The SHA and allowed path values could
match an actual PR, but no cryptographic evidence established that the owner
had actually approved that precise release. BSA470 correctly refused these
claims and therefore could not use the owner-exact route at all. BSA470 also
staged one BSA444 release choice and then invoked BSA444 again for execution
without binding that second selection to the first PR/head/main/review route.

Do not solve either problem by manufacturing a new JSON owner receipt, using
a development model as reviewer, weakening GitHub branch protections, or
treating a past PR authorization as a reusable all-head owner grant.

## Permanent source repair

1. A new BSA473 issuer verifier takes a *separately and previously pinned*
   32-byte owner Ed25519 public key from an owner-controlled independent
   trust root, checks its externally attested exact SHA-256 and verifies
   the detached signature over canonical JSON. Signatures cover exact PR,
   immutable 40-hex head/base, sorted full allowed path set, master digest,
   original owner directive, and explicit no-science/no-publication values.
   Added/removed/changed fields, wrong key, missing attestation, stale head,
   changed main/paths, invalid cryptography and fake approval booleans fail.
2. BSA456 owner_exact now rejects all unsigned and self-provided legacy JSON,
   and returns a verified issuer receipt only after successful signature.
   No code writes owner private keys, pins or signatures.
3. BSA444 stages the exact PR, head, main base, review route, independent
   reviewers and authentic issuer evidence digest into releaseDecision.
   Its execute pass compares the complete same decision before an intent
   or GitHub mutation. An intervening candidate, reviewer or route change
   is a release hold, never a substitute PR merge.
4. BSA470 requires the source-bound staged decision, checks authentic
   owner-issuer receipt evidence for the owner route, and instructs BSA444
   to execute only the exact same decision. A fake successful merge result
   is rejected unless the actual PR/head/main/mode matches.
5. Prior uncertain GitHub merge intents remain non-replayable and protected
   main must be read back. All BSA400 No-Codex and science safeguards remain.

## Required genuine owner trust-bootstrap action

The owner key is deliberately *unprovisioned*. BSA456 therefore has
OWNER_RELEASE_PIN_SHA256=None by default. An untrusted developer, code
proposal worker, local JSON file, Codex answer or GitHub CI run must **not**
turn this into a valid approval. An independent owner-controlled activation
must attest an existing genuine owner Ed25519 public-key fingerprint and
install it in a reviewed/pinned trusted release executor; the private key
stays entirely outside the agent workspace. An owner exact release still
requires the private-key holder to sign the exact PR/head/base/path payload.
The exact head and all files must be frozen before approval, or a new
signature is required after subsequent changes. This is a one-time trust
setup plus per-sensitive-release authority, not per-routine-content work.

Until the trusted pin and exact signature have actually been installed and
verified, all owner-exact release attempts must remain held and unmerged.
The independent real peer-review route and *strictly eligible* standing
routine CI route are separate alternatives, not affected by this hold.

## Acceptance, CI and activation

- Run all BSA473 signature tamper cases, BSA456 owner-route fixtures,
  BSA444 stage/execute decision-drift, BSA470 source-gated release and
  historical regression contract + lint.
- Obtain latest exact-head hosted push and pull-request CI PASS.
- Obtain genuine independently authenticated sensitive source review or
  separately issued exact owner approval; do not self-issue release.
- Merge protected main through the already guarded BSA444 writer only after
  authority and CI, refresh actual Dell-115 host checkout, prove two
  genuine 900-second native cycles and a distinct nonblocked task dispatch.
- Keep BSA472 resident monitor running without a scheduled task, and do
  not enable Codex in BSA400 or grant academic 107 acceptance through this
  technical code repair.
