#!/usr/bin/env sh
set -eu

# Unified local & CI verification gate.
# Mirror this exact sequence in CI so local green predicts CI green.

BASE_REF="${BASE_REF:-origin/main}"
MODE="${1:-all}"

run_step() {
  label="$1"
  shift
  printf "\n==> %s\n" "$label"
  if ! "$@"; then
    printf "\nFAILED: %s\n" "$label" >&2
    printf "Rerun command: %s\n" "$*" >&2
    exit 1
  fi
}

# Replace placeholder commands below with this project's native toolchain commands.
# Remove steps that are marked not-applicable in .good-engineering/state.json.

run_step "Format check"          echo "REPLACE: formatter --check"
run_step "Lint & custom rules"   echo "REPLACE: linter check"
run_step "Type check"            echo "REPLACE: typechecker"
run_step "Import boundaries"     echo "REPLACE: boundary analyzer"
run_step "Dead code & ratchets"  echo "REPLACE: dead-code and ratchet checks"
run_step "Secret & doc checks"   echo "REPLACE: secret scan and doc-ref check"

if [ "$MODE" = "--affected" ]; then
  run_step "Affected tests"      echo "REPLACE: affected test runner against $BASE_REF"
else
  run_step "Full test suite"     echo "REPLACE: full test runner (randomized order)"
fi

printf "\nAll verification checks passed.\n"
