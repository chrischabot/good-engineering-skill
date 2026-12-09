# Maintenance Mode Playbook

Use this playbook when a repository already has `.good-engineering/state.json` and the user wants to re-scan, audit drift, shrink ratchets, promote recurring review feedback into deterministic checks, or refresh engineering standards.

If `.good-engineering/state.json` does not exist yet, run `references/init-playbook.md` first (or offer an audit-only scan).

## Phase 1: Re-Scan & Detect Drift

1. Run deterministic drift and integrity checks against saved state:
   ```sh
   python3 <skill-dir>/scripts/scanner.py check-state <repo>
   python3 <skill-dir>/scripts/scanner.py diff-state <repo> --format md
   python3 <skill-dir>/scripts/scanner.py detect <repo> --format md
   ```
2. Inspect what changed since `last_commit` in `.good-engineering/state.json`:
   ```sh
   git -C <repo> log --oneline <last_commit>..HEAD
   git -C <repo> diff --stat <last_commit>..HEAD
   ```
   Pay special attention to:
   - Reverted commits (`Revert "..."`) or hotfix chains — each points to a missing guardrail or test!
   - Newly added packages, languages, frameworks, or runtime surfaces (e.g., adding a web UI, worker service, or LLM prompts).
   - Newly added dependencies, root/source markdown files, or suppression directives.

## Phase 2: The 7-Point Maintenance Sweep

Inspect each area systematically and build a prioritized maintenance batch:

### 1. Gate & Tooling Health
- Run the repository's unified `ready` gate right now to establish current truth.
- Check whether CI workflows still match local `ready` steps (watch for drift where CI skips a check or local skips a CI check).
- Check execution speed of the inner loop: if local affected checks have slowed past ~60 seconds, diagnose bottlenecks (missing cache, non-parallel runner, overly broad test selection).

### 2. Hygiene & Ratchet Shrink
- Examine `diff-state` metric deltas:
  - **Regressions (metric went up):** Identify the exact files/commits responsible and fix them rather than raising baselines.
  - **Improvements (metric went down):** Lock in every improvement immediately by shrinking the corresponding baseline files (type escapes, dead code, oversized modules, comments, TODOs).
- Look for any baseline now at `0`: delete the baseline file and switch the check to strict zero-tolerance enforcement.

### 3. Pattern & Weed Sweep ("Codebase Gardening")
- Scan recent diffs and high-churn directories for spreading workarounds or anti-patterns:
  - Ad-hoc timers/sleeps (`setTimeout(..., 0)`, `sleep`, `requestAnimationFrame` hacks)
  - Copied boilerplate bypassing shared abstractions or typed clients
  - Suppressed lints/types (`@ts-expect-error`, `# type: ignore`, `#[allow(...)]`, `//nolint`)
  - Deprecated APIs whose migration stalled halfway
- When a deprecated pattern still has call sites, write or run an **AST codemod** to finish the migration cleanly, delete the legacy API, and add a lint rule banning its return.

### 4. Prose-to-Determinism Promotion
- Audit `AGENTS.md`, `CLAUDE.md`, `.cursor/rules/`, and any recent PR review feedback or revert history.
- For every prose instruction or recurring mistake:
  1. Can an API/type change make it impossible? (Tier 1)
  2. Else can a custom lint rule or import boundary block it with an actionable remediation message? (Tier 2)
  3. Else can an integration, contract, property, or runtime test catch it? (Tier 3–4)
- Implement the deterministic check with fixture tests, clean up existing occurrences (or ratchet), and **delete the superseded prose line**.
- Trim any stale file paths, dead commands, or bloated narrative from agent prose files.

### 5. Feature Map, Contracts & Verification Freshness
- Compare newly added routes, screens, CLI subcommands, API/RPC endpoints, and state machines against:
  - The **Feature Map** (every user-facing feature should have an entry, navigation path, and proof criteria)
  - The **Reusable Driver CLI** (commands/selectors still work against the current build)
  - **Contract coverage** (every served handler has a schema/contract and vice versa)
  - **Statecharts & formal specs** (updated whenever guarded state machines changed)
- Run the driver CLI on at least one smoke/affected flow to verify runtime verification has not rotted.

### 6. Test Suite, Flake & Mutation Health
- Run modified or critical tests with randomized order and repeats (`--randomize` / `--repeat`) to expose order-dependent or timing-dependent flakes.
- Check whether recent bugs/reverts have permanent regression tests or pinned PBT/simulation seeds.
- On core modules (auth, policy, billing, state machines, codecs), run or refresh mutation testing and close high-value surviving mutants.
- Compare performance benchmarks against checked-in baselines if the repo tracks them.

### 7. Maturity Progression (Graduating Deferred Controls)
- Review every `deferred` control in `.good-engineering/state.json`.
- Check if its unlock condition is now met (for example: inner loop is green and fast → ready to add property-based testing, mutation testing on core modules, UI PBT, deterministic simulation, or outer-loop release fuzzing).
- Check if newly detected languages or surfaces require new controls (for example: repo added Python scripts or a new mobile app).

## Phase 3: Execute, Re-Verify & Stamp State

1. Apply maintenance updates in coherent, testable batches:
   - Fix regressions and broken controls first.
   - Add newly promoted custom lint rules / boundary checks / tests and verify each catches a deliberate fault.
   - Run AST codemods to finish stale migrations and prune dead code.
   - Shrink baselines and update Feature Map / concise `AGENTS.md`.
2. Re-run the full unified `ready` gate and confirm everything passes cleanly.
3. Update `.good-engineering/state.json` and append to `.good-engineering/history.jsonl`:
   ```sh
   python3 <skill-dir>/scripts/scanner.py set-control <repo> ...   # for any changed control statuses
   python3 <skill-dir>/scripts/scanner.py update-state <repo> --summary "<concise summary of maintenance changes>"
   python3 <skill-dir>/scripts/scanner.py check-state <repo>
   python3 <skill-dir>/scripts/scanner.py diff-state <repo> --strict
   ```
   Never pass `--allow-regression` unless the user explicitly approved raising a baseline with a documented reason.
4. Refresh `.good-engineering/REPORT.md` and present a concise maintenance summary:
   - Commits covered since last maintenance pass
   - Regressions fixed and baselines shrunk
   - Rules/issues promoted from prose or review into deterministic checks
   - Controls newly activated, updated, or still deferred
   - Exact verification commands executed and their outcomes
