# Pillars 3 & 4: Testing and Formal Methods

## Pillar 3: Testing ("Checks Behavior on Examples — and Beyond")

### 3.1 Behavior-First Integration & End-to-End Tests
Prefer tests that exercise real boundaries and observable behavior over heavily mocked unit tests coupled to private internals.
- **Avoid brittle unit tests** that mock your own internal modules, assert private helper calls, or mirror implementation structure.
- **Invest in:**
  - **Integration & component tests** using real serialization, real parsers, and ephemeral real dependencies (in-memory/temp-dir SQLite, containerized Postgres/Redis, local loopback HTTP servers).
  - **End-to-end & user-journey tests** exercising real CLI binaries, HTTP/gRPC endpoints, or UI screens.
  - **Regression tests** proven to fail on the pre-fix code for the intended reason and pass after the fix.
- Every test must protect an observable contract or catch a credible regression.

### 3.2 Snapshot / Expect & Golden Tests
Ideal for structured, deterministic outputs: compiler/formatter outputs, serialized wire frames, rendered accessibility trees, CLI help/tables, error diagnostics, SQL query plans.
- Normalize non-deterministic fields (timestamps, random IDs, temp paths, unordered map keys) before snapshotting.
- Review snapshot diffs carefully during maintenance; never blindly run `--update` without inspecting why outputs changed.

### 3.3 Property-Based Testing, Fuzzing & Property-Based UI Testing
Hand-written examples test what you already thought of; generators and fuzzers find what you missed.
- **Code-level property-based testing (PBT):** Express universal invariants—round-trip serialization (`decode(encode(x)) == x`), idempotency (`f(f(x)) == f(x)`), conservation/monotonicity, commutativity, never panicking on arbitrary bytes/strings—and let the framework generate thousands of cases and shrink failures to minimal counterexamples.
  - Always print the failing seed and support re-running with an explicit seed env var; pin every discovered bug seed permanently in a regression list.
- **Coverage-guided fuzzing:** Target parsers, decoders, query planners, auth/token handlers, archive/file readers, and wire protocol handlers with corpus-backed fuzz targets run on a schedule or short CI budget.
- **Property-based UI testing (for interactive Web / Desktop / TUI apps):** Pair scripted happy-path E2E journeys with autonomous state exploration (such as Bombadil or stateful Playwright crawlers) that clicks, types, navigates, and resizes randomly while asserting universal invariants at every step:
  - Zero uncaught exceptions or unhandled promise rejections
  - Zero broken layout / clipped interactive elements / infinite loading spinners
  - Accessibility invariants and reachable navigation states

### 3.4 Model-Based, Differential & Contract Testing
- **Model-based testing:** For stateful components (caches, queues, job runners, ledgers, state machines, storage layers), write a small, obviously correct in-memory reference model. Generate random sequences of commands (including restarts/failures) and assert that the real implementation matches the reference model after every transition.
- **Differential testing:** When replacing, optimizing, or porting an engine/algorithm/parser, run identical randomized inputs through both the reference implementation and the new implementation and assert identical outputs and error classes.
- **Contract testing:** Maintain a single machine-checked registry for every API endpoint, RPC method, event schema, or wire protocol:
  - Fail CI if any served handler lacks a declared contract or any declared contract lacks a handler.
  - Keep a versioned wire corpus of real/golden payloads to catch accidental breaking schema changes.

### 3.5 Mutation Testing
Line coverage only proves code ran, not that tests would notice if it broke.
- Run mutation testing selectively on **high-criticality modules** (authorization, policy, billing/ledger, redaction, state machines, protocol codecs, parsers) rather than burning CI minutes on boilerplate glue.
- Set a realistic minimum mutation-score gate on those core modules and inspect surviving mutants to find missing behavioral assertions or dead branches.

### 3.6 Pre-Production Benchmarks & Security Tests
- **Performance benchmarks:** Track micro-benchmarks for hot algorithms and macro-benchmarks for critical user flows (startup, query p95, throughput, memory) against checked-in platform baselines with clear regression thresholds.
- **Security & abuse-case testing:** Test authentication/authorization bypasses, tenant isolation, path traversal, injection, rate limits, malformed payloads, and secret redaction explicitly.

---

## Pillar 4: Formal Methods ("Proves Behavior on All Inputs")

### Scoping Rule: Apply Surgically
Do **not** attempt to formally verify an entire CRUD application or UI stylesheet. Apply formal methods strictly to the **5–10% of the codebase** where state-space explosions or subtle invariants carry high blast radius:
- Distributed coordination, replication, consensus, multi-device sync, failover
- Concurrency, locking, fencing tokens, lease management, crash recovery
- Financial ledgers, billing, quota enforcement, inventory conservation
- Authorization/access-control policies and routing/firewall rules
- Tricky algorithmic kernels (virtualization layout math, schedulers, B-trees, CRDTs, parsers, crypto)

If a repository has none of these surfaces, mark Pillar 4 controls as `deferred` or `na` with a clear reason and revisit during maintenance if complexity grows.

### 4.1 Model Checking (TLA+, Quint, Alloy)
- Model the protocol or concurrent state machine in `specs/tla/` or `specs/quint/`.
- Define explicit **safety invariants** ("bad things never happen", e.g., no split-brain write, no negative balance, no lost acknowledged notification) and **liveness properties** ("good things eventually happen", e.g., every queued job terminates).
- Run the model checker in CI whenever spec files or the corresponding implementation modules change.
- Where possible (e.g., with Quint trace generation), replay generated traces against the real implementation to prevent spec-to-code drift.

### 4.2 Proof Assistants & Code-Level Verifiers (Lean 4, Kani, Dafny, Verus, Rocq)
- **Lean 4 / Rocq:** Prove mathematical properties of pure algorithmic cores (bounds safety, absence of jitter/off-by-one errors, algebraic laws, termination).
- **Kani (Rust) / Dafny / Verus:** Verify properties directly on production source code (panic-freedom, integer overflow absence, memory safety, functional pre/post-conditions).
- Keep proofs small, modular, and checked in CI on changes to the verified module.

### 4.3 SMT Solvers (Z3, CVC5) & Design by Contract
- Use SMT solvers to check policy equivalence, non-overlapping route/ACL rules, constraint satisfaction, or scheduling invariants automatically.
- Document explicit preconditions, postconditions, and invariants on critical interfaces, enforced statically where possible and via runtime assertions otherwise.

### 4.4 User-Facing Statechart Visualization
Formal specs verify internal consistency, not whether the model matches human product intent.
- Maintain readable statechart definitions (Mermaid `stateDiagram-v2`, XState, or DOT) for major user workflows (onboarding, checkout, sync lifecycle, offline/online recovery, permission flows).
- Generate or render statecharts alongside runtime recordings/screenshots so reviewers can verify every user-visible state and transition directly.
