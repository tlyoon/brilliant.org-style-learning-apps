# BSA444 — Standing independent-reviewed technical PR integration

**10 December 2026.** Follow-up to BSA443's verified protected main integration. This change removes the owner-per-PR allowlist as the required step for every *future* externally approved technical code PR, while preserving independent code review and all separate scientific/source safety gates.

## Mechanism
The existing Dell-115 `BoslaBSA400-NoCodex-Dell115` scheduled Python task invokes BSA443's owner-exact merger first. Once its original PRs #288/#289 are both verified merged, BSA444 selects from up to 50 existing open GitHub PRs (oldest first). For each candidate it requires protected-main base HEAD and CLEAN merge status, exact changed files and registered failure-to-fix evidence, a *genuine independent GitHub review* marked APPROVED for exactly the current commit SHA, an independently authorized write-or-higher reviewer who is not the code author, and independently successful latest exact-head `push` and `pull_request` hosted CI runs. Controller/runtime modifications require two distinct qualifying reviewers; ordinary validation-only changes require one. Any ambiguous, stale, self-approved, untrusted or unreviewed PR is skipped; a failed candidate does not block review of later eligible PRs or the unrelated BSA415 academic code lane.

The policy is separately SHA-256 pinned in `docs/bosla_bsa444_reviewed_integration_authorization.json` and `docs/bosla_bsa444_reviewed_integration_pin.json`. No per-PR owner SHA edit is needed after an independently approved PR passes gates. Code execution/promotion is *still not* allowed for a raw, unreviewed BSA415 model proposal. BSA444 does not review physics, sign scientific HMACs, publish courses, run Codex or paid APIs, read user Chrome, or create new scheduled tasks.

The broker issues at most one merge per existing controller cycle, first writes an immutable merge intent, reuses the original BSA396 exact-head protected-main merger, then guarded-deploys only if no BSA400/BSA415 workers are active. A restart first checks any prior in-flight intent, authoritatively confirms that exact PR and commit are already merged and in main ancestry, and performs only the guarded checkout without issuing another GitHub merge call.

## Safety boundaries and limits
- Exact reviewer identity is validated independently from GitHub: not the PR author, latest APPROVED state on the same head SHA, collaborator permission at least write.
- For changes to core controller/runtime scripts two independent reviewers are mandatory, not just CI; source-bound science approval remains a distinct owner-reviewed process.
- Changes under `.github/`, credentials/private paths or protected owner-authorization policy files are excluded, as are deletes/renames, unbounded diffs and unregistered recovery changes.
- This does **not automatically create** code PRs or independently author reviews. Its purpose is to eliminate the *integration-policy* deadlock once a separate review provider approves an eligible PR. A missing independent reviewer is reported honestly rather than silently changing permissions.

## Verification
Candidate source authored in a separate Dell-115 worktree. Synthetic adverse tests cover self-approval, stale review SHA, revoked approval, missing reviewer permissions, high-risk second reviewer requirement, protected paths, missing recovery evidence, CI/race/worker holds, uncertain merge no-replay and startup recovery. Full historical regression and exact-head GitHub CI are independent required steps before guarded protected integration. The accepted original Serway frontier remains 106/429 until real independent physics evidence is signed.
