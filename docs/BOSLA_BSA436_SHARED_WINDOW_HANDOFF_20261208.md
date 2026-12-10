# BSA436 phase two — proposed safe shared-HWND handoff

Date: 8 December 2026. Parent incident: https://github.com/tlyoon/brilliant.org-style-learning-apps/issues/281.
The initial code review was stacked on PR #282. After PR #282 merged into protected main on 10 December 2026 (commit 08d2538), this PR #283 was retargeted directly to updated main for a fresh exact-base/head check.

New defense-in-depth regression (8 Dec 2026): exact multi-tab hold now exits
BEFORE BSA435 archival/conversation lifecycle reconciliation and closes only
the local UIA wrapper. A dedicated fault-injection test asserts that the
lifecycle function is never invoked and no model Send is made.

The old BSA415 process stayed alive after the one-tab Chrome project window
was modified into a two-tab window displaying an unrelated project.
The real strict BSA416 guard correctly refuses this browser. A healthy
liveness claim alone does not complete code-writing or academic review.

The candidate BSA415 long loop now returns a terminal source-bound checkpoint
on exact BSA416_REFUSE_SHARED_MULTI_TAB_BROWSER_WINDOW and releases only
its local UIA wrapper. It NEVER navigates, clicks or closes the user's
Chrome window. Any earlier ambiguous model Send, one-time repair, source SHA
and conversation journal remain untouched, not implicitly failed.

The BSA431 existing scheduled broker separately requires all of its original
source, HMAC-verified 106 frontier, current clean protected main and truly
fresh authenticated Drive master gates, plus verified zero BSA415 worker
processes before a new writer may launch. A *new distinct owner permission*,
existingUserChromeSharedWindowRecoveryAllowed, must be exactly TRUE to
authorize this new browser recovery type; it is added explicitly as FALSE
in the code-reviewed owner policy and must not be inferred from BSA434's
already-approved missing-HWND permission. Without it, only a documented
hold is possible.

The proposed BSA436 recovery rechecks the exact SHA-bound old PID/HWND/session
binding, validates the actual old HWND still exists, and independently proves
it has multiple tabs (only the specific BSA416 multi-tab refusal is accepted).
Without touching any existing tab or draft it writes a SHA-bound one-shot
request journal, asks the same user Chrome process/profile for ONE new
--new-window targeting the hardcoded BOSLA project, and validates precisely
one new authenticated, empty, one-tab window while all old HWNDs remain
present. It again checks zero workers, the old shared state and original
binding before committing the new binding and launching at most one source
writer. An ambiguous launch cannot be retried.

No original chat gets moved or deleted. BSA435 independent evidence and
90-day delete-only-reporting constraints remain unchanged. No Codex, paid
provider API, new scheduler, unreviewed model code merge, independent science
HMAC bypass, source mutation, or student publication.

### Native race hardening — resumed work on 8 December 2026

A safe initial empty, signed-in, single-tab Chrome UIA verification is not
sufficient when the user can create/close other windows or change the candidate
window during validation. BSA436 now takes a fresh HWND inventory *after*
the first candidate verification; it demands that all original user windows
remain and **exactly one** new candidate window exists. It rechecks the
worker, previous shared-tab refusal and original binding, then performs a
second read-only authenticated/empty draft verification plus a final HWND
snapshot immediately before rebinding. Any new foreign window, disappearing
user window or authentication change causes an explicit durable HOLD; the
one-shot Chrome launch journal is not replayed or erased.

The parent BSA431 broker also independently reopens the original protected
main, immutable instructor Serway source/frozen candidate, signed science
frontier, fresh authenticated Drive lease and revocable owner permission
after *either* new-window recovery path. It forbids writer dispatch when a
second real worker appears, the original academic source changes, the Drive
lease expires/changes, or approval is withdrawn during the window request.
Original Drive SHA/revision are copied into immutable values so mutable
receipt aliases cannot conceal a source change. These checks do not approve
live window recovery, which remains explicitly disabled by default.

New adversarial regression cases cover a second user Chrome window created
during verification, closure of an original user window, a candidate changing
to an untrusted draft, a second new window on final recheck, a newly running
worker during recovery, revocation of owner policy, original Serway SHA
mutation, Drive lease expiry, and changed Drive source revision. All hold
before a replacement code writer launch; no protected or user Chrome actions
are performed in tests.

A successful feature test does NOT prove any real new Chrome window was
opened, nor does it authorize active code development. Before activation:
complete latest-head Windows push and PR CI, independently review this
change and source policy, establish exact scoped owner approval, protected
merge, clean Dell-115 deployment when the previous worker is absent, and
capture native one-shot window/worker evidence. Scientific count remains 106/429.

### Protected integration gate — 10 December 2026

The owner-directed, source-reviewed **read-only** health-reporting stage was
integrated as protected GitHub PR #282 (merge commit `08d2538`) and was
installed in a clean, idle Dell-115 controller checkout. This PR #283 remains
a separate follow-on containing the tested shared-window exit/recovery path.
The owner policy's `existingUserChromeSharedWindowRecoveryAllowed` is still
**FALSE**; merging this code does not grant native shared-tab recovery or an
untrusted model Send. The subsequent lost-original-PID BSA438 repair in
PR #285 is a separate downstream stack stage, not included here.

A fresh CI run must verify the PR #283 patch against protected main after
this base transition, not reuse the earlier successful PR event against the
old phase-one feature branch. The pre-retargeted 10 December canceled workflow
was an interrupted CI attempt, not a source-code regression; it must not be
reported as PASS. The next guard remains exact-head Windows/push+PR tests,
source review, protected PR merge, source readback and clean Dell installation.
Neither this feature, code review, nor CI can sign original Serway science;
independent academic high-water remains **106/429**.
