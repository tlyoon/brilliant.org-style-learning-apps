# BOSLA adapter for the portable Universal Development Contract (BSA395)

**Implemented 4 December 2026 on Dell-115, without Codex.**

## Authoritative global source and project-specific authority

- Live shared master: `7auto_cont_dev_prompt_v7.1.md`, Google Drive file ID `17g84vOa3B0GNRgle294BzpR8HQfe48ev`.
- Section 22 explicitly separates globally applicable workflow principles from per-project execution permissions. Sections 0–21 were not replaced. Earlier MicroGen-specific instructions remain scoped to MicroGen.
- This repository's reviewed source pin is `docs/universal_master_source_pin.json`. It records the authoritative Drive file identity, Dell-mounted read path, and SHA-256 from a real Drive metadata/readback, **not** a hypothetical universal Dell restriction.
- Bosla's separate, independently pinned project policy is `docs/BOSLA_UNIVERSAL_DEVELOPMENT_CONTRACT_v8.md` with `docs/bosla_universal_contract_pin.json`. Its explicit code-authoring host is `DELL-115` and Codex is forbidden. Those constraints **do not apply** to other projects.
- The generic, portable byte and policy verifier is `app_generator/runtime/universal_development_scope.py`. It accepts explicit source SHA and project policy; it does not bake Dell into universal scope.
- The Bosla adapter is `scripts/bosla_dell115_session_gate.py`: `preflight()` requires both the pinned original project-specific policy and the shared master at the observed SHA before any normal owner work. The normal Dell development entrypoint `scripts/bosla_dell115_recovery_runner.py` invokes that preflight before the historical controller. The controller's immutable reviewed BSA384 source/repair SHA is deliberately preserved; direct invocation of its legacy module must not be treated as a fully refreshed universal-master bootstrap. A standalone direct-entry adapter is a separate reviewed repair task.
- All prior Bosla scheduled tasks were removed at owner request. Neither this implementation nor Section 22 reinstalls or runs a scheduler.

## Amendment propagation and freshness boundary

On a new authorized session, obtain the latest **live** Drive file/revision via an authenticated read. Compare the live SHA-256 to the project's reviewed source pin. The local Google Drive mount must match that exact digest before mutating source. When the master changes, old pinned local code fails closed; conduct source review, update the pin by a reviewed PR and CI, refresh the authorized owning PC and repeat preflight. This ensures old sessions do not silently inherit altered authority and other PCs cannot claim Bosla authorization. A sync-mounted file alone does not prove that the remote Drive revision is current. Without a live read, report that freshness was unverified; do not claim automatic universal propagation merely because text was edited.

## Verification and rejection conditions

Tests in `tests/test_bsa395_universal_master_scope.py` cover exact source hash, missing/corrupted source, changed/reviewed pin, changed Drive identity, denied Bosla machines, Codex variants, banned scheduler, and a distinct project permitted to use other PCs. Existing BSA394 session preflight tests are preserved. The actual Dell mounted global master was independently checked against a live Google Drive revision at SHA-256 `779782600b6e0ba22aefd50a76d9641d78c8b371d15650b682aa9155d34b0e2c`.

## Safety and state

- GitHub code and original signed Serway receipts are unchanged by this policy addition. No acceptance count is inferred from tests or source previews.
- Required progress remains 86/429 last independently confirmed, with all 90 complete activity gates still open unless later separately signed owner evidence proves otherwise.
- Project-specific development computer remains Dell-115 only; no Codex CLI/API/agents, no cross-PC fallback, no new paid-model send or public deployment.
- A normal GitHub PR can verify implementation on CI runners; that does not authorize Bosla source authoring on another PC.
- The universal source contract is cross-project. Its project-specific examples do not impose Bosla-only permissions or restrictions on MicroGen_AI_Web, Moodle, or other projects.
