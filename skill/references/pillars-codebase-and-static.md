# Pillars 1 & 2: Codebase Shape and Static Analysis

## Pillar 1: Codebase Shape ("The Right Thing Is the Easy Thing")

### 1.1 Make Illegal States Unrepresentable
- **Sum types over boolean flags:** Replace `{ loading: boolean; error?: Error; data?: T }` with explicit discriminated unions (`Idle | Loading | Ready<T> | Failed<Error>`) and compiler-checked exhaustive switches.
- **Branded / newtype domain primitives:** Distinguish `UserId`, `TenantId`, `Email`, `AbsolutePath`, `Milliseconds`, and `UsdCents` at the type level so arguments cannot be accidentally transposed.
- **Parse, don't validate:** Decode untrusted inputs (HTTP bodies, CLI flags, env vars, IPC messages, config files, DB rows) once at system boundaries into validated domain types. Internal functions accept only parsed domain types.

### 1.2 Deep Modules & Containment of High-Nuance Footguns
APIs that require subtle judgment to use safely are reliably misused under speed pressure.
- Isolate nuanced primitives inside a small, heavily tested internal layer (for example `primitives/`, `core/`, or `runtime/`).
- Ban direct calls to those primitives in feature/product code via lint or import rules, pointing callers to the safe wrapper.
- Common footguns to contain:
  - **UI/Frontend:** raw effect hooks with manual dependency arrays, ad-hoc `setTimeout`/`requestAnimationFrame` timing patches, raw HTML injection, unguarded global event listeners.
  - **Backend:** raw SQL string interpolation, HTTP clients without timeouts/cancellation/retries, direct wall-clock calls (`Date.now()`, `time.Now()`, `datetime.now()`) bypassing injected clocks, detached background tasks/goroutines without supervision.
  - **Desktop / Systems:** cross-process or cross-thread imports, blocking I/O on UI or async worker threads, heap allocations in tight per-tick loops.

### 1.3 Directory Structure & Naming as Context
Paths and filenames communicate architectural constraints before a single line is read:
- **Feature encapsulation:** Group cohesive product capabilities into vertical folders (`features/<name>/` or `modules/<domain>/`) with a single explicit public entry point.
- **Runtime / trust-zone isolation:** Separate execution environments into explicit top-level directories (such as `server/` vs `client/` vs `shared/`, `main/` vs `renderer/` vs `shared/`, `domain/` vs `adapters/` vs `infra/`).
- **Constraint suffixes:** Use naming conventions backed by lint rules when files carry special invariants (e.g., `*.hot.*` for allocation-free hot paths, `*.pure.*` for side-effect-free logic, `*.generated.*` for generated code verified in sync with its source schema).

### 1.4 AST-Based Codemods
Perform repo-wide API migrations, renames, and deprecation removals with syntax-tree tools rather than text search-and-replace:
- Keep codemod scripts in `scripts/codemods/` (or a single CLI entry point) when a codebase evolves shared internal APIs.
- Always run formatter, typecheck, and affected tests immediately after applying a codemod.
- Delete the old API in the same milestone so dual patterns do not linger.

### 1.5 Comment & Unsolicited Documentation Policy
Narrative comments drift silently because compilers ignore them, and they routinely serve as rationalizations for shortcuts.
- **Ban by default:** Explanatory prose comments restating code, section-divider banners, commented-out code, and untracked `TODO`s.
- **Allow only structured high-signal exceptions:**
  - `invariant(<spec-or-ref>): ...` — non-obvious invariant a competent reader would otherwise break.
  - `workaround(<issue-or-url>): ...` — upstream/external bug with a link and clear removal trigger.
  - `external(<spec-or-url>): ...` — protocol, OS, or hardware requirement anchored to an external specification.
  - Required machine directives: SPDX/license headers, shebangs, and lint/type suppression directives (only when paired with an explicit reason).
  - Exported public API docstrings solely on packages that generate external SDK documentation.
- **Unsolicited Markdown:** Keep documentation inside designated directories (`docs/`) and standard root files (`README.md`, `CHANGELOG.md`, `CONTRIBUTING.md`, `SECURITY.md`, `AGENTS.md`). Reject stray `.md` files dropped into source directories or the repo root, and verify internal Markdown links and documented commands resolve.

### 1.6 Module Size Discipline
Large god-files obscure boundaries and encourage unrelated responsibilities to accumulate.
- Cap first-party non-test source files (typically 500–800 lines, tuned to the language).
- Baseline pre-existing oversized files in a shrink-only manifest so new code lands in cohesive sibling modules and legacy files can only shrink.

---

## Pillar 2: Static Analysis ("Catches Problems Before Anything Runs")

### 2.1 Strict Type Checking & Type-Escape Ratchets
- Enable strict compiler flags (`strict`, `noUncheckedIndexedAccess`, `exactOptionalPropertyTypes` in TS; `RUSTFLAGS="-D warnings"` and Clippy deny lists in Rust; `pyright` strict / `mypy --strict` in Python; `govet` + `staticcheck` + `exhaustive` in Go; `-Werror` + nullness analysis in JVM; Swift 6 strict concurrency).
- Ban silent suppression hatches (`@ts-ignore`, bare `nolint`, unannotated `# type: ignore`).
- Ratchet unavoidable escape hatches (`any`, double casts `as unknown as`, `@ts-expect-error`, non-null `!`, `unsafe`, `.unwrap()` in non-test code) per file in a shrink-only baseline.

### 2.2 Custom Lint Rules with Actionable Remediation Messages
Standard linters catch generic mistakes; **repository-specific custom rules** enforce your architecture and encode every lesson learned in review.
- Every custom diagnostic MUST state:
  1. **What failed** (the exact disallowed pattern or boundary crossing).
  2. **Why it is disallowed** (one concise sentence on the failure mode).
  3. **How to fix the root cause** (the exact approved API, module, or refactor).
- Choose the lightest native mechanism:
  - Polyglot / fast AST patterns: `ast-grep` YAML rules (`sg scan`).
  - JS/TS: Biome GritQL plugins (`.grit`) or local ESLint rules (use ESLint when cross-file type info is needed).
  - Rust: `clippy.toml` (`disallowed-methods`, `disallowed-types`, `disallowed-macros`) or `dylint`.
  - Go: `forbidigo`, `depguard`, or `go/analysis` custom analyzers.
  - Python: Ruff rules + `ast-grep` / custom AST checks.
- Every custom rule must include at least one failing fixture and one passing fixture tested in CI.

### 2.3 Deterministic Formatting
- Configure exactly one canonical formatter per language.
- Enforce `--check` (or equivalent non-mutating check) in the local gate and CI; provide an auto-format command for convenience.

### 2.4 Architecture, Import-Boundary & Dependency-Graph Enforcement
- Write down the intended dependency DAG explicitly (for example: `shared ← domain ← application ← adapters/ui`).
- Enforce **strict directional imports** and **zero circular dependencies**.
- For runtime-split apps (client/server, main/renderer, browser/worker), forbid cross-runtime imports **even for types**; route shared contracts exclusively through a `shared/` package or directory.
- Forbid deep imports into another feature/module's private files—require imports through its public entry point.

### 2.5 Dead Code & Unused-Export Detection
- Run ecosystem-native reachability and unused-dependency analyzers (`knip`, `cargo-machete` + `rustc` `dead_code`, Go `deadcode` + `staticcheck U1000`, `vulture` + `deptry`, PMD/Gradle dependency analysis).
- Baseline pre-existing findings in a shrink-only ratchet if adopting on a legacy repo, then delete dead code steadily instead of expanding ignore lists.

### 2.6 Security, Secret, License & Doc-Reference Guards
- **Secrets:** Run deterministic secret scanning (`gitleaks`, `trufflehog`, or a repo scanner) on all tracked files; allowlist deliberate test fixtures only by exact path + fingerprint + reason.
- **Dependencies & Licenses:** Run vulnerability audits (`npm audit`, `cargo audit`, `govulncheck`, `pip-audit`) and permissive-license checks (`cargo-deny`, `license-checker`, `go-licenses`, `pip-licenses`).
- **Doc references:** Verify Markdown links, referenced repo paths, and documented scripts resolve so documentation never silently rots.
