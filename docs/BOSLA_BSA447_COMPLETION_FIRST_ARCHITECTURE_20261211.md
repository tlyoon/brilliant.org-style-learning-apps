# BSA447 — Completion-first BOSLA controller architecture (v1)

**11 December 2026. Source-bound design and partial executable implementation; NOT a live academic signer.** This document supersedes the idea that BSA446 review-first *pausing* alone solves the stall. It does not.

## 1. Verified root cause and actual baseline

- The original Serway §9.1 PDF SHA256 is `cdbea066436ace273b94aedc2eb1b22f94d0fd5b0b3f810d6bfc27469a5e7b50`; the frozen V20 multilingual candidate SHA256 is `454715ec1a3e23ce19099d4f1ed56babb1de3c8561473b9072c6e01ffbae9c38`. Reopened and inspected the real three-page instructor PDF (original printed pp.211–213). Relevant page 212 directly supports p=mv as a vector along v, scalar mass, scalar kinetic energy, and cancellation for **equal masses** with equal opposing speeds.
- BSA400's actual original academic signer reports **106/429**, with 323 remaining. Its controller repeats the old BSA413 "no creative worker" message while authentic BSA415 Python PID 4952 exists; 328+ no-gain cycles. This is stale diagnosis, not lack of an author process.
- On Dell, 91 source-hash-bound original model proposals were pending science review, 57 format-quarantined, 1 oversize hold, 1 aged uncertain repair, 1 cross-task chat collision; one new ambiguous Send must never be replayed. All other attempts are unadmitted.
- BSA421 did actually admit A106 through source/PDF rereview and a separate owner-private signed receipt with independent readback. BSA425 already provides an **acyclic reviewed verifier extension catalog** after historical stage 106. BSA275's generic *batch* admission is limited to an old MCQ proof family and signed-V36 first-partition assumptions; it is not a universal 323-task signer.
- BSA446 PR #293 at base `edc15e44...` passed exact-head CI but **remains unmerged**. Its review inventory is useful, but simply preventing new requests without an actual reviewer creates an additional deadlock. The existing BSA445 low-risk machine-CI integration authorization explicitly excludes modifying the protected BSA400 controller, and never authorizes science HMAC admission.

## 2. Objective (the only accepted meaning of progress)

Consecutive independently verified signed academic frontiers: **106 → 107 → 108 → 109**, each containing an authenticated original source/candidate and a unique canonical 429-task ID. A GitHub merge, a launched process, a model response, an unadmitted source proof, or a passing regression test is *never* an academic admission. Require success on the existing scheduled Dell-115 task without new scheduled tasks, unsafe user Chrome takeover, paid API, Codex or coursework publication.

## 3. New trust-separated pipeline

1. **Source and canonical queue:** re-open actual original instructor PDF, frozen V20 candidate and separately HMAC-signed current academic frontier. Verify byte hashes and canonical signed exclusions; task ID is independent of maintenance code SHA. Current Git SHA is *only* proof-code provenance. The V20 candidate remains immutable even when an error is discovered; source-deficient tasks are quarantined with explicit reasons, not silently changed.
2. **Deterministic source-proof engine:** select a finite Git-reviewed source-semantic rule by exact academic task ID, kind, surface SHA and source/candidate hashes. Use existing approved proof-family code when applicable; do NOT use raw BSA415 model files. Derive exact rational/mathematical witnesses and EN/MS/ZH meaning alignment directly from the PDF and frozen source. Record `PROOF_READY_UNADMITTED`, evidence SHA and negative tests. One source rule may be generalizable to many tasks *only after* separate controlled provenance and adversarial demonstration for that family. No dynamic import selected by model text.
3. **Genuine independent source reviewer:** a second review path, independent from the proof producer, reopens PDF and candidate, checks the original passage, true counterexamples, task meaning and trilingual alignment. Its attestation is bound to source/candidate/task/proof SHA, reviewer identity and algorithm/version. A source-proof module **cannot certify itself independent**. No reviewer available means `INDEPENDENT_REVIEW_CAPABILITY_UNAVAILABLE`, not "review passed" or "try new browser response."
4. **Protected code review:** exact-head trusted GitHub push and PR CI, recurrence manifest, historical/fault-injection suite, protected review rules. Core scripts need authorized independent reviewers (current policy: two) or a separate **explicit exact-commit owner exception**, not an unbounded self-approval. Machine-only BSA445 route applies solely to approved low-risk new validation/test changes.
5. **Explicit academic admission authority:** a separately authorized signer checks all immutable external attestations, the HMAC predecessor and original-V36 signed evidence. The signer is not the proposer and cannot be invoked by a review-pending status, an environment variable or this planner's advisory fields. Its credentials must never enter ChatGPT, BSA415 or GitHub. No automatic academic signing is permitted until a precisely authorized scope exists.
6. **Crash-safe sign-once transaction:** journal immutable `PREPARED` under a source/candidate/task/prior-count stable idempotency key; source recheck; independently re-review exact code and proof; one owner-private signed receipt; independently reopen and compare new cumulative signed task IDs; atomically checkpoint `COMMITTED_AND_REVERIFIED`. On crash, reconcile the existing receipt, never duplicate/sign a different task; failure is a precise HOLD, not another model Send. BSA425 catalog extension has one contiguous count per accepted task and no circular self-hash.
7. **Automatic next selection:** only after independent signed readback of 107, rederive the 429-task queue, exclude all 107 authentic IDs, select the next eligible proof-family task (108) and repeat. Browser generation is last resort only if no reviewed source proof family exists *and* bounded access is explicitly authorized. Never let a previously ambiguous browser Send be resent because maintenance Git head changed.

## 4. Normal-path controller state machine

```text
SOURCE+HMAC_VERIFIED
    -> CANONICAL_UNSIGNED_TASK_SELECTED
    -> SOURCE_PROOF_READY_UNADMITTED [deterministic, no model Send]
    -> INDEPENDENT_SCIENCE_REVIEWED [distinct trusted reviewer]
    -> EXACT_HEAD_CODE_APPROVED [protected Git gate]
    -> ACADEMIC_ADMISSION_AUTHORIZED [task-scoped owner authorization]
    -> SIGN_ONCE_INTENT -> PRIVATE_RECEIPT_WRITTEN
    -> INDEPENDENT_READBACK_PASSED
    -> COUNT_ADVANCED, SELECT_NEXT -> loop for 108/109
```

Every state is derived from a **separately validated receipt**. The controller writes only non-privileged statuses; no untrusted JSON boolean, model output, synthetic CI or local planning object can advance the academic count. Stage failures must preserve immutable historical receipts and exact source identity. If a reviewer, signing authority or protected reviewer is missing, do not create new proposals merely to keep the system busy.

## 5. Bounded liveness and recurrence circuit breaker

- The existing 15-minute Dell scheduler drives a single durable serialized `completionScope` and never creates more tasks or schedules. Preserve Chrome PID/HWND and BSA415 once-only journals; do not kill a current worker or erase an uncertain user/model draft.
- Prioritize *review consumers* and *existing original-source proof rules*, **not raw proposal generation**. A verified review backlog blocks NEW model Sends only while there is a usable independent review path. If reviewer unavailable, transition immediately to `INDEPENDENT_REVIEW_CAPABILITY_UNAVAILABLE` and report exactly the missing authorization/capability. Do not classify this as proof-author absence.
- At **three consecutive unchanged signed counts**, mark explicit `NO_GAIN_ESCALATION`; stop source-free polling and repeated model dispatch. Continue safe source/readback checks and genuinely different proof-family tasks only. Reset no-gain only on an independently reverified signed count increase, never on GitHub merges or code tests.
- Use two distinct concepts: (a) `modelSendIdentity` preserving original Send code head and conversation, and (b) `academicCompletionScope=SHA256(source,candidate,canonicalTaskId,priorSignedCount)` unchanged by maintenance merges. No A→B→A replay from a changing Git SHA; one active scope, one reviewer claim, one signer transaction at a time.
- Each unresolved task has finite work item state: `SOURCE_PROOF_NEEDED`, `INDEPENDENT_REVIEW_NEEDED`, `CODE_REVIEW_NEEDED`, `ADMISSION_AUTHORIZATION_NEEDED`, `SIGN_READBACK_NEEDED`, `SOURCE_QUARANTINE` or `TECHNICAL_QUARANTINE`. These are not all the same "worker absent" blocker.

## 6. Executable BSA447 components built in isolation

- `app_generator/validation/bsa447_a107_original_source_prompt.py`: **actually ran on the original PDF** and canonical frozen candidate. Proved unsigned task `66847a8e...` (`COMPLETE_SCIENTIFIC_MEANING`, first interactive prompt), original printed p.212, p=mv, trilingual classification roles, exact rational rotation/reversal, scalar kinetic energy and unequal-mass negative example. Returned `BSA447_A107_SOURCE_SEMANTICS_PROVED_UNADMITTED` and evidence SHA `8ffce762c7cf333234e3ffc5ae0d47c6fbbb8249dc169bf955bf6a987bd66b53`. This is **not** an independent science reviewer or HMAC signer.
- `app_generator/validation/bsa447_reviewed_source_rule_registry.py`: finite statically imported proof rules for the A107 prompt, prior BSA427 hint0, and the independently source-proved classification feedback task (canonical `943ab769...`), with exact queue/task/surface checks. Early rule registry tamper and duplicate detection precede source execution; no untrusted model plugin.
- `app_generator/validation/bsa447_completion_first_decision.py`: side-effect-free completion decision, precise missing stage, stable non-Git-head scope, explicit no-gain escalation, no direct sign/merge/send capabilities. Advisory flags do NOT stand in for verified authorized external receipts.
- Adversarial `tests/test_bsa447_*.py`: English, Malay, Chinese swaps, missing original PDF, wrong mass/vector assumptions, incorrect task relabel, stale readback, attempted self-sign, invalid registry, unsigned frontier jump, incorrect code approval, unclear authority.
- BSA446's review inventory must become a source of work **for** this proof/review consumer, not an indefinite pause; the next integration changes must wire the registered engine and trusted reviewer/admission adapters through the existing BSA400 normal entrypoint.

### Real Dell three-rule source exercise (no academic signing)

Using a separately reopened real original Serway source, frozen V20 and signed academic 106/429 BSA411 queue, the finite registry emitted three genuinely source-derived **unadmitted** results. To exercise the second and third rule, the already-proved items were filtered only in an IN-MEMORY, read-only simulated selection queue; the signed predecessor remained 106 and **zero owner-private receipts were changed**.

| Original canonical task ID | Frozen surface | Source verifier result | Scientific admission |
|---|---|---|---|
| `66847a8e6236deb38f974aa73bef327868559e39affa63daac770053478de881` | Classification prompt | `BSA447_A107_SOURCE_SEMANTICS_PROVED_UNADMITTED`, evidence SHA `8ffce762...` | No |
| `a317b274ca9c1e5ce04b4d011421228ab50abe9ebfb5f04dde7fcfe8b40c9636` | Classification hint 0 | `BSA427_ORIGINAL_SERWAY_HINT0_COMPLETE_SCIENCE_PROVED_UNADMITTED` | No |
| `943ab7694666feba881980a9565d4bb09f46a89eab9f7747f9122db6748f9675` | Classification feedback | `BSA447_CLASSIFICATION_FEEDBACK_SOURCE_PROVED_UNADMITTED`, evidence SHA `cda5e1f6...` | No |

This demonstrates **three useful real source proofs can be produced without further ChatGPT calls**, not that the scheduler has signed 107–109. Their order of eventual academic admission remains governed by the independently signed 429-task frontier, not by this simulated selection exercise.

## 7. Mandatory security and fault injection

Fail closed on source/candidate hash drift; unsigned 106 predecessor; stale or duplicated canonical IDs; reviewer=proposer; missing reviewer identity/approval; raw model source pretending to be reviewed code; missing independent PDF/passage; false equal-opposite-speed/unequal-mass cancellation; missing/truncated or misrendered CJK; altered trilingual clauses; corruption/symlink in evidence; source change mid-review; old-head/new-head Send collision; one-time uncertain model Send; active Chrome generations/drafts; oversized model repairs; worker crash between write and commit; authenticated master lease expiry; CI push/PR head mismatch; code review changed after approval; broken source catalog; duplicate HMAC signing; signed 107 count without matching new canonical task and independent readback. Assert **zero** false science admissions and **zero** duplicate Sends.

## 8. Governance and actual remaining barrier

We can build and validate original-PDF proof code without a new model request; demonstrated by BSA447. We **cannot** honestly claim 107 until a genuinely separate source reviewer and task-scoped HMAC admission act under an accepted authorization. The original one-owner GitHub setup also blocks independent protected core review under the current policy unless a scoped exact-SHA exception is explicitly approved. This request authorizes careful work on the design and candidate implementation; it is not interpreted as permission to forge scientific review, bypass a protected policy or expose signer credentials.

The approved deployment sequence is: full source-free CI + historical/local real-PDF tests → protected code review / exact-SHA owner exception → guarded idle live Dell deployment (no worker takeover) → genuine independent A107 review → authorized sign-once with private readback → **107/429** → normal scheduler completes **108/429 and 109/429** using registered rules, without manual task nudges. If that fails, report the first missing exact gate—not "technical PR merged = structural issue solved."

## 9. Acceptance criteria and dashboard

| Metric | Requirement |
|---|---|
| Original science acceptance | Count 106→107→108→109, all different valid canonical IDs |
| Independent scientific reviewer | Separate trusted source-reading implementation/identity; original PDF + three locales + negative cases |
| Candidate and source | Original SHA256 unchanged; immutable past receipts |
| Academic HMAC | Only authorized sign-once, no self-signing, independent readback |
| Source-proof throughput | Process existing backlog before generating new code; no repeated source-free ticks |
| No-gain monitor | At 3 unchanged signed receipts, surface one precise blocker and change strategy |
| Browser safety | Zero double Sends, zero shared-user Chrome takeover or draft loss |
| Protected GitHub | Exact-head push+PR CI and authorized core review before live switch |
| Recurrence | Historical BSA413–446 fault tests and A106 acceptance regressions pass |
| Long-horizon autonomy | Existing scheduled task repeats verified transitions, no new scheduler |

**Decision:** make BSA447's proof/review/admission consumer the true next core deliverable. BSA446 is a supporting triage gate, not an adequate permanent fix by itself.
