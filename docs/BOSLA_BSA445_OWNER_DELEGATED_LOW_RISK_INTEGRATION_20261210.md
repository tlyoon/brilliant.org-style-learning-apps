# BSA445 — owner-delegated low-risk integration lane

10 December 2026. This code candidate extends BSA444 PR #291; it does not claim an independent GitHub reviewer has approved source code.

## Why this is necessary
The repo's sole actual collaborator is `tlyoon` (verified via the authenticated GitHub collaborators API). BSA444 requires different independent approvers for every eligible PR, and two for core runtime/controller changes. Its standing reviewed-PR automation therefore has no currently usable human review provider, even though the owner explicitly requires autonomous long-horizon technical development. BSA443 previously integrated the *exact owner-authorized* PRs #288 and #289 through SHA-pinned dual-CI gates, without falsely claiming human GitHub review. BSA445 generalizes only a **low-risk** owner-delegated part of that precedent.

## Two separate, noninterchangeable authorization routes

1. **Real independent GitHub review (BSA444):** for modifications of controller/runtime scripts and existing code, require independent same-head GitHub approvals from write-authorized collaborators (two for core), source-grounded tests, protected main and both exact-head CI events. No relaxation.
2. **Owner-delegated machine-validated validation additions (BSA445):** only when the GitHub PR author is `tlyoon`, changes consist of **new** Python validation modules under `app_generator/validation/`, new BSA adversarial test modules under `tests/`, and registered evidence documentation; at most 12 changed files. The code must NOT use BSA415 model-generated file names (`bsa415_*.py`, `test_bsa415_*.py`), change any existing Python file, modify controllers/runtime, alter any protected policy/CI/credentials or delete/rename files. Actual unresolved GitHub CHANGES_REQUESTED reviews block this mode. It is explicit owner-delegated validation, **not a human review**.

Every candidate still passes the separate BSA396 current-main GitHub branch-protection proof, source-grounded technical repair manifest/recurrence ledger, independently executed same-head push AND pull-request CI, clean/idle BSA400/BSA415 worker gate, bounded one-merge-per-tick and durable exact-PR merge-intent crash recovery. No code is promoted merely by being a raw browser model reply.

## Historical recurrence prevention
- The pre-BSA443 deadlock was green CI -> open PR -> no protected integration -> repeated BSA419 oversized source task. BSA443 resolved a two-PR exact owner scope but not arbitrary future tasks.
- BSA444 attempted general reviewed PR auto integration but had **zero different-author, write-authorized collaborators** available to approve, so the review lane could never fire.
- BSA445 adds a secondary, narrowly scoped owner delegation so routine validated new test/proof modules do not sit unmerged indefinitely; core fixes still require real reviewed approval or a separate *explicit* owner exact-SHA authorization. Do not silently expand the BSA445 code allowlist.

## Verification and deployment
Isolated branch is based on unmerged BSA444 PR #291 at `b10ff34230bf3a45e01e32bd4eacea8e1944a1a0`. Dedicated negative cases cover third-party authors, raw BSA415 model files, modification of existing Python, core controller code, unresolved human review objections, failed exact-head CI, dry-run no merge, and crash-safe replay. Final regression and GitHub CI must be read from the exact latest BSA445 SHA, not from earlier BSA444 CI.

The generic BSA431 `automaticGitHubMergeAuthorized:false` and `unreviewedModelCodeMayBeExecuted:false` remain intact. No scientific HMAC admission, course/student publication, extra task schedule, paid API or Codex. Scientific frontier remains 106/429 unless independently advanced by the original source procedure. A separate authorized, guarded bootstrap merge of PR #291 then this stacked change is required; a PR is never equated with live deployment.
