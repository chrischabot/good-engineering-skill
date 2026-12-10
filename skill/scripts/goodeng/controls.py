"""Detect which of the catalog's controls a repository already has, with evidence."""

from __future__ import annotations

import re
from typing import Any, Dict, Tuple

from .catalog import AGENT_PROSE_LIMIT, COMMENT_RATIO_LIMIT, MODULE_SIZE_LIMIT
from .fsutil import any_path, mentions
from .stack import API_SPEC_SUFFIXES, GATE_SCRIPTS, RepoFacts

Flags = Dict[str, Tuple[bool, str]]

STRICT_MYPY = re.compile(r"^\[(?:tool\.)?mypy\](?:(?!^\[).)*?^strict\s*=\s*true", re.M | re.S)
STRICT_PYRIGHT = re.compile(r"typecheckingmode\"?\s*[:=]\s*\"strict\"")
BOUNDARY_PREFIXES = ("packages/", "crates/", "internal/", "src/domain/", "src/features/", "shared/", "apps/")
PIN_FILES = frozenset(
    {
        "mise.toml",
        ".tool-versions",
        "flake.nix",
        "shell.nix",
        ".devcontainer/devcontainer.json",
        "Dockerfile",
        "docker-compose.yml",
        "compose.yaml",
        ".nvmrc",
        ".python-version",
        "rust-toolchain.toml",
    }
)
LOCK_FILES = frozenset(
    {
        "bun.lock",
        "bun.lockb",
        "pnpm-lock.yaml",
        "yarn.lock",
        "package-lock.json",
        "Cargo.lock",
        "go.sum",
        "uv.lock",
        "poetry.lock",
        "gradle.lockfile",
        "Package.resolved",
    }
)


def _flag(present: bool, evidence: str) -> tuple[bool, str]:
    return present, evidence if present else ""


def strict_types(f: RepoFacts) -> bool:
    return (
        f.ts_strict
        or bool(set(f.lang_counts) & {"rust", "go", "swift", "kotlin"})
        or bool(STRICT_MYPY.search(f.manifest_text) or STRICT_PYRIGHT.search(f.manifest_text))
        or mentions(f.automation, ("mypy --strict",))
    )


def has_custom_lint(f: RepoFacts) -> bool:
    return (
        any_path(f.evidence_paths, r"(^|/)(lint|eslint|rules|ast-grep|sg-rules|grit|dylint)/")
        or bool(f.rel_set & {"sgconfig.yml", "sgconfig.yaml"})
        or any(r.endswith(".grit") for r in f.rel_files)
    )


def shape_flags(f: RepoFacts, hygiene: dict[str, Any]) -> Flags:
    codemods = (
        bool(f.deps & {"jscodeshift", "ts-morph", "@ast-grep/cli", "@ast-grep/napi"})
        or any_path(f.evidence_paths, r"codemod")
        or mentions(f.automation, ("jscodeshift", "ts-morph", "libcst", "ast-grep", "openrewrite"))
    )
    comments_ok = hygiene["comment_ratio"] <= COMMENT_RATIO_LIMIT and not hygiene["unsolicited_root_markdown"]
    return {
        "shape.strict-types": _flag(strict_types(f), "Compiler/type strictness detected"),
        "shape.module-boundaries": _flag(
            any(r.startswith(BOUNDARY_PREFIXES) for r in f.rel_files),
            "Structured module/package directories detected",
        ),
        "shape.codemods": _flag(codemods, "Codemod tooling or scripts detected"),
        "shape.comment-policy": _flag(comments_ok, "Low comment ratio and clean root markdown"),
        "shape.module-size": _flag(
            hygiene["oversized_module_count"] == 0, f"No source modules exceed {MODULE_SIZE_LIMIT} lines"
        ),
    }


def static_flags(f: RepoFacts) -> Flags:
    a, rs = f.automation, f.rel_set
    formatter = (
        bool(f.deps & {"prettier", "@biomejs/biome"})
        or bool(
            rs & {"biome.json", "biome.jsonc", ".prettierrc", ".prettierrc.json", ".prettierrc.js", ".prettierrc.cjs"}
        )
        or bool(rs & {".prettierrc.yml", "prettier.config.js", "prettier.config.mjs", "rustfmt.toml", ".rustfmt.toml"})
        or bool(rs & {".clang-format", ".swift-format"})
        or mentions(a, ("prettier", "biome format", "ruff format", "black", "gofmt", "rustfmt", "cargo fmt"))
        or mentions(a, ("spotless", "ktfmt"))
    )
    linter = (
        bool(f.deps & {"eslint", "@biomejs/biome", "oxlint"})
        or bool(rs & {"biome.json", "biome.jsonc", "eslint.config.js", "eslint.config.mjs", "eslint.config.ts"})
        or bool(rs & {".eslintrc", ".eslintrc.json", ".eslintrc.js", ".golangci.yml", ".golangci.yaml", "ruff.toml"})
        or bool(rs & {".ruff.toml", "clippy.toml", ".clippy.toml", "sgconfig.yml", "sgconfig.yaml", ".oxlintrc.json"})
        or mentions(a, ("eslint", "biome check", "biome lint", "oxlint", "ruff check", "golangci-lint", "cargo clippy"))
        or mentions(a, ("ast-grep", "sg scan", "detekt", "ktlint"))
    )
    typecheck = (
        ("tsconfig.json" in rs and (f.ts_strict or mentions(a, ("tsc",)) or "typecheck" in f.scripts))
        or bool(set(f.lang_counts) & {"rust", "go", "java", "kotlin", "swift"})
        or mentions(a, ("mypy", "pyright", "basedpyright", "tsc --noemit", "typecheck"))
    )
    boundaries = (
        bool(f.deps & {"dependency-cruiser", "eslint-plugin-boundaries"})
        or bool(rs & {".dependency-cruiser.js", ".dependency-cruiser.cjs", ".dependency-cruiser.json"})
        or bool(rs & {".importlinter", "tach.toml"})
        or mentions(a, ("dependency-cruiser", "depcruise", "eslint-plugin-boundaries", "enforce-module-boundaries"))
        or mentions(a, ("import-linter", "importlinter", "depguard", "archunit", "netarchtest", "tach check"))
        or "cargo-workspace" in f.monorepo_tools
    )
    dead_code = (
        bool(f.deps & {"knip", "ts-prune"})
        or bool(rs & {"knip.json", "knip.jsonc", "knip.ts"})
        or any_path(f.evidence_paths, r"dead[-_]?code")
        or mentions(a, ("knip", "ts-prune", "cargo-machete", "cargo machete", "cargo-udeps", "vulture", "deptry"))
        or mentions(a, ("deadcode", "staticcheck"))
    )
    security = (
        bool(f.deps & {"license-checker", "license-checker-rseidelsohn"})
        or bool(rs & {".gitleaks.toml", "deny.toml"})
        or mentions(a, ("gitleaks", "trufflehog", "cargo-deny", "cargo audit", "govulncheck", "pip-audit", "semgrep"))
        or mentions(a, ("codeql", "license-checker", "detect-secrets"))
    )
    custom = has_custom_lint(f)
    return {
        "static.typecheck": _flag(typecheck, "Type checking detected"),
        "static.linter": _flag(linter, "Linter detected" + (" (with custom rules)" if custom else "")),
        "static.formatter": _flag(formatter, "Formatter detected"),
        "static.import-boundaries": _flag(boundaries, "Import/dependency boundary enforcement detected"),
        "static.dead-code": _flag(dead_code, "Dead-code detection detected"),
        "static.security-guards": _flag(security, "Security/secret/license guard detected"),
    }


def testing_flags(f: RepoFacts) -> Flags:
    a, tests = f.automation, f.test_files
    pbt = (
        bool(f.deps & {"fast-check", "jsverify"})
        or mentions(
            a, ("fast-check", "proptest", "quickcheck", "hypothesis", "cargo-fuzz", "bombadil", "fuzz", "rapid")
        )
        or any_path(tests, r"(fuzz|property|pbt)")
    )
    contracts = (
        any(r.endswith(API_SPEC_SUFFIXES) for r in f.rel_files)
        or mentions(a, ("pact", "@pact-foundation/pact", "schemathesis", "differential"))
        or any_path(tests, r"(contract|model|differential)")
    )
    mutation = (
        bool(f.deps & {"@stryker-mutator/core", "stryker"})
        or bool(f.rel_set & {"stryker.config.json", "stryker.config.mjs", "stryker.conf.js", "stryker.conf.json"})
        or "mutants.toml" in f.rel_set
        or any(k in f.scripts for k in ("mutate", "mutation"))
        or mentions(a, ("stryker", "cargo-mutants", "cargo mutants", "mutmut", "cosmic-ray", "pitest", "go-mutesting"))
    )
    benchmarks = any_path(f.evidence_paths, r"(^|/)(bench|benches|benchmarks)/") or mentions(
        a, ("criterion", "pytest-benchmark", "tinybench", "bench:gate", "hyperfine")
    )
    n_int, n_snap = len(f.integration_e2e_files), len(f.snapshot_files)
    return {
        "test.integration-e2e": _flag(n_int > 0, f"{n_int} integration/e2e test file(s)"),
        "test.snapshots": _flag(n_snap > 0, f"{n_snap} snapshot/golden file(s)"),
        "test.property-fuzz": _flag(pbt, "Property-based testing or fuzzing detected"),
        "test.contracts-model": _flag(contracts, "Contract/model/differential tests detected"),
        "test.mutation": _flag(mutation, "Mutation testing configured"),
        "test.benchmarks": _flag(benchmarks, "Benchmarks detected"),
    }


def formal_flags(f: RepoFacts) -> Flags:
    a, paths = f.automation, f.evidence_paths
    model = any(r.endswith((".tla", ".qnt", ".als")) for r in paths) or mentions(
        a, ("tlc", "tla+", "quint", "apalache")
    )
    proofs = any(r.endswith((".lean", ".v", ".dfy")) for r in paths) or mentions(
        a, ("kani", "z3-solver", "cvc5", "verus", "dafny", "lean4")
    )
    charts = "xstate" in f.deps or any_path(paths, r"statechart|state-machine")
    return {
        "formal.model-checking": _flag(model, "TLA+/Quint/Alloy model specs detected"),
        "formal.proofs-smt": _flag(proofs, "Proof assistant / verifier / SMT detected"),
        "formal.statecharts": _flag(charts, "Statechart definitions detected"),
    }


def runtime_flags(f: RepoFacts) -> Flags:
    a, paths = f.automation, f.evidence_paths
    driver = bool(f.deps & {"playwright", "@playwright/test", "puppeteer", "cypress"}) or any_path(
        paths, r"(verify-app|app-driver|driver\.|smoke[-_]?cli|e2e[-_]?driver)"
    )
    assertions = bool(f.deps & {"zod", "valibot", "arktype", "effect", "pydantic"}) or mentions(
        f.manifest_text, ("serde", "pydantic", "msgspec")
    )
    simulation = mentions(
        a, ("turmoil", "madsim", "antithesis", "sim_seed", "replay:record", "deterministic simulation")
    ) or any_path(f.test_files, r"(simulation|replay)")
    observability = mentions(
        a, ("opentelemetry", "@opentelemetry", "sentry", "datadog", "prometheus", "tracing", "launchdarkly")
    ) or mentions(a, ("unleash", "flagsmith", "posthog"))
    return {
        "runtime.feature-map": _flag(any_path(paths, r"feature[-_]?map"), "Feature map detected"),
        "runtime.driver-cli": _flag(driver, "App driver / automation tooling detected"),
        "runtime.assertions": _flag(assertions, "Boundary schema validation library detected"),
        "runtime.simulation-replay": _flag(simulation, "Simulation or replay harness detected"),
        "runtime.observability-release": _flag(observability, "Observability or feature-flag tooling detected"),
    }


def loop_flags(f: RepoFacts) -> Flags:
    a = f.automation
    gate = (
        any(k in f.scripts for k in ("ready", "check", "verify", "ci"))
        or any(
            re.search(r"^(ready|check|verify|ci)\s*:", f.manifests.get(m, ""), re.M)
            for m in ("Makefile", "Justfile", "justfile")
        )
        or any(r in f.rel_set for r in GATE_SCRIPTS)
    )
    hermetic = bool(f.rel_set & PIN_FILES) and bool(f.rel_set & LOCK_FILES)
    fast = mentions(
        a, ("affected", "turbo run", "nx affected", "nextest", "testmon", "--randomize", "-shuffle=on")
    ) or (mentions(a, ("pytest-randomly", "--repeat")))
    evals = any_path(f.evidence_paths, r"(^|/)(eval|evals|prompt-evals)/") or mentions(
        a, ("promptfoo", "deepeval", "inspect_ai", "eval:prompts")
    )
    n_ci = len(f.ci_files)
    return {
        "loop.unified-gate": _flag(gate, "Unified local verification command detected"),
        "loop.ci-gates": _flag(n_ci > 0, f"{n_ci} CI workflow file(s)"),
        "loop.hermetic-env": _flag(hermetic, "Pinned toolchain and lockfile detected"),
        "loop.fast-incremental": _flag(fast, "Affected/incremental or anti-flake test tooling detected"),
        "loop.evals": _flag(evals, "Eval suite detected"),
    }


def judgment_flags(f: RepoFacts, hygiene: dict[str, Any]) -> Flags:
    prose = hygiene["agent_prose_total_lines"]
    return {
        "judgment.minimal-prose": _flag(0 < prose <= AGENT_PROSE_LIMIT, f"{prose} lines of agent prose"),
        "judgment.promotion-loop": _flag(
            has_custom_lint(f) and bool(f.ci_files), "Custom lint rules integrated with CI"
        ),
    }


def detect_controls(f: RepoFacts, hygiene: dict[str, Any]) -> Flags:
    flags: Flags = {}
    flags.update(shape_flags(f, hygiene))
    flags.update(static_flags(f))
    flags.update(testing_flags(f))
    flags.update(formal_flags(f))
    flags.update(runtime_flags(f))
    flags.update(loop_flags(f))
    flags.update(judgment_flags(f, hygiene))
    return flags
