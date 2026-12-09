# Pillars 5, 6 & 7: Runtime Verification, Feedback Loop, and Agent Judgment

## Pillar 5: Runtime & Production Verification

### 5.1 Self-Driving Runtime Verification (Feature Map + Driver CLI + Artifacts)
A passing unit test suite does not prove a running application looks right, boots cleanly, or behaves as intended. Give every contributor and coding agent three composable building blocks:

1. **Feature Map** (`docs/feature-map.md` or `.good-engineering/feature-map.md`):
   - Maps every user-facing feature from the **user's point of view**, creating a shared vocabulary so requests never rely on vague descriptions.
   - Records four facts per feature: (a) stable ID and user-facing name/aliases, (b) how a user reaches it (URL/route, navigation path, CLI command, API call), (c) preconditions/seed data, and (d) what concrete evidence proves it works.
2. **Reusable Driver CLI** (`scripts/verify-app` or equivalent):
   - A small, version-controlled, testable CLI wrapping the stack's native runtime interface:
     - **Web / Desktop (Electron/Tauri):** Playwright or Chrome DevTools Protocol wrapper with accessibility-first commands (`open`, `aria-click`, `fill`, `snapshot`, `screenshot`, `record`, `console-check`, `perf`).
     - **Mobile:** Native simulator/emulator automation wrapper (Maestro, Appium, Detox, XCTest/UIAutomator).
     - **Backend / API:** Typed HTTP/gRPC client against an ephemeral local server returning response assertions, DB state diffs, and trace IDs.
     - **CLI / TUI:** PTY harness executing the compiled binary in a clean temp workspace capturing stdout, stderr, exit code, and terminal screen snapshots.
   - Packaging repeatable actions in one tested CLI cuts verification overhead, prevents brittle one-off scripts, and produces consistent evidence.
3. **Verification Artifacts:**
   - Capture screenshots, short interaction videos, accessibility snapshots, structured logs, or trace diffs when verifying changes.
   - Inspect artifacts directly during review rather than inferring runtime behavior from raw code diffs alone.

### 5.2 Runtime Assertions & Boundary Invariants
- Validate every external boundary (HTTP/RPC inputs, config, env vars, queue payloads, IPC messages, storage reads) through typed schemas.
- Place lightweight, side-effect-free assertions on critical invariants (especially paired assertions on write and read paths for persistence/state transitions).
- Ensure assertions crash loudly in dev/test and emit structured, secret-free diagnostics in production.

### 5.3 Deterministic Simulation Testing (DST) & Record/Replay
For distributed, async, fault-tolerant, or crash-recoverable systems:
- Abstract the four sources of non-determinism behind injectable interfaces:
  1. **Time:** Virtual/test clock instead of wall-clock calls.
  2. **Randomness:** Seeded PRNG instead of ambient OS entropy.
  3. **Scheduling:** Deterministic event loop / task interleaving.
  4. **I/O & Faults:** Simulated packet drops, partitions, delays, disk errors, and real or simulated process kills (`SIGKILL` crash matrices).
- Every simulation failure must print its exact reproduction command (`SIM_SEED=<seed> <test-cmd>`), and every real bug seed should be pinned in a permanent regression list.
- For protocol- or traffic-heavy systems, add **record-and-replay** harnesses using sanitized traces so behavioral regressions surface deterministically in CI.

### 5.4 Testing in Production (Deploy, Release & Post-Release)
Layer progressive verification across every production phase:

| Stage | Controls to Establish |
|---|---|
| **Deploy** | Post-deploy smoke & integration tests, config validation checks, load & endurance/soak tests (catching memory/timer/FD leaks), traffic shadowing / tap compare where high-risk rewrites ship |
| **Release** | Feature flags with instant kill switches, progressive canary rollouts with automated rollback criteria, traffic shaping, real-time exception tracking, release SLO monitoring |
| **Post-Release** | Structured logs/events, metrics & distributed tracing (OpenTelemetry), continuous profiling, Real User Monitoring (RUM) tracking user-perceived latency (startup, input/typing p50/p90, navigation, memory/CPU), chaos/fault injection, security auditing, automated release fuzzing once inner loop is hardened, and on-call feedback feeding incidents back into Pillar 1–3 checks |

---

## Pillar 6: The Feedback Loop

### 6.1 Unified Local & CI Verification Gate
- Expose **one canonical local command** (e.g., `make ready`, `just ready`, `bun run ready`, `npm run ready`, `scripts/ready.sh`) that runs every deterministic check needed before merge:
  1. Formatting check
  2. Linting + custom rules
  3. Type checking
  4. Architecture / import-boundary check
  5. Dead-code, type-escape, module-size, secret, and doc-ref checks
  6. Affected (or full) tests + contract/snapshot checks
  7. Touched formal specs or eval suites (when relevant files changed)
- Fail fast and print the exact narrow command to re-run any failed step.
- Mirror this exact gate in CI with required status checks and branch protection so local green predicts CI green.

### 6.2 Hermetic, Reproducible Builds & Sandboxed Environments
- Pin language toolchains and build tools declaratively (`mise.toml`, `.tool-versions`, `rust-toolchain.toml`, `.python-version`, `flake.nix`, or `.devcontainer/devcontainer.json`).
- Commit lockfiles and enforce frozen installs in CI (`--frozen-lockfile`, `--locked`, `npm ci`, `uv sync --frozen`).
- Ensure tests and local dev runs can execute in isolated sandboxes (ephemeral ports, temp data directories, isolated containers/worktrees, zero reliance on ambient production credentials or live external APIs).

### 6.3 Fast Incremental Test Loops & Flake Elimination
- Provide a fast **affected-only** inner-loop command (walking the dependency/import graph from the git diff) targeting sub-minute turnaround locally, while CI runs the complete matrix.
- Eliminate flakes systematically:
  - Support randomized test order (`--randomize`, `go test -shuffle=on`, `pytest-randomly`) with printed seeds.
  - Support repeat runs (`--repeat 5..10`) for new or modified tests.
  - Ban arbitrary `sleep()` waits in tests; wait on explicit conditions, virtual clocks, or deterministic signals.

### 6.4 Evals for Rules, Skills, Prompts & AI Features
- Whenever a repository ships LLM prompts/agents **or** relies on significant engineering rules/skills, add an empirical eval harness:
  - Small curated suite of real representative tasks (base fixture + prompt + deterministic grading script).
  - Measure both **outcome** (pass rate, regression catch rate) and **process** (token spend, turns, tool errors).
  - Run evals before changing prompts, skills, or agent rules; delete prose instructions that show zero or negative lift.

---

## Pillar 7: Agent Judgment ("Only What No Tool Above Can Decide")

### 7.1 Minimal, High-Signal Prose
Keep root instructions (`AGENTS.md`, `CLAUDE.md`, rule files) short, crisp, and high-signal (target <150–200 lines total):
- Include ONLY:
  1. Canonical commands (`build`, `test`, `affected`, `ready`, app verification driver).
  2. Architectural invariants and domain trade-offs not yet statically enforceable.
  3. Pointers to on-demand references, feature maps, or specialized skills.
- **Exclude:** Formatting preferences, style rules already checked by linters, exhaustive file listings that go stale, and one-off historical corrections.
- **Prevent prose sprawl:** Treat every addition to `AGENTS.md` as temporary debt unless it genuinely requires judgment; never let agents dump unsolicited markdown justifications into the repo.

### 7.2 Artifact-Centric Review & Deliberate Spot-Reading
- For routine changes protected by Pillars 1–6, focus human review on:
  - Verification artifacts (screenshots, recordings, snapshots, benchmark deltas, statechart diffs).
  - Public API and schema changes.
  - Security-sensitive or state-machine transitions.
- Schedule deliberate periodic spot-reading of recently merged modules to catch subtle architectural drift or emerging workarounds early.

### 7.3 Continuous Promotion to Determinism
During every maintenance pass, audit `AGENTS.md`, rule files, and recent review comments/reverts:
- Promote any rule that can be expressed as a type constraint, custom lint rule, boundary rule, or test up to Pillars 1–3.
- Delete the superseded prose line immediately after the deterministic check is live and verified.
