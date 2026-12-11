# BSA450 — trusted independent-review consumer and scoped admission intent

11 December 2026. **Isolated engineering candidate; NOT an academic admission.**

## Root cause

BSA447 executes original-Serway source-proof rules, but BSA400 reports independent science review unavailable and repeats a 15-minute check. The proof module cannot act as its own independent reviewer, and an HMAC admission cannot be triggered by untrusted JSON.

## Engineering candidate

- app_generator/validation/bsa450_original_a107_source_recheck.py separately reopens the original three-page Serway §9.1 PDF and immutable V20 candidate, extracts printed page 212, checks vector/scalar physics, exact EN/MS/ZH prompt and canonical 429-task identity, and computes a distinct rational countermodel. This deterministic recheck is NOT a separate reviewer identity.
- app_generator/validation/bsa450_detached_review_admission.py verifies detached Ed25519 signatures on a fixed academic scope from separately provisioned science, protected-code and academic-owner authorities. It binds reviewer identity (different from producer), original source/candidate/task/evidence/passage hashes, predecessor count, reviewed code SHA, locales and negative physics cases. Public keys must come from separately authenticated owner-owned configuration, NEVER from the review JSON.
- tests/test_bsa450_detached_review_admission.py exercises ephemeral signed fixtures and adversarial changes to source/head/task, forged approvals, publication overreach, missing role and reused keys. Fixture signatures are not real academic approvals.

## Original source identities

Instructor Serway §9.1 PDF SHA256: cdbea066436ace273b94aedc2eb1b22f94d0fd5b0b3f810d6bfc27469a5e7b50.
Frozen V20 three-language candidate SHA256: 454715ec1a3e23ce19099d4f1ed56babb1de3c8561473b9072c6e01ffbae9c38.
First A107 task ID: 66847a8e6236deb38f974aa73bef327868559e39affa63daac770053478de881.
Unadmitted A107 source proof SHA256: 8ffce762c7cf333234e3ffc5ae0d47c6fbbb8249dc169bf955bf6a987bd66b53.

## Trust-separated deployment work still required

1. A genuinely separate authorized science reviewer must independently open the original PDF and frozen candidate, inspect the physics and multilingual negative examples, and sign the exact task-scoped evidence using its provisioned private key that the proposer and controller cannot access.
2. Verify two exact-head CI runs and protected core review (or a separately authorized exact-commit owner exception). An independent code gate authenticates the reviewed head and signs its exact scope.
3. The academic owner separately authorizes the individual source, candidate, canonical task, prior 106 stage, code head and no-student-release boundary.
4. The reviewed private academic signer must reverify the HMAC-signed 106 predecessor, reopen the original source, verify all three authenticated authorities, journal a crash-safe sign-once intent, write exactly one owner-private receipt, independently reopen the complete unique 429-task roster and only then permit 107 → 108.
5. Wire the consumer and signer into the protected normal BSA400 entrypoint, preserving the existing Dell task, the current user desktop, all historical receipts and ambiguous one-time model Sends. No new schedule, paid API or uncontrolled model replay.

**Important limitation:** This candidate cannot itself sign as a reviewer, provide production trusted keys, perform HMAC admission, alter the live BSA400 controller or count 107. It establishes a verifiable authority boundary; the genuine separate reviewer and private signer still need trusted implementation/deployment.

The cryptography package is required for signature verification; missing dependency fails closed. No production private key or owner-private receipt may be committed to GitHub. All protected code review policies stay in force.

## Required verification before a live integration claim

Exact-head push and PR CI, actual original-source Dell recheck, BSA4 historical regressions, independently authenticated reviews, signed predecessor readback, crash/restart sign-once tests, authenticated post-sign verification, protected approval and quiet-Windows acceptance. Mock signatures are never academic acceptance.

## Historical-authority correction, BSA452

The original-source review and owner-authorized academic admission requirement remains mandatory, but the THREE-ED25519-KEY proposal in BSA450 is only an optional higher-assurance review-evidence format. It was NOT used by the successful BSA270/BSA421 science-signing paths and must not become a newly invented prerequisite to all BOSLA review. Reuse BSA421 real original-PDF/HMAC verifier+signer and BSA425 acyclic extension catalog with separate genuine source review and exact-task authorized scientific admission. The BSA451 source recheck is code-path independence, NOT an authorized external reviewer. A draft or CI-green PR alone does not count 107. The BSA452 root-cause entry remains ACTIVE until reviewed code reaches protected main, the Dell normal controller consumes an independently authorized proof, signer writes a crash-safe single-task owner-private HMAC, and a second readback proves 107 then 108. Original authorities and student publication restrictions remain unchanged.

## BSA453 critical authenticity correction

Inspecting the actual historical BSA421 writer and reader proved that the purported historical HMAC receipt is not a keyed HMAC: `_v6_checkpoint` attaches public `integritySha256 = SHA256(_encoded(body))`, while `_read_signed` recomputes a public checksum. This is tamper detection only and is forgeable by a writer able to alter the receipt. We must therefore NOT claim that BSA421 has an already-provisioned cryptographic HMAC private key to reuse. Reuse its **source proof, predecessor checks, staged artifact identity, and independent rederivation**, but establish an actual externally protected signing secret/trust root and independent reviewer authority before signing 107. BSA450 detached signatures remain a possible independently provisioned option, not a mandatory three-person prerequisite. No automatic migration of prior 106, no false historical invalidation, no signer key in a model context or GitHub. BSA453 remains ACTIVE until a trusted authorized signer signs one source-bound receipt and independently verified readback advances a genuine authenticated stage.
