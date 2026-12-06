# BSA422 — CI update and rerun consistency (7 December 2026)

## Direct live audit

The user asked whether conflicting logic in CI updates was blocking long-horizon BOSLA development. We inspected the REAL protected GitHub `main`, `.github/workflows/validate.yml`, native Dell-115 owner, BSA421 PR267, and the existing reviewed integrator.

The workflow's concurrency key is `validate-${{ github.event_name }}-${{ github.ref }}`. Thus the PR and push validation runs for the exact same commit have DIFFERENT concurrency groups; they do not cancel each other. On PR267 head `3cc09150fe8f356ae519f0229d95ea883ae8dca5`, the actual push run 47674936669 and pull-request run 47715704365 both completed green. No evidence of simultaneous CI edits or destructive updates to main.

The immediate overnight stall was a MISSING PR after the source-bound BSA421 signer was already committed and pushed. The PR was opened as #267 the next morning, both CI events passed, and guarded HMAC receipt admission was then launched.

## Real integration logic discrepancy discovered and fixed

The preexisting `scripts/bosla_portable_main_integrator.py::exact_hosted_ci` selected ANY successful run for each event/commit from up to 100 branch runs. It did not filter to `validate.yml` or require the LATEST result. Thus a prior passing push or PR CI run could incorrectly override a LATER failed, canceled, pending, or stale rerun for the SAME exact Git commit. This was a real fail-open safety defect, even though it did not cause PR267's waiting time.

BSA422 now:
- Reads only the actual `validate.yml` GitHub workflow on the exact branch.
- Checks the full 40-character code SHA.
- Selects the latest GitHub run ID separately for each `push` and `pull_request` event, regardless of listing order.
- Requires BOTH latest runs completed with success, not an old superseded success.
- Fails closed on missing or conflicting run metadata, mismatched workflow identity, a newer failed/canceled/queued run, wrong commit, or missing event.
- Returns exact authoritative run IDs, enabling reviewed reproducible PR integration; it does not start, cancel, or manually update CI or bypass main protection.
- Retains existing source/review branch and protected-main checks; no new scheduled tasks, Codex, paid model API, or learner release.

12 new focused adversarial tests plus existing BSA396 portable regression tests prove older success cannot mask later failures, a newer green can supersede a red, and workflow_dispatch cannot impersonate required PR CI. A genuine live readback of PR267 returned correct separate run IDs: push 47674936669 and PR 47715704365.

## Next real academic continuation

This CI hardening must be integrated AFTER BSA421 PR267's separately reviewed A106 signature/merge, not modify the code SHA mid-signing. The independent HMAC-signed A106 receipt must be reread before claiming `106/429`. The controller must then select and dispatch the next eligible A107 scientific task with original source binding. A valid CI heartbeat by itself is NOT academic progress and must not terminate further development.
