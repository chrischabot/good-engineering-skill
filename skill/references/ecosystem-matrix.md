# Ecosystem Tooling & Surface Applicability Matrix

Always prefer the repository's **native toolchain** over adding foreign runtimes. If a project already uses a solid tool in a category (for example ESLint instead of Biome, or `mypy` instead of `pyright`), tighten and extend what is already installed rather than replacing it unnecessarily.

## 1. Language Tooling Catalog

| Capability | TypeScript / JS | Rust | Go | Python | Java / Kotlin | Swift | Polyglot Fallback |
|---|---|---|---|---|---|---|---|
| **Type Checking** | `tsc --noEmit` (`strict`, `noUncheckedIndexedAccess`) | `cargo check` / `rustc` (`-D warnings`) | `go vet ./...` + `staticcheck` | `pyright` (strict) or `mypy --strict` | `javac -Werror` / `kotlinc -Werror` + NullAway | Swift 6 strict concurrency + `-warnings-as-errors` | Native compiler |
| **Formatter** | Biome or Prettier | `rustfmt` (`cargo fmt --check`) | `gofmt` / `goimports` | `ruff format --check` | Spotless / `ktfmt` / google-java-format | `swift-format` | EditorConfig + native formatters |
| **Linter** | Biome, Oxlint, or ESLint (`typescript-eslint`) | `cargo clippy --all-targets -- -D warnings` | `golangci-lint` (`errcheck`, `exhaustive`, `nilerr`, `bodyclose`) | `ruff check` | Error Prone, SpotBugs, Detekt, ktlint | SwiftLint | `ast-grep` (`sg scan`) |
| **Custom Rules** | `ast-grep`, Biome GritQL (`.grit`), local ESLint plugin | `clippy.toml` disallowed lists, `dylint`, `ast-grep` | `depguard`, `forbidigo`, `go/analysis`, `ast-grep` | `ast-grep`, custom Ruff/AST check | Error Prone / ArchUnit / Detekt custom rules | `ast-grep` / SwiftSyntax rule | `ast-grep` YAML rules |
| **Import Boundaries** | `dependency-cruiser`, `eslint-plugin-boundaries`, Nx tags | Cargo workspace crates + `cargo-deny` | `internal/` packages + `depguard` + `ArchUnitGo` | `import-linter`, `tach` | `ArchUnit`, `Konsist` | SwiftPM targets | Custom import-graph check |
| **Dead Code** | `knip` | `rustc` `dead_code` / `unreachable_pub` + `cargo-machete` | `golang.org/x/tools/cmd/deadcode` + `staticcheck U1000` | `vulture` + `deptry` | PMD + Gradle/Maven dependency analysis | Periphery | Reachability audit |
| **AST Codemods** | `ast-grep`, `ts-morph`, `jscodeshift` | `ast-grep`, `syn`, `cargo clippy --fix` | `gofmt -r`, `go/ast`, `ast-grep` | `LibCST`, `ruff --fix`, `ast-grep` | OpenRewrite | SwiftSyntax | `ast-grep --rewrite` |
| **Integration / E2E** | Vitest / Bun test / Playwright | `cargo nextest` + `tests/` | `go test ./...` + `testcontainers-go` | `pytest` + `testcontainers` | JUnit 5 + Testcontainers | Swift Testing / XCTest | Native test runner |
| **Snapshots** | Vitest / Bun / Jest snapshots | `insta` | `go-snaps` / `goldie` | `syrupy` | ApprovalTests / Selfies | `swift-snapshot-testing` | Golden files + diff check |
| **Property / Fuzz** | `fast-check`, Bombadil (UI) | `proptest`, `cargo-fuzz` | `rapid`, native `testing.F` | `Hypothesis`, `Atheris` | `jqwik`, Kotest, `Jazzer` | `swift-check` | Input generators |
| **Mutation Testing** | `Stryker` | `cargo-mutants` | `go-mutesting` / `gremlins` | `mutmut` / `cosmic-ray` | `PITest` | `Muter` | Targeted fault injection |
| **Benchmarks** | `tinybench` / Vitest bench | `criterion` / `divan` | `go test -bench` + `benchstat` | `pytest-benchmark` | JMH | `package-benchmark` | `hyperfine` |
| **Formal / Verifiers** | TLA+ / Quint / Z3 | Kani, Verus, TLA+ / Quint | TLA+ / Quint | Z3 (`z3-solver`), TLA+ / Quint | TLA+ / Quint, OpenJML | TLA+ / Quint | TLA+ / Quint / Lean 4 |
| **Simulation (DST)** | Virtual Clock + seeded PRNG / Effect `TestClock` | `turmoil`, `madsim` | `testing/synctest` / clock+net interfaces | Virtual loop + seeded RNG | Virtual clock + deterministic scheduler | Clock protocol injection | Containerized DST |
| **Security & Licenses** | `gitleaks`, `npm/pnpm/bun audit`, `license-checker` | `gitleaks`, `cargo-deny`, `cargo-audit` | `gitleaks`, `govulncheck`, `go-licenses` | `gitleaks`, `pip-audit`, `pip-licenses`, `bandit` | `gitleaks`, OWASP Dependency-Check | `gitleaks`, license check | `gitleaks` + SBOM |
| **Hermetic Tooling** | `mise.toml` / `.nvmrc` + lockfile + DevContainer/Nix | `rust-toolchain.toml` + `Cargo.lock` + DevContainer/Nix | `go.mod` toolchain + `go.sum` + DevContainer/Nix | `pyproject.toml` + `uv.lock` + `.python-version` | Gradle wrapper / Maven wrapper + lockfile | `.swift-version` + `Package.resolved` | `mise.toml` / Nix / Docker |

## 2. Applicability by Application Surface

Tailor recommendations to what the repository actually builds. Mark genuinely inapplicable controls as `na` with a clear reason rather than installing ceremony that adds zero value.

| Control | Web App | Desktop App | Mobile App | Backend / API | CLI / TUI | Library / SDK |
|---|---|---|---|---|---|---|
| **Pillar 1: Shape & strict types** | Required | Required | Required | Required | Required | Required |
| **Pillar 1: Runtime dir isolation** | Client vs Server vs Shared | Main vs Renderer vs Shared | UI vs Native/Bridge vs Shared | Domain vs Adapters vs Infra | Core vs IO/CLI | Public API vs Internal |
| **Pillar 2: Static analysis & boundaries** | Required | Required | Required | Required | Required | Required |
| **Pillar 3: Integration / E2E** | Required | Required | Required | Required | Required | Required |
| **Pillar 3: Snapshots / goldens** | Useful (a11y/DOM) | Useful | Useful | Useful (schemas/plans) | High value (CLI output) | High value (API/codegen) |
| **Pillar 3: Property / fuzz** | Core logic + UI PBT | Core logic + UI PBT | Core logic | Parsers/auth/state | Parsers/flags/commands | High value (all public ops) |
| **Pillar 3: Contract tests** | API client contracts | IPC + API contracts | API contracts | OpenAPI/Proto/RPC coverage | Output/exit-code contract | Semver/public API surface |
| **Pillar 3: Mutation testing** | High-value logic | High-value logic | High-value logic | Auth, policy, billing, codecs | Parsers, core engine | High value (core invariants) |
| **Pillar 4: Formal methods** | Only complex state/sync | Only complex sync/layout | Only offline sync/state | Concurrency, ledgers, consensus | Only complex protocols | Only core algorithms/protocols |
| **Pillar 5: Feature Map + Driver CLI** | High value (Playwright/CDP) | High value (CDP/Playwright) | High value (Maestro/Appium) | High value (API harness CLI) | High value (PTY/CLI driver) | Optional (`na` if pure lib) |
| **Pillar 5: DST / Record-Replay** | Optional | Sync/offline engines | Offline sync | Distributed/async/storage | Optional | Stateful/protocol libs |
| **Pillar 5: Prod observability/canary** | RUM + error tracking + flags | Telemetry + crash + perf bench | Crash + RUM + staged rollout | Full OTel + flags + canary + load/soak | Telemetry/diagnostics opt-in | `na` (consumer owns prod) |
| **Pillar 6: Unified gate, CI, hermetic** | Required | Required | Required | Required | Required | Required |
| **Pillar 6: Evals** | If AI/prompts or rich rules | If AI/prompts or rich rules | If AI/prompts or rich rules | If AI/prompts or rich rules | If AI/prompts or rich rules | If AI/prompts or rich rules |
| **Pillar 7: Minimal prose & promotion** | Required | Required | Required | Required | Required | Required |

## 3. Greenfield vs Legacy Sizing

- **Greenfield / Small Repo (<5k LOC):** Enable strict flags, formatter, linter, import boundaries, dead-code check, unified `ready` gate, CI, hermetic pins, and concise `AGENTS.md` with **zero baselines** from day one.
- **Mature / Legacy Repo (5k–500k+ LOC):** Do **not** trigger a rewrite freeze. Install the checks immediately using **shrink-only baselines** (`templates/ratchet-check.py` or native baselines) so new code is strictly guarded on day one while legacy counts shrink steadily during maintenance runs.
