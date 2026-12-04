# Project configuration boundary

Start with `docs/PDF_TO_APP_QUICKSTART.md` for the current operating workflow. This file is the field/reference guide for project configuration. Documentation is versioned with code; see `docs/DOCUMENTATION_MAINTENANCE.md`.

## Tracked authority

`config/configure_project.toml` is the normal tracked authority for non-secret values that vary by project.

## Single Source Root

`placeholders.sourcepath` is the **one authoritative project-level source-root placeholder** for Stage 0 and every later blueprint stage. For the present project it is:

```toml
[placeholders]
sourcepath = "https://drive.google.com/drive/folders/1xiYsp3pe3bcWV9W_ikarnjo_i_EsAPaA"
```

This Google Drive folder is the source universe for Chapters 8 through 14. `pdf_subchapter_path`, `target_filename`, CLI target arguments, and future chapter/topic selectors select material **beneath** `sourcepath`; they are not alternative source roots. `target_file` is a derived locator template and must continue to derive from `{sourcepath}`.

Do not add another project-level source-root placeholder for Stage 1 or later stages. When recycling the repository for another course/source tree, change `placeholders.sourcepath` through the project configurator and keep downstream stages rooted in that value.

Public deployment metadata is tracked separately in `config/deployments.json`. It records public routes and URLs; it is not a workstation configuration file and contains no credentials. Query it with `python -m app_generator deployments`. See `docs/DEPLOYMENTS.md`.

Project-owned Gemini text is tracked in:

- `gem_description.txt` → Gem Description;
- `gem_instructions.md` → Gem Instructions.

The Gem display name is deliberately **not** part of the configuration contract. The configured Gemini account plus Gem URL/edit URL identify the Gem. Before live generation, the generator reconciles Description and Instructions and verifies persistence without renaming the Gem.


## Stage-0 textbook domain binding

The `[domain]` table controls the pre-generation subject-domain gate:

```toml
[domain]
domain_id = "auto"
domain_sample_count = 3
domain_min_confidence = 0.85
```

`auto` is the normal mode. Stage 0 inventories the **entire** configured Source Root before applying a chapter/subchapter selector, fingerprints every discovered topic corpus, samples representative subchapters across the textbook, and asks the configured Gemini API model for a strict subject/academic-level classification against the active profiles in `domains/registry.json`. It then checks whole-textbook confidence and per-sample consistency.

A successful binding is cached outside Git at `${STATE_ROOT}/domain-binding.json` and includes the Source-Root fingerprint plus the domain-profile version. Any change to a primary/supplementary topic PDF changes the inventory fingerprint; a profile-version change also invalidates the binding. `DOMAIN_PROFILE_REQUIRED` means the textbook is confidently outside the installed profile set. `DOMAIN_DISCOVERY_FAILED` means the evidence is ambiguous/inconsistent/below threshold. Both stop generation before a Drive lease is claimed.

Set `domain_id` to a registered active ID, or pass `--domain-id`, only as a deliberate manual override. An explicit override still creates a fingerprint/version binding but bypasses classification. Auto workers never create or activate new domain profiles.

## Important project-dependent values

Review these when creating/recycling a project:

- `project.project_name`;
- `placeholders.sourcepath` — the single Source Root;
- `placeholders.pdf_subchapter_path` — a selector beneath the Source Root;
- `placeholders.target_filename` and derived `target_file`;
- `google.oauth_login` — Google Drive/Cloud OAuth and managed-coordinator administrator identity;
- `gemini.login_name` — Gemini browser Google account;
- `gemini.gem_url` and `gemini.gem_edit_url`;
- source/provenance metadata;
- `domain.domain_id`, representative sample count, and minimum classification confidence;
- automation selection/coordinator policy;
- Git publication/PR/merge policy;
- model preference policy.

## Project-derived tokens

Do not replace `${PROJECT_SLUG}`, `${PROJECT_ENV_PREFIX}`, `${REPO_ROOT}`, or `${STATE_ROOT}` with copied machine-specific values. On Windows `${STATE_ROOT}` resolves to `%LOCALAPPDATA%\<project_name>` and is reused for workstation settings, OAuth client/token paths, Chrome profile, and run state.

## OAuth client and token policy

The configured OAuth paths resolve under `%LOCALAPPDATA%\<project_name>\credentials\`. The Google Cloud Desktop OAuth client JSON contents may be securely copied into multiple trusted project/PC directories if they intentionally use the same Google OAuth client. Each project/PC should normally maintain its own generated Drive OAuth token. Credentials and tokens never belong in tracked TOML or Git.

## Machine-local rendered configuration

`sync-workstation.cmd` renders the tracked project authority into an ignored local TOML in the repository root. The synchronizer prints the exact filename it installed. Direct `app_generator` commands must pass `--config <printed-file>` when that filename differs from the CLI default.

### Workstation-only Gemini override

The generated local TOML contains:

```toml
[local_gemini]
login_name = ""
gem_url = ""
gem_edit_url = ""
```

Blank values inherit the tracked `[gemini]` defaults. To use a different Google account and a different Gem on one workstation, edit only these values in the generated local TOML. When changing the Gem itself, set `gem_url` and `gem_edit_url` together; a lone URL override is rejected so generation and editing cannot target different Gems. The synchronizer preserves this table across later full or `--quick` syncs.

For example:

```toml
[local_gemini]
login_name = "another.account@gmail.com"
gem_url = "https://gemini.google.com/gem/OTHER_GEM_ID"
gem_edit_url = "https://gemini.google.com/gems/edit/OTHER_EDIT_ID"
```

This does **not** change `google.oauth_login`. For the current project, both tracked defaults remain `tlyoon@gmail.com`, so an untouched local configuration behaves exactly as before.

Legacy configs with `loginname` still use that account for both services by default. Local Gemini overrides are applied after this shared-account fallback, so they do not silently change OAuth identity.

## Selection modes

Current values are `specific`, `auto`, and `distributed`.

- `specific` selects one explicit subchapter beneath the Source Root;
- `auto` continuously claims/recover/publishes jobs from the inventory beneath the Source Root;
- `auto` plus explicit `--pdf-subchapter-path <chapter.section>` becomes targeted auto;
- `distributed` provides coordinated one-job selection for advanced/external orchestration.

The tracked `placeholders.pdf_subchapter_path` is a default selector and does not redefine or replace `placeholders.sourcepath`. Auto targeting is activated only when the operator explicitly supplies `--pdf-subchapter-path` on an auto command.

`auto` and `distributed` require Google Drive discovery and `git_publish=true`.

## Managed versus external coordinator

When the coordinator URL is empty:

```toml
[automation]
coordinator_url = ""
```

the project uses repository-managed coordinator infrastructure. An explicit valid Google Apps Script URL remains backward-compatible external coordinator mode. Coordinator configuration is independent of the Source Root and must not introduce another content root.

## Git policy

For controlled specific-mode testing, a project may use `git_publish=false` and `git_auto_merge=false`. Continuous `auto`/`distributed` operation requires `git_publish=true` so globally completed jobs have durable shared artifacts. Auto-merge is a separate policy choice; publication eligibility is determined by automated validation and configured deployment controls.

## Public deployment and watchdog policy

Generic package defaults keep `public_deploy = false`. This repository enables it in both tracked project TOMLs and configures the shared Pages repository, base URL, deterministic PR prefix, and automatic merge. A section route is always `section-{section_slug}/`; validated content may be published automatically.

`stall_check_seconds`, `stall_after_seconds`, `stall_max_consecutive_checks`, and `stall_terminate_grace_seconds` configure continuous-auto child supervision. The project defaults are 600, 600, 3, and 20 respectively. Heartbeats do not count as generation progress; parsed Drive checkpoints survive supervision termination.

## Stage-0 application contracts

The current Stage-0 baseline retains these contracts while establishing the single-root invariant:

- one configured Google Drive Source Root;
- one selected topic corpus per generated package, with `source.pdf` as the primary PDF and sibling PDFs as supplementary sources;
- selectors resolve beneath the Source Root;
- textbook-level domain discovery/binding runs over the complete Source Root before a Drive job is claimed;
- a source/profile mismatch invalidates the cached binding and forces reclassification;
- unsupported or ambiguous domains fail closed rather than inheriting the default physics profile;
- supported interaction modes;
- deterministic validation/provenance rules;
- current activity/type/difficulty distribution;
- current English/Malay/Simplified-Chinese contract;
- calculator-free conceptual policy;
- credentials/PDFs/run state outside Git;
- generated work may be published after automated validation and configured deployment checks succeed; manual review is optional.

The current Stage-0/1A implementation discovers sibling PDFs beneath the selected subchapter and records their primary/supplementary provenance. All stages reuse the same `sourcepath` rather than introducing another root.

## Compatibility file

`config/project.toml` remains only for compatibility with older tooling/tests during the current migration. It is not a second project configuration authority. Normal workstation operation enters through `sync-workstation.cmd`, which selects `config/configure_project.toml`.

## Bosla Dell-115-only host authority (BSA394, 4 December 2026)

For the existing Bosla physics development project the tracked
native_gemini_review_host in configure_project.toml is now Dell-115.
The former Yoga6 host authorization was explicitly revoked; do not
route Bosla generation, reviewer requests, code development or academic
verification to Yoga6, HP, Zenbook, or other PCs. No Codex execution is
authorized from Dell-115. Changing the host field is a restriction on
where a separately authorized operation may run, not an authorization
to make any new paid Gemini request. Explicit source SHA, consent,
provider no-replay and publication gates remain in force.

Every manually initiated Dell-115 development operation must first run
python -B -m scripts.bosla_dell115_session_gate --preflight from the
canonical local BoslaDevelopment/repo checkout. This checks the SHA-pinned
docs/BOSLA_UNIVERSAL_DEVELOPMENT_CONTRACT_v8.md, old source/evidence
continuity, project host and Git branch. The previous Bosla Windows Task
Scheduler job was removed; its installer refuses to revive it while
the user stop marker exists. Do not reinstall it without new approval.
