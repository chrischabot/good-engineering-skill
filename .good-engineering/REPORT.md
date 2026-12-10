# Engineering Report: good-engineering-skill

This repository applies its own skill to itself. The posture below was produced by `init`, run on 2026-12-10. The state behind it is in `state.json` next to this file, and `python3 skill/scripts/scanner.py detect .` reproduces it.

## Stack

Python only: the scanner package under `skill/scripts/` and its tests, with no runtime dependencies. Development tools are pinned with uv (`pyproject.toml`, `uv.lock`, `.python-version`). The repository has one surface, a command-line tool, which the scanner classifies as a library.

## Posture

| Pillar | Active / Applicable | Level |
|---|---|---|
| Codebase shape | 4 / 4 | hardened |
| Static analysis | 6 / 6 | hardened |
| Testing | 4 / 5 | enforced |
| Formal methods | 0 / 0 | not applicable |
| Runtime | 2 / 2 | hardened |
| Feedback loop | 4 / 5 | enforced |
| Agent judgment | 2 / 2 | hardened |

Before `init`, the same scan found four pillars absent, and `scanner.py` was a single 1,192-line module, which broke the skill's own 800-line limit. The scanner is now a package of nine modules, the largest 299 lines, layered from the command line down to a static catalog.

## Guardrails and the fault each one caught

Every check runs in `sh scripts/ready.sh`, which CI runs unchanged. Before any check was marked active, a deliberate fault was planted and the check was run to confirm it failed. Each fault was then reverted.

| Check | Command | Planted fault | Result |
|---|---|---|---|
| Formatter | `ruff format --check .` | A badly spaced list literal | Failed: 1 file would be reformatted |
| Linter | `ruff check .` | An unused `import glob` | Failed: F401 |
| Custom rule: stdlib only | `python scripts/lint/stdlib_only.py skill` | `import requests` in the scanner | Failed, with the fix in the message |
| Same rule, newer modules | same | `import tomllib`, which arrived in Python 3.11 | Failed: joined the standard library after 3.8 |
| Strict types | `mypy` (strict) | A function declared to return `str` returning a `Path` | Failed: incompatible return value |
| Import layers | `lint-imports` | The bottom layer importing the CLI | Failed: layers contract broken |
| Dead code | `vulture` | An unused helper function | Failed: unused function |
| Secrets | `gitleaks git` and `gitleaks git --pre-commit` | An AWS-style key added to the README | Failed: 1 leak found |
| State file | `scanner.py check-state .` | Evidence pointing at a deleted file | Failed: references missing path |
| Ratchet: type escapes | `scanner.py diff-state . --strict` | A `# type: ignore` in the scanner | Failed: type escapes rose from 0 to 1 |
| Ratchet: agent prose | same | Two lines added to `AGENTS.md` | Failed: 18 to 20 lines |
| Integration tests | `pytest tests/integration` | pnpm lockfiles reported as npm | Failed |
| Golden tests | `pytest tests/integration/test_goldens.py` | A renamed report heading | Failed against `tests/goldens/` |
| Property tests | `pytest tests/property` | The ratchet taking the larger count instead of the smaller | Failed: the never-raises-a-baseline property |
| Contract tests | `pytest tests/contract` | `SKILL.md` naming a subcommand that does not exist | Failed |
| Python 3.8 job | `unittest` on a bare Python 3.8 | A call to `str.removeprefix`, which 3.8 lacks | Failed |

The secret scan covers commit history and uncommitted changes to tracked files. A secret in a new, untracked file is caught only once it is committed, by the history scan in CI.

## Shrink-only baselines

| Metric | Baseline |
|---|---:|
| Type escapes | 0 |
| Oversized modules | 0 |
| TODO markers | 0 |
| Comment lines | 6 |
| Unsolicited root Markdown | 0 |
| Agent prose lines | 18 |

`diff-state --strict` fails the gate when any of these rises. After paying down debt, run `python3 skill/scripts/scanner.py update-state . --summary "<what changed>"` to lower the baseline.

## Deferred

- **Mutation testing.** The integration tests run the scanner as a subprocess, which mutation tools cannot attribute to mutants. Unlock: give the detectors in-process unit tests, then run mutmut on `goodeng/` and record the score.
- **Evals for the skill's prose.** `SKILL.md` and the references steer agents, and nothing yet measures whether they do. Unlock: an eval suite that runs `init` and `audit` on fixture repositories and grades the `state.json` they produce.

## Not applicable

Codemods, benchmarks, all three formal-methods controls, an app driver, simulation and observability are marked `na`, each with its reason in `state.json`. In short, this is a small single-threaded batch tool that runs from source, so none of those has anything to act on.

## Cadence

Run `maintenance` after any change to the control catalog or the detectors, and at least once a month.
