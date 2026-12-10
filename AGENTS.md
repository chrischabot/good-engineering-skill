# Working on good-engineering-skill

`skill/` is what users install: `SKILL.md`, the references, the templates and the scanner. Everything else here (tests, `scripts/`, `pyproject.toml`) is development tooling and never ships to a target repository.

## Commands

```sh
uv sync                       # once, installs the dev tools pinned in uv.lock
sh scripts/ready.sh           # the full gate; CI runs the same script
uv run pytest                 # tests only, in random order
UPDATE_GOLDENS=1 uv run pytest tests/integration/test_goldens.py   # after an intended output change
```

## Invariants the tools cannot see

- The scanner must keep running on a bare Python 3.8 with nothing installed. `scripts/lint/stdlib_only.py` enforces the imports; the `scanner-on-python-3-8` CI job enforces the syntax.
- When you change a subcommand, a control or a status, update `skill/SKILL.md`, the README and `skill/templates/state.schema.md` in the same commit. `tests/contract/` fails until you do.
- This repository runs the skill on itself. After a change that pays down debt, run `python3 skill/scripts/scanner.py update-state . --summary "<what changed>"` so the baselines shrink, and refresh `.good-engineering/REPORT.md` if a control's status changed.
