---
name: good-engineering
description: >-
  Detect, initialize, validate, and continuously maintain deterministic
  engineering standards across any software repository. Runs in init mode
  (detect stack, analyze gaps across seven engineering pillars, set up native
  guardrails, ratchets, unified local/CI gates, runtime verification, and
  minimal agent instructions) or maintenance mode (re-scan for drift, shrink
  baselines, sweep workarounds with codemods, promote recurring review feedback
  into deterministic checks, and refresh feature maps and tests). Also supports
  read-only audits, promoting a single rule into a lint/boundary check, and
  hardening individual pillars.
---

# Good Engineering

Push engineering judgment as high up the determinism ladder as possible so the
repository governs itself: first through codebase shape and APIs, then static
analysis, then automated testing and runtime/formal verification, and only last
through minimal, eval-backed prose and human review.

Read `references/principles.md` for the full mental model and sequencing rules.

## Files and Helper Script

All paths below are relative to the directory containing this file (`<skill-dir>`).
Run the deterministic scanner and state manager with Python 3.8+ (zero external
dependencies):

```sh
python3 <skill-dir>/scripts/scanner.py detect <repo> --format md
python3 <skill-dir>/scripts/scanner.py init-state <repo>
python3 <skill-dir>/scripts/scanner.py diff-state <repo> --format md
python3 <skill-dir>/scripts/scanner.py check-state <repo>
python3 <skill-dir>/scripts/scanner.py set-control <repo> --id <id> --status <status> --evidence "<ev>" --reason "<why>"
python3 <skill-dir>/scripts/scanner.py update-state <repo> --summary "<summary>"
```

When `.good-engineering/state.json` exists, `detect` merges the statuses recorded
there (verified controls, and `deferred` or `na` controls with their reasons). Pass
`--raw` to see detection alone, for example before re-running `init`.

Reference guides (read on demand for the task at hand):

- `references/principles.md` — Determinism Ladder, ratchets, inner-loop prerequisites, promotion loop
- `references/pillars-codebase-and-static.md` — Pillar 1 (Codebase Shape) & Pillar 2 (Static Analysis)
- `references/pillars-testing-and-formal.md` — Pillar 3 (Testing) & Pillar 4 (Formal Methods)
- `references/pillars-runtime-feedback-judgment.md` — Pillar 5 (Runtime), Pillar 6 (Feedback Loop), Pillar 7 (Agent Judgment)
- `references/ecosystem-matrix.md` — Native tooling across TS/JS, Rust, Go, Python, JVM, Swift, polyglot, plus app-surface applicability
- `references/init-playbook.md` — End-to-end procedure for `init`
- `references/maintenance-playbook.md` — End-to-end procedure for `maintenance`
- `templates/` — Reference templates for `feature-map.md`, `agents-snippet.md`, `ready-gate.sh`, `ratchet-check.py`, and `state.schema.md`

## Choose the Mode

Inspect the user's request and check whether `<repo>/.good-engineering/state.json` exists:

| Mode | When to run | What it does |
|---|---|---|
| **`init`** | No `.good-engineering/state.json` exists, or user asks to initialize / set up standards | Detects stack and gaps, proposes a wave-ordered setup plan, implements native guardrails and ratchets, verifies every check catches real faults, and stamps `.good-engineering/state.json`. Follow `references/init-playbook.md`. |
| **`maintenance`** | `.good-engineering/state.json` exists, or user asks to re-scan / maintain / refresh / sweep | Re-scans and diffs against saved baselines, audits recent commits and reverts, fixes regressions, shrinks ratchets, sweeps workarounds, promotes recurring prose/review rules into checks, refreshes feature maps and tests, and updates state. Follow `references/maintenance-playbook.md`. |
| **`audit`** | User asks for a read-only check, score, or gap analysis | Runs `scanner.py detect` (plus `diff-state` if state exists) and produces a prioritized 7-pillar gap report without modifying any repository files. |
| **`promote`** | User names a recurring bug, review comment, or prose rule to eliminate | Walks the Determinism Ladder: redesigns the API (Tier 1) or adds a custom lint/boundary rule with an actionable fix message (Tier 2) or targeted test (Tier 3), cleans up existing instances (or ratchets), proves the check fails on a violation, and deletes the redundant prose rule. |
| **`verify-setup`** | User wants self-driving runtime verification for an app | Creates or refreshes `<repo>/docs/feature-map.md` and a testable reusable Driver CLI (`<repo>/scripts/verify-app` or native equivalent) that drives the real app and captures reviewable artifacts (snapshots, screenshots, recordings, logs). |
| **`pillar`** | User asks to harden one specific area (e.g., import boundaries, mutation testing, TLA+, hermetic builds, evals) | Loads only the relevant pillar reference and `ecosystem-matrix.md`, implements and fault-tests that control, and updates `.good-engineering/state.json` if present. |

If the user gives a broad request like "set up good engineering here" on a repo
that already has `.good-engineering/state.json`, automatically run
**`maintenance`** instead of overwriting saved baselines.

## The Seven Pillars

Every `init`, `maintenance`, and `audit` run evaluates the repository across all
seven pillars, adapting strictly to the repo's detected languages, size, and
application surfaces (see `references/ecosystem-matrix.md`):

1. **Codebase Shape** — Illegal states unrepresentable, branded/refined types, deep modules containing high-nuance footguns, explicit runtime/feature directory boundaries, AST-based codemods, dead-code/legacy pruning, strict comment & unsolicited-markdown discipline, module-size limits.
2. **Static Analysis** — Strict type checking & type-escape ratchets, custom lint rules with actionable remediation messages, deterministic formatting, enforced import-boundary DAG (no cycles, no cross-runtime imports even for types), dead-code/unused-export detection, secret/license/doc-ref guards.
3. **Testing** — Behavior-first integration & E2E suites over mocked unit tests, golden/snapshot tests, property-based testing & fuzzing (including UI property-based testing where applicable), model-based/differential/contract tests, targeted mutation testing on critical logic, benchmark & security tests.
4. **Formal Methods** — Surgical model checking (TLA+/Quint/Alloy) for concurrent/distributed flows, proof assistants/verifiers (Lean/Kani/Dafny) or SMT solvers (Z3) for subtle algorithmic/policy kernels, user-facing statechart visualizations. Mark `na` or `deferred` when the codebase has no such critical surface.
5. **Runtime & Production Verification** — User-facing Feature Map + reusable Driver CLI + captured artifacts (screenshots, recordings, snapshots), boundary schema assertions, deterministic simulation (injectable clock/RNG/faults) & record/replay where relevant, deploy/release/post-release verification (smoke/load/soak, feature flags, canarying, observability, RUM/performance telemetry).
6. **The Feedback Loop** — Single canonical local `ready` gate mirrored identically in CI, hermetic pinned toolchains & lockfiles, sandboxed execution, fast incremental/affected test loops with anti-flake randomization/repeats, eval harnesses for prompts/skills/rules/AI features.
7. **Agent Judgment** — Minimal, high-signal, non-duplicative prose (`AGENTS.md`, rules, skills), artifact-centric review plus periodic code spot-reading, and a repeatable loop promoting recurring judgment calls into deterministic checks.

## Non-Negotiable Working Rules

1. **Run `scanner.py` first.** Base every diagnosis on deterministic scan output and direct file reads—never guess what tools or configs exist.
2. **Respect native ecosystems.** Tighten and extend the repo's existing language toolchain before adding new dependencies. Never bolt on an alien runtime for a trivial check.
3. **Ratchet legacy debt; never break the build.** On existing repositories with historical violations, establish shrink-only baselines so new code is strictly guarded immediately while the unified `ready` gate passes cleanly.
4. **Never silently raise a baseline.** During maintenance, fix regressions rather than passing `--allow-regression`, unless the user explicitly approves a documented exception.
5. **Prove every guardrail catches a real fault.** Whenever you add a lint rule, import boundary, ratchet, contract check, or test, prove it fails on a deliberate violation (in a fixture or temporary edit that you revert byte-for-byte) before marking it `active`.
6. **Foundations before outer-loop automation.** Never recommend or wire autonomous multi-PR bots or auto-merge while Pillar 1, 2, 3, 5 (driver), or 6 (unified gate + low flake) remain weak.
7. **Keep prose tiny.** Never copy formatting, linting, or compiler rules into `AGENTS.md` or rule files. Every recurring prose rule is a candidate for promotion into Pillars 1–3.
8. **No unsolicited churn.** Do not commit, push, publish, delete user branches, or touch unrelated product features unless explicitly asked. Leave zero stray scratch files or unsolicited `.md` notes in the repository.

## Stop Conditions

Stop and report clearly to the user instead of improvising when:

- The repository has uncommitted dirty changes that conflict with planned setup or codemod edits (ask whether to proceed or stay read-only).
- Required language toolchains, package registries, or runtime binaries are unavailable in the current environment (install what can be verified locally, mark unverifiable checks as blocked with the exact reason, and never report a skipped check as passing).
- `init` would require a major architectural choice (such as introducing a new build/lint framework or changing package layouts) where two legitimate options exist—present the concise trade-off and ask once before proceeding.
