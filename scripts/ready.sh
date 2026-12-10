#!/usr/bin/env sh
# The one verification gate. CI runs this same script, so local green predicts CI green.
set -eu
cd "$(dirname "$0")/.."

run_step() {
  label="$1"
  shift
  printf '\n==> %s\n' "$label"
  if ! "$@"; then
    printf '\nFAILED: %s\nRerun: %s\n' "$label" "$*" >&2
    exit 1
  fi
}

run_step "Format"                      uv run --frozen ruff format --check .
run_step "Lint"                        uv run --frozen ruff check .
run_step "Custom rule: stdlib only"    uv run --frozen python scripts/lint/stdlib_only.py skill
run_step "Types (mypy strict)"         uv run --frozen mypy
run_step "Import layers"               env PYTHONPATH=skill/scripts uv run --frozen lint-imports
run_step "Dead code"                   uv run --frozen vulture
run_step "Secrets in history"          gitleaks git --no-banner --redact .
run_step "Secrets in working changes"  gitleaks git --pre-commit --no-banner --redact .
run_step "State file"                  uv run --frozen python skill/scripts/scanner.py check-state .
run_step "Ratchets"                    uv run --frozen python skill/scripts/scanner.py diff-state . --strict
run_step "Tests (random order)"        uv run --frozen pytest

printf '\nAll checks passed.\n'
