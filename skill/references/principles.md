# Engineering Principles

These principles govern every decision made during initialization, auditing, and maintenance.

## 1. The Determinism Ladder

Push engineering judgment as high up the determinism ladder as the problem allows. Each step upward lowers ongoing review cost, eliminates entire classes of defects, and makes the repository self-governing for both humans and coding agents.

| Tier | Mechanism | Enforcement | Cost per change | Examples |
|---|---|---|---|---|
| **1. Codebase Shape** | Impossible by construction | Compile / API surface | Lowest | Discriminated unions, branded types, deep modules hiding footguns, runtime-separated directories |
| **2. Static Analysis** | Rejected before execution | Milliseconds to seconds | Very low | Strict type checking, custom AST lint rules with fix guidance, formatter, import-boundary DAG, dead-code & secret checks |
| **3. Automated Testing** | Proven on examples, properties, contracts, and seeds | Seconds to minutes | Low to moderate | Integration & E2E suites, golden snapshots, property-based tests, fuzzers, contract/model/differential tests, mutation testing, benchmarks |
| **4. Runtime & Formal Verification** | Proven on the running system or entire state space | Minutes / targeted | Moderate | Feature map + driver CLI + recordings/screenshots, runtime assertions, deterministic simulation, TLA+/Quint, Lean/Kani/Z3 |
| **5. Prose Guidance** | Instructions for irreducible judgment | Probabilistic, per task | High | Short `AGENTS.md`, focused skills, architecture decision records |
| **6. Human Review** | Product intent, UX, and architectural taste | Human attention | Highest | Reviewing verification artifacts, statecharts, and periodic code spot-checks |

**Default rule:** Never solve a Tier 1–3 problem with Tier 5 prose. If a compiler, linter, boundary graph, or test can catch it, encode it there and leave it out of prose.

## 2. Code Is Memory (Codebase Gardening)

A repository is the largest prompt and reference manual every contributor—human or automated—reads before writing new code.

- **One workaround becomes the pattern.** Leave a quick fix (an ad-hoc timer, a suppressed type error, a bypassed abstraction, a deprecated helper) in the tree, and future changes will imitate it because it looks like established convention.
- **Prune dead paths aggressively.** Delete deprecated APIs, unused exports, unreachable code, and commented-out blocks as soon as migrations finish so they cannot be copied.
- **Fix root causes, not symptoms.** When an architectural clash causes repeated workarounds, fix the boundary or design a safer API instead of documenting exceptions.
- **Spot-read generated code.** Automated checks enforce known invariants; periodic human reading catches emerging structural drift before it replicates.

## 3. Shrink-Only Ratchets for Legacy Codebases

Introducing strict checks into an existing repository fails when thousands of historical violations block everyday shipping. Use shrink-only ratchets instead:

1. **Snapshot the present:** Record existing violations (count or exact file/fingerprint baseline) in a version-controlled baseline file.
2. **Enforce strictly on new work:** Fail CI whenever any metric rises above the baseline or any new file violates the rule.
3. **Lock in every improvement:** Updating the baseline is allowed only when the new count is strictly lower than the old count.
4. **Drive to zero and delete the baseline:** Combine organic "clean as you touch" edits with targeted AST codemods until the baseline reaches zero, then enforce cleanly without a baseline.

## 4. Verification Economics

Treat verification as the primary investment, not an afterthought:

- Spend the majority of engineering and automated effort proving changes hold under realistic, adversarial, and boundary conditions rather than maximizing raw line throughput.
- Track **quality and user-perceived outcomes** alongside delivery velocity:
  - Revert rate and defect escape rate
  - Release cadence and contributor accessibility (can a low-context contributor ship safely?)
  - User-facing performance telemetry (cold startup, interaction latency p50/p90, navigation speed, idle memory/CPU)
- High-rigor techniques that were historically expensive to author manually—custom AST lints, property-based tests, mutation suites, deterministic simulations, and targeted formal models—are high-leverage when scoped to critical paths.

## 5. Inner Loop Before Outer Loop

Never automate or parallelize an unreliable coding loop. Scaling an unreliable inner loop only multiplies defects and repair churn.

Verify five inner-loop prerequisites before enabling autonomous maintenance bots, scheduled fix agents, or auto-merge:

1. **One canonical verification command** locally, mirrored identically in CI.
2. **Strict static guardrails** (types, formatting, custom lints, architectural import boundaries, dead-code checks).
3. **High-signal, low-flake tests** (integration, contract, property/fuzz where appropriate, verified under random order and repeats).
4. **Executable runtime verification** (the system can be booted, driven, and inspected with concrete artifacts).
5. **Measured quality telemetry** (revert rate, error tracking, and key performance baselines).

## 6. The Promotion Loop (Judgment → Determinism)

Every recurring review comment, incident post-mortem, or frequently violated prose rule follows a fixed promotion sequence:

1. **Eliminate by design (Tier 1):** Can an API change, type refinement, or module boundary make the mistake unexpressible?
2. **Block statically (Tier 2):** If the syntax must remain valid somewhere, restrict it to a thin internal primitive and add a custom lint or import-boundary rule with an actionable remediation message explaining the root fix.
3. **Clean the past:** Migrate existing occurrences (prefer an AST codemod) or lock them behind a shrink-only baseline.
4. **Verify dynamically (Tier 3–4):** If static checks cannot decide it, add an integration, property, contract, simulation, or runtime check.
5. **Delete the prose (Tier 5):** Once enforced deterministically, remove the redundant bullet from `AGENTS.md` or rule files.
