# BSA449 — Windowless BOSLA controller: code readiness, not live screen certification

**Source authority:** Shared Universal Contract `7auto_cont_dev_prompt_v7.1.md`, Section 24, live authenticated Drive SHA-256 `4236267ea2384271791250de63a6d0ea9ec5d791314e662185486b225cc623f5`. Parent policy adoption PR #294 (BSA448) changes `AGENTS.md` and portable pins. This PR implements its first guarded Windows runner in the actual BSA400 code path.

## Root cause and targeted implementation

The existing Windows scheduled task launches `python.exe -B -u -m scripts.bosla_bsa400_continuation_supervisor --once`, which is a console-subsystem process in the signed-in user's desktop. The BSA400 check runner calls child `sys.executable` via ordinary `subprocess.run` and its GitHub governor starts `git` and `gh` console children without no-console flags. A windowless parent without child protection therefore cannot guarantee a quiet desktop.

Implemented:

1. `app_generator/runtime/bsa449_headless_launch.py`: a fail-closed, non-shell, finite-timeout subprocess helper. On Windows it uses `subprocess.CREATE_NO_WINDOW` plus `STARTUPINFO.STARTF_USESHOWWINDOW` / `SW_HIDE`; off Windows it passes no Windows flags. A `pythonw.exe` parent uses the **same interpreter installation's `python.exe` companion** for captured child output, while suppressing its window; missing companion is a hold.
2. `scripts/bosla_bsa449_windowless_supervisor.py`: a `pythonw.exe`-only module restricted to `--once`, invoking the existing BSA400 controller in-process under file-backed stdout/stderr, bounded rotation, atomic start and completion receipts, source SHA, PID and actual return code. BSA400 science/frontier and owner gates remain unchanged. A genuine review hold remains exit code 3, never a success.
3. The normal BSA400 deterministic check and portable-governor Git/gh invocation now use that no-console helper. `BSA431`'s independent browser dispatcher and any interactive Chrome/UIA behavior are deliberately not reclassified as headless; they need separate verification.
4. Adversarial tests cover missing Windows flags, absent python.exe companion, invalid command/timeout, symlinked log, no subprocess launch on unsupported args, exception logging, adverse exit codes and host-readiness truthfulness. Historical recovery incident `BSA-20261211-449` is appended, not replacing prior incidents.

## Future guarded existing-task migration (not performed)

After exact-head dual hosted CI, required independent core-code review or a separately approved exact-SHA exception, protected main merge, and current owning PC source readback:

- Ensure the actual existing BSA400 Windows task is `Ready`, not `Running`, owner account/session is correct, no BSA400/BSA415 mutation in progress and checkout is clean and identical to reviewed GitHub main. Preserve existing triggers, IgnoreNew/singleflight settings, logon type, permissions and task identity. Never create a second scheduled task.
- For the existing task **only after separate task-action change authorization**, replace the same-environment console action with:
  - Executable: *the pythonw.exe adjacent to the existing task's conda python.exe*, not arbitrary global Python.
  - Arguments: `-B -m scripts.bosla_bsa449_windowless_supervisor --once`.
  - WorkingDirectory: current attested authoritative main checkout.
- Verify exact Task Scheduler readback and one scoped actual run; check BSA449 receipt `%LOCALAPPDATA%\\Microvid\\BoslaBSA449\\last.json`, file-backed log, BSA400 signed-count readback, existing task periodic trigger and safety controls.
- On the actual user-occupied Windows desktop, independently observe **zero console flashes and zero focus changes** across parent, BSA400 checks, Git/gh children and an injected failed subprocess. Test login/mapped Serway PDF access, incomplete credentials, timeout, crash/restart, duplicate start and a legitimate UI-only exception without occupying the user's Chrome. If any actual pop-up occurs, hold and revert safely under approved task-action change rules; no fake certification.
- The existing Task Scheduler action remains unchanged by this PR. Do not run Desktop Commander's interactive terminal on the owner's occupied display to perform these checks. A quiet file/GitHub tool path is required until a separately reviewed silent execution path is available.

## Acceptance and release claims

This PR can prove **code authored**, **CI passed** and, after review, **merged**. It cannot prove an actual Windows GUI was untouched from a Linux/mock test, nor independently admit academic 107/429. The A107 review/HMAC stage remains open and must be tracked separately. Do not infer academic scientific progress from the technical launcher.
