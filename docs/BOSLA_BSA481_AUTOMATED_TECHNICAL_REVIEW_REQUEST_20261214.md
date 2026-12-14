# BSA481 automatic independent technical review-request broker

14 December 2026. **Source candidate; not protected deployed.**

## Root cause and previous policy

Hosted CI for core PR #317 passed four jobs but BSA444/BSA456 correctly rejects current-head reviewerless core changes. No number of 900-second controller reruns creates an independent GitHub reviewer. BSA456 already supports restricted machine-CI delegated new helper code and exact-owner exceptions. Standing peer-reviewed core changes still need independent write-authorized GitHub reviewers; a bot or the owner/assistant cannot be fabricated.

## Actual normal effect

The normal BSA444 review-first path now calls BSA481 when GitHub's current-base core PR is BLOCKED. BSA481 validates the exact PR/head/main; reads SHA-pinned trusted automated reviewer identity roster; independently verifies GitHub write permission; excludes the author; journals an exclusive durable effect claim; submits at most one bounded GitHub API reviewer REQUEST and reuses that journal on subsequent 900-second cycles. If the bot later independently reviews, BSA444's original current-head collaborator approval, source manifest, dual CI, clean idle and protected merge gates remain authoritative. New reviewer requests do not themselves satisfy any merge approval. No new scheduler, GUI, model provider, science signature or student publication.

## Unresolved real external dependency

The initial owner-pinned reviewer roster is deliberately empty because no independently authorized automated GitHub reviewer service/account has been established. This remains BSA481_INDEPENDENT_TECHNICAL_REVIEW_AUTOMATION_NOT_PROVISIONED, and no review-request API effect occurs. To activate the previously designed unattended release loop, the repository owner must install/configure genuine independent automated review service accounts with write access and separately integrate an authenticated policy+SHA-pin change. A current-head PR with two real verified approvals remains a separate gate; an external bot may be unavailable or unable to satisfy protected branch GitHub review rules. PR #317 itself cannot be auto-merged until those original gates or genuine owner-exact permission are satisfied. This source does NOT eliminate the absence of the external service.

## Tests and safety

Adversarial tests verify no account -> no mutation, wrong head/base/draft hold, author self-review rejection, incomplete/unprivileged bot denial, real request with once-only journal, no second request after ambiguous outcome, wrong-head approval rejection, change-request negative control, verified distinct external approvals remain just evidence to BSA444, and actual BSA444 normal-path hook. Run contract/lint/full relevant unit tests; require dual exact-head hosted CI, protected owner approval, quiet Dell cutover and real scheduled-cycle receipt. Scientific high-water remains 106/429.
