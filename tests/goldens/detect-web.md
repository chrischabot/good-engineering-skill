# Engineering Posture Scan

- **Repository:** `<repo>`
- **Languages:** typescript (3)
- **Package managers:** pnpm
- **Surfaces:** web

## Pillar Summary

| Pillar | Active / Applicable | Level |
|---|---|---|
| `codebase_shape` | 3 / 5 | enforced |
| `static_analysis` | 4 / 6 | enforced |
| `testing` | 2 / 6 | basic |
| `formal_methods` | 0 / 3 | absent |
| `runtime` | 1 / 5 | basic |
| `feedback_loop` | 3 / 5 | enforced |
| `agent_judgment` | 1 / 2 | enforced |

## Hygiene Snapshot

- Source files: **3** (4 lines)
- Tests: **2** total (1 integration/e2e, 0 snapshots)
- Comments: **1** lines (25.0%)
- TODO/FIXME markers: **1**
- Type escapes (non-test): **1** {'ts_any': 1, 'ts_double_cast': 0, 'ts_expect_error': 0, 'ts_ignore': 0}
- Oversized modules (>800 lines): **0**
- Unsolicited root markdown: **1** ['SCRATCH.md']
- Agent prose lines: **2** {'AGENTS.md': 2}

## Controls

| ID | Status | Evidence or reason |
|---|---|---|
| `shape.strict-types` | active | Compiler/type strictness detected |
| `shape.module-boundaries` | active | Structured module/package directories detected |
| `shape.codemods` | missing | - |
| `shape.comment-policy` | missing | - |
| `shape.module-size` | active | No source modules exceed 800 lines |
| `static.typecheck` | active | Type checking detected |
| `static.linter` | active | Linter detected |
| `static.formatter` | active | Formatter detected |
| `static.import-boundaries` | missing | - |
| `static.dead-code` | active | Dead-code detection detected |
| `static.security-guards` | missing | - |
| `test.integration-e2e` | active | 1 integration/e2e test file(s) |
| `test.snapshots` | missing | - |
| `test.property-fuzz` | active | Property-based testing or fuzzing detected |
| `test.contracts-model` | missing | - |
| `test.mutation` | missing | - |
| `test.benchmarks` | missing | - |
| `formal.model-checking` | missing | - |
| `formal.proofs-smt` | missing | - |
| `formal.statecharts` | missing | - |
| `runtime.feature-map` | missing | - |
| `runtime.driver-cli` | missing | - |
| `runtime.assertions` | active | Boundary schema validation library detected |
| `runtime.simulation-replay` | missing | - |
| `runtime.observability-release` | missing | - |
| `loop.unified-gate` | active | Unified local verification command detected |
| `loop.ci-gates` | active | 1 CI workflow file(s) |
| `loop.hermetic-env` | active | Pinned toolchain and lockfile detected |
| `loop.fast-incremental` | missing | - |
| `loop.evals` | missing | - |
| `judgment.minimal-prose` | active | 2 lines of agent prose |
| `judgment.promotion-loop` | missing | - |
