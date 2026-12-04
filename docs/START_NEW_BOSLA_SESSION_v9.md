# Start a new Bosla development session — portable contract v9

This is a durable handoff recipe, **not an automatically executed ChatGPT browser startup**.

1. Open the current GitHub repository `tlyoon/brilliant.org-style-learning-apps`, verify protected `main`, and read root `AGENTS.md`, `docs/BOSLA_PORTABLE_DEVELOPMENT_CONTRACT_v9.md`, `docs/bosla_portable_contract_pin_v9.json`, the continuation checkpoint, failure ledger and recurrence registry.
2. Retrieve the latest authenticated Google Drive universal master (file ID `17g84vOa3B0GNRgle294BzpR8HQfe48ev`). Note its real live SHA-256 and revision. Do not trust a cached local copy without comparing it to live metadata.
3. On any authorized PC with the clean local Bosla checkout, run the portable bootstrap (no fixed host name). The file path must point to the freshly verified Drive document:

```powershell
python -m scripts.bosla_portable_development_governor bootstrap --master "PATH_TO_LIVE_7auto_cont_dev_prompt_v7.1.md" --live-sha "SHA256_FROM_AUTHENTICATED_DRIVE" --live-revision "LIVE_DRIVE_REVISION" --tool chatgpt-web
```

4. Open the generated `~/BoslaDevelopment/portable-session-state/START_NEW_BOSLA_CHAT.md` (or the path returned by the bootstrap) and its adjacent `session.json`. They record the current main/working SHA, all PRs and their dispositions, source/contract hashes, and the next *eligible* task. Verify scientific progress against original signed receipts; a prior 86/429 report is not a new acceptance.
5. If a reviewed code PR has the exact protected-main base/head and both hosted CI runs succeeded, use the guarded integrator to reconcile/merge it to `main`, then verify current main and refresh your owning PC. Never merge draft/unreviewed/conflicted PRs blindly.
6. For a blocker, query `python -m scripts.bosla_portable_development_governor lookup-repair --signature "EXACT_CLASS_OR_INCIDENT_ID"` before writing new code; execute only the reviewed handler with its preconditions. Every newly developed fix must include a versioned `docs/code_pr_manifests/*.json`, actual reproduction and adverse test plus a new linked registry entry.
7. Begin the next authorized source-development task in the new ChatGPT session. **This handoff cannot launch a ChatGPT UI session by itself.**

The universal contract is independent of PC names. Bosla's existing no-Codex and stopped-scheduler orders are retained; no paid API or public course material publication is authorized by this handoff.
