# Feature Map

What the skill's scanner does, how a user or agent reaches each capability, and which test proves it. The scanner is itself a command-line tool, so the integration tests drive it directly as a subprocess, and the goldens in `tests/goldens/` hold its captured output.

| ID | Name | How it is reached | What proves it works |
|---|---|---|---|
| `scan.detect` | Posture scan | `python3 skill/scripts/scanner.py detect <repo> [--format json] [--raw]` | `tests/integration/test_cli.py` (TypeScript, Python, Go and Rust fixtures) and `tests/goldens/detect-web.md` |
| `scan.overlay` | Scan merged with recorded statuses | `detect` on a repo that has `.good-engineering/state.json` | Running `detect .` on this repository shows its `na` and `deferred` controls with reasons |
| `state.init` | Create state and baselines | `scanner.py init-state <repo> [--force]` | `test_init_diff_ratchet_and_update_lifecycle` |
| `state.diff` | Drift and ratchet report | `scanner.py diff-state <repo> [--strict] [--format json]` | `tests/goldens/diff-regression.md`; `--strict` exits 1 on any regression |
| `state.check` | Validate the state file | `scanner.py check-state <repo>` | `test_check_state_catches_missing_path_evidence` |
| `state.set-control` | Record a verified, deferred or not-applicable control | `scanner.py set-control <repo> --id <id> --status <status> --evidence <ev> --reason <why>` | Lifecycle test rejects `deferred` without a reason |
| `state.update` | Shrink baselines after debt is paid | `scanner.py update-state <repo> --summary <text> [--allow-regression]` | Lifecycle test and `test_ratchet_never_raises_a_baseline_without_permission` |

Add a row when a subcommand or flag ships, and delete it when one is removed.
