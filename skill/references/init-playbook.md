# Init Mode Playbook

Use this playbook when setting up engineering standards on a repository for the first time (no `.good-engineering/state.json` exists, or the user explicitly asked to initialize / re-initialize).

## Phase 1: Detect (Deterministic Scan)

1. Run the deterministic scanner first—never guess the stack or counts by hand:
   ```sh
   python3 <skill-dir>/scripts/scanner.py detect <repo> --format md
   python3 <skill-dir>/scripts/scanner.py detect <repo> --format json
   ```
2. Read the repository's existing build/config/CI files, root `README.md`, and any existing `AGENTS.md` / `CLAUDE.md` / rule files to understand:
   - Exact existing commands (`test`, `lint`, `build`, `dev`, `ci`).
   - Architecture and runtime splits (monorepo packages, client/server, main/renderer, domain/infra).
   - Existing conventions and pain points (check recent `git log -n 30 --oneline` and any recent reverts or repeated fix commits).
3. Check `.good-engineering/state.json`: if it already exists, stop and switch to `references/maintenance-playbook.md` unless the user explicitly requested a clean re-initialization.

## Phase 2: Analyze & Classify Every Control

Using `references/ecosystem-matrix.md` and the three pillar guides, classify every control in the 32-control catalog into one of five buckets:

- **`active`**: Already installed, verified working, and enforced.
- **`adopt-now`**: Missing and high leverage for this repo's stack and surface; implement in this init run.
- **`ratchet`**: Enforce immediately for new code while recording existing legacy violations in a shrink-only baseline.
- **`deferred`**: Valuable later, but prerequisites are not yet met (for example, outer-loop automation before the inner loop is solid, or mutation testing before integration tests exist). Always record a concrete unlock condition.
- **`na`**: Genuinely inapplicable to this repo's surface or complexity (for example, TLA+ on a static site, or canary deploys on a pure utility library). Always record why.

## Phase 3: Present the Setup Plan (Before Sweeping Edits)

Unless the user already gave explicit carte blanche to apply everything immediately, present a concise, scannable Setup Plan organized in strict dependency order:

- **Wave 1 — Foundations (Pillars 1, 2, 6):**
  - Hermetic toolchain pins & frozen lockfile enforcement
  - Strict compiler/typecheck flags + type-escape ratchet (if legacy)
  - Formatter + linter + starter custom lint rules with actionable remediation messages
  - Import-boundary / dependency-graph enforcement + dead-code detection
  - Structural & security guards (module-size ratchet, secret scan, comment/markdown policy, doc-ref check)
  - Single unified local `ready` command + mirrored CI workflow
- **Wave 2 — Verification & Testing (Pillars 3, 5):**
  - Fast affected/incremental test loop + anti-flake options (`--randomize` / `--repeat`)
  - Behavior-first integration/E2E tests, snapshots, contract coverage, and targeted property/fuzz tests for core logic
  - User-facing **Feature Map** + reusable **Driver CLI** for runnable applications (Web/Desktop/Mobile/API/CLI)
  - Targeted mutation testing and performance benchmark baseline (when inner loop is ready)
- **Wave 3 — Advanced & Judgment (Pillars 4, 5, 7):**
  - Surgical formal specs (TLA+/Quint/Lean/Kani/Z3) or user-facing statecharts ONLY where high-risk concurrent/stateful/algorithmic cores exist
  - Deterministic simulation hooks (injectable clock/RNG) for async/distributed systems
  - Observability, error tracking, and feature-flag hooks for deployed services
  - Concise, non-duplicative `AGENTS.md` (and eval harness if the repo has AI prompts or rich rules)

Ask one short confirmation question only if major scope trade-offs exist (for example, choosing between installing a new tool vs keeping an existing one, or deciding whether to include Wave 2/3 in the same pass). Otherwise execute the clearly scoped plan.

## Phase 4: Execute Safely in Waves

Follow these non-negotiable engineering standards while setting up the repo:

1. **Native tools first:** Extend existing linters/runners before introducing new dependencies. Never install a heavy runtime just to run a small check.
2. **Never break the build:** On legacy codebases, install shrink-only baselines so the unified `ready` gate passes cleanly at the end of init.
3. **Actionable diagnostics:** Every custom lint or architecture rule must emit an error message naming *what failed*, *why*, and *the approved fix*.
4. **Prove every guardrail works (Fault-Injection Check):** Before declaring a newly installed guardrail active, verify it actually fails on a deliberate violation (in a temporary edit or test fixture) and passes once reverted. Never assume an untested config is active.
5. **Keep `AGENTS.md` minimal:** Write only canonical commands, irreducible architectural invariants, and pointers to the Feature Map / references. Never duplicate formatter or linter rules in prose.
6. **Leave zero unsolicited scratch files:** Do not leave temporary test scripts or ad-hoc markdown notes behind in the repository.

## Phase 5: Validate, Stamp State & Report

1. Run the repository's new unified `ready` gate end-to-end and verify exit code `0`.
2. Initialize and populate `.good-engineering/state.json`:
   ```sh
   python3 <skill-dir>/scripts/scanner.py init-state <repo>
   ```
   For every control that is `ratcheted`, `deferred`, `na`, or verified via a custom script/command not auto-detected, record it cleanly with:
   ```sh
   python3 <skill-dir>/scripts/scanner.py set-control <repo> --id <control-id> --status <status> --evidence "<path-or-cmd>" --reason "<why>"
   ```
3. Validate the state file:
   ```sh
   python3 <skill-dir>/scripts/scanner.py check-state <repo>
   ```
4. Write a concise `.good-engineering/REPORT.md` summarizing:
   - Detected stack & surfaces
   - Every control installed and how to run it (with exact commands)
   - Active shrink-only baselines and their current counts
   - Deferred controls with their unlock criteria
   - Recommended next maintenance cadence (e.g., weekly or every ~20–50 PRs)
5. Report the results concisely to the user, including exact commands run and any gaps that could not be verified locally (such as CI secrets or external environments).
