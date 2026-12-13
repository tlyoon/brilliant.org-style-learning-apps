# BSA471 — recurring protected-release authorization: root cause and repair contract

Source-grounded investigation: 13 December 2026, GPT-6.3-Astra, original Universal Contract Section 25 SHA-256 `5fcf942631a34b466e7f00e0e8b0a9d5fc8702d9d40decc2bb75eba83b54d4fa`.

## Root cause

The earlier BSA443/BSA456 fixes established valid *alternatives* to two independent GitHub collaborators, but they did not grant future controller revisions perpetual authority to release themselves. BSA456's standing route still restricts changes to added, narrowly scoped helper modules (at most 12 changed files); a change to existing controller, reviewer, policy or integration code requires an authentic PR/head/base/path-specific owner authorization or the qualifying peer route. Historical local exact-head records for PRs #299–#305 cannot authorize #313 or #314. Locally consistent JSON fields do not prove who issued an owner grant.

The normal BSA400 controller loads only protected main. BSA468 preinstall recovery is on main, but the source-level BSA469/470 proposals #313/#314 are not automatically installed when they pass CI. A source candidate cannot make the previously installed release executor authorize itself.

## Actual source defects to correct after trusted installation

BSA444's route selection sometimes lets owner-delegated validation shape shadow real peer approval, while an exact-owner record can shadow an eligible peer route. A BSA455 BLOCKED precheck occurs before full route evaluation. Missing issuer provenance for local BSA456 exact-head authorization is a trust flaw. BSA470 dry-run and execute take separate decisions; the candidate can change between the two calls. The first-100 review/history window can be incomplete. Unknown merge outcome must result in original-effect readback, never a second send, and another PR must not be merged in the same uncertain tick.

## Source correction committed in this candidate

The BSA468 advisory graph now excludes the withheld release task and all descendants when choosing an independently eligible next task. A changing unrelated QA candidate no longer resets recurrence identity for the same failed protected effect. Confirmed cycle closure and uncertain-effect readback cannot be overwritten by two-repeat architectural escalation. The selector proposes independent work, but never attests an actual worker launch, authorizes a merge, signs scientific evidence or publishes materials.

## Implemented peer-first selector correction (source candidate only)

The BSA444 route selector now evaluates actual qualifying independent peer approval before exact-owner and bounded standing fallback. A genuine peer-approved low-risk validation PR can no longer be rejected solely because its author is outside the owner-delegated maintenance lane. The exact-owner route remains independent of the optional peer quorum and checks latest review objections, including when GitHub aggregate review status is APPROVED. The standing route continues to require its original narrow owner-author scope. Three adversarial tests prove peer-first choice, permitted exact fallback and refusal after an unresolved review objection. This changes existing protected integration code and **does not** authenticate a local owner-issued JSON file or authorize itself.

## Permanent release architecture and non-negotiable trust bootstrap

- Install a small source-pinned, last-known-good L0 release microkernel outside the candidate checkout. Verify code and policy bytes; read the original signed science frontier without requiring BSA400 to run. Do not import unapproved modules from the candidate.
- Under one singleflight, form a complete exact PR/head/base/path/evidence snapshot, then test authentic peer review, independently authenticated exact-head owner authorization, and restricted standing machine CI separately. Preserve full individual failure reasons.
- Before a protected merge, revalidate current main, latest exact-head push and pull_request CI, reviewer issuer, branch protection, idle workers and source hashes. Persist one immutable intent per original effect. On uncertainty, reconcile that original outcome and perform guarded host readback.
- The first change to the protected release writer or its trust-boundary rules must pass an authorization route already capable of authenticating the owner, or genuinely independent qualified peer review. A model cannot issue its own owner grant or fabricate a reviewer. Routine pure technical changes within the existing standing delegation may then auto-integrate; every future sensitive kernel change remains separately authorized.
- Fail a repeated identical held case once per repo/PR/head/base/policy/failed gate, while dispatching genuinely independent authorized tasks. Require a real separate successor-start receipt to claim advancement. No new 107/429 science claim without original independent evidence.

## Acceptance

Verify the finite source-bound negative regressions, exact-hosted push and PR CI, authentic owner/peer technical authorization, protected merge commit, pinned Dell-115 host deployment, two real 900-second BSA400 cycles and a separately witnessed eligible successor. Keep code-review authorization distinct from external academic review/signing. **Status before protected release: source candidate only.**

Detailed original Codex design: owner-local `BoslaDevelopment/BSA471_Circular_Release_20261213/codex_471_final.md`, SHA-256 `922561ec386abbfeb1f43263870bfccdffe4bd0464bb26823a7c3fffadb9c291`. This is technical guidance, not signed review or release authority.
