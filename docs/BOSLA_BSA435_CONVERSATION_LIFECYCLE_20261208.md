# BSA435 — source-bound ChatGPT conversation lifecycle

Date: 8 December 2026. Scope: existing authorized, interactive Dell-115 BSA400/BSA415 controller and non-Codex browser worker. The owner asked that BOSLA automatically remove completed proposal conversations from the visible project conversation list **without impairing recovery**.

## Prior failure and design

The prior generator created a new project chat for each original task or format repair. Journals already held exact model Send identity, source SHA, candidate SHA, original Git head, optional conversation URL and status; malformed replies were kept as raw untrusted bytes. However, successfully parsed proposals were only kept as extracted files, and successfully parsed **repair** outputs could also lose their exact full response. Therefore deleting or even archiving a chat after receiving an answer was unsafe. BSA419 sometimes reopens an original conversation for a one-time repair, BSA428 reconciles uncertain Sends, BSA429 rejects cross-task chat reuse, and BSA432 clears only an exact worker-owned old draft. These all require preserving history.

BSA435 introduces `scripts/bosla_bsa435_conversation_lifecycle.py` as the normal BSA415 loop's existing-task continuation, plus a conservative archive action on the existing single-tab Windows UIA browser.

## Durable lifecycle states

- `ACTIVE`: unresolved original/repair Send, lost exact raw bytes, wrong SHA/source identity, missing quarantine payload, pending independent review, cross-task chat reuse, cross-conversation repair, or any unknown conversation identity. No archive or delete.
- `ARCHIVE_ELIGIBLE`: independently reconciled terminal model and any same-chat repair; both exact original and repaired raw reply bytes preserved with verified SHA; quarantine payload present when needed; external independent-review completion receipt bound to job identity, task ID, original source SHA, candidate SHA and **final repair SHA**; its own review evidence artifact SHA verified. Model claims or local status text are not a review.
- `ARCHIVED`: one-shot archive intent recorded, one verified UIA Archive action completed, exact one-tab project chat and archive-completion UI evidence confirmed. If Archive result is ambiguous, preserve intent and never replay automatically.
- `DELETE_ELIGIBLE`: additionally at least **90 days** since verified archiving and exact URL-bound separate owner approval anchored to the archived receipt SHA. This state is reporting only. **No code path clicks Delete or deletes any remote ChatGPT conversation.** Owner deletion authorization remains false.
- Unknown, foreign or shared-tab conversations never enter the managed set.

Evidence exists only under the private `%LOCALAPPDATA%\Microvid\BoslaBSA415` state directory. The original ChatGPT project is identified by exact hardcoded project URL and each /c/ UUID-like suffix. No ChatGPT API, cookie, credential, private chat search, or browser profile cloning is used. On each initial/terminal/periodic BSA415 worker cycle, BSA435 writes `conversation-lifecycle-index.json` with statuses and reasons. It may attempt Archive only on the current exact conversation, with an independently verified review proof, valid existing-task owner-scoped policy and original one-tab authenticated Chrome identity. It may revisit a completed, independently reviewed project conversation only when the browser is on a genuinely empty, authenticated BOSLA /project draft, using the existing BSA419 guarded source-bound navigation that forbids switching from an unrelated chat, an active response or any nonempty draft. It never scans or modifies other user tabs. If expected accessibility controls or confirmation are absent, the archive intent remains uncertain and the chat is preserved.

The owner-scoped file `docs/bosla_bsa431_existing_task_authorization.json` must contain
`automatedConversationArchiveAfterVerifiedEvidenceAllowed: true` and `automatedConversationDeletionAuthorized: false`. The original BSA431 authorization gate independently checks these precise values. No new scheduled tasks, paid API, Codex, automated code merge or academic HMAC signing.

## Independent review evidence shape

An **external** reviewer (not the authoring model and not BSA415) may create private `independent-review-closed-<jobIdentity>.json` only after completing a real evidence-based review. It must match:
- `status: BSA435_EXTERNAL_INDEPENDENT_REVIEW_CLOSED`
- `jobIdentity`, `originalTaskId`, `modelReplySha256`, `originalSourceSha256`, `frozenCandidateSha256`
- `repairReplySha256` equal to the **terminal** format-repair reply SHA if present; otherwise null/omitted
- `reviewDisposition` equal to `REVIEWED_ACCEPTED` or `REVIEWED_REJECTED`
- `independentReviewerIsOriginalModel: false`, `notScientificAdmission: true`
- `reviewEvidenceArtifactName` of `independent-evidence-*.json`, and `reviewEvidenceSha256` of that exact private artifact.

These fields are necessary but do not by themselves prove honest reviewer independence. They are **not** scientific acceptance, and BSA435 does not create any independent review receipt. Until the trusted external review pipeline supplies independently authenticated receipts, proposals correctly remain ACTIVE and NO actual UI archive occurs. The source-bound 106/429 scientific highwater stays unchanged.

## Verification and long horizon limitations

Adversarial unit tests cover complete preservation of valid proposal and repair bytes, journal and source identity, uncertain Sends, incomplete old responses, missing evidence, forged model review claims, tampered evidence, foreign chat URLs, cross-task conversation collisions, terminal and incomplete original-chat repairs, separate-chat repairs, exact-current-chat UIA safeguards, one Archive click, ambiguous Archive with no replay, retained archives, exact owner-approved deletion eligibility after 90 days but **no remote deletion**, and Windows-specific symlink protection.

Historical BSA4 suite, executable recurrence registry and portable reviewed-change manifest, protected Windows push and PR CI are mandatory before main integration and owner Dell refresh. Real verified Archive in ChatGPT also requires matching exact accessible menu and a completed independent review receipt, which cannot be fabricated. The current UIA menu may differ between sessions; a held Archive is safer than taking a user conversation. No claim of actual ChatGPT archiving without a verified native receipt.
