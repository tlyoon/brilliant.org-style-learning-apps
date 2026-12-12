# BSA454 — independently authenticated academic continuation chain (candidate)

## Authentic history and actual defect

BSA421 first accepted science task 106 using original instructor source/candidate rederivation and private *checksummed* JSON receipts. The writer `_v6_checkpoint` and reader `_read_signed` use public SHA256; they do not verify a secret HMAC or independent reviewer identity. Preserve historical 106 task IDs and receipts without rewriting or retroactively claiming HMAC.

BSA450/451 added genuine original source and A107 proof rechecks, but their three separately signed actor prerequisite has no established owner-provisioned provider. BSA454 reduces the **academic** trust graph to two separable real external identities: a source-reviewer signature and an owner academic signature bound to that review, immutable original source/frozen candidate, task, exact source-proof hash, source passage, predecessor cumulative ID set, previous receipt, and separately verified exact-head CI. Different actual public keys are required; no model self-signing or public checksum promotion.

## Proposed pure verifier

`app_generator/runtime/v3_authenticated_science_chain_academic_admission.py` verifies external Ed25519 signed receipts and contiguous accepted counts across all 429 fixed canonical task IDs. It binds legacy 106 as historical checksum-only predecessor; actual first signed 107 owner statement authenticates that exact list and original source identity. Each subsequent 108+ receipt chains to prior signed receipt. Avoid a unique Python class/registry entry for every additional academic task.

`tests/test_bsa454_authenticated_science_chain.py` runs 16 adversarial tests with freshly generated **ephemeral fixture private keys, NEVER production identities**, demonstrating valid mock 107→108, forged/missing signatures, duplicate tasks, stale CI head, changed source/candidate, fake 429 roster, self-review, reviewer/owner shared key and no-publication. Actual Dell-115 focused Windows test 16/16 passed on branch head f7edcb5 before this manifest change.

## Mandatory separate real-world stages

1. Independent original-PDF scientific reviewer (not the code-proposal author) must actually open the PDF/frozen EN/MS/ZH material and authorize the exact proof; it must hold a verified external private key unknown to the code worker.
2. Independently trusted academic owner signer, with owner private key outside Git/ChatGPT/code generation, must authorize source/task/prior-count, sign once atomically after reviewer evidence, current protected code approval and real exact-head CI. Any requirement to use HMAC rather than an equivalent real detached signature needs separate contract approval.
3. Protected code reviewer or genuine exact-commit owner exception must approve **core runtime** changes; existing BSA445 validation-only owner delegated route does NOT allow this core module to auto-merge.
4. Owner-private crash-safe sign-once writer, independent authenticated post-sign readback, BSA425 transition and normal BSA400 selector must be separately implemented and tested. Do not create or change a scheduler, alter the running controller, replay ambiguous model Sends, use Codex/paid APIs, impersonate reviewer, or publish coursework.

This PR implements only the proof-checking half; it does not provide actual external reviewer/owner credentials, sign real science, admit 107, nor deploy a production signing chain. It must remain DRAFT while core authorization is absent. Actual accepted count remains 106/429. The BSA453 recurrence remains ACTIVE until protected code integration, genuine signatures and normal-path 107→108 readback.
