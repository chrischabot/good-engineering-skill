#!/usr/bin/env python3
"""Deterministic repository scanner, engineering posture analyzer, and state manager.

Zero external dependencies (Python 3.8+ standard library only).
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

STATE_DIR = ".good-engineering"
STATE_FILE = "state.json"
HISTORY_FILE = "history.jsonl"
SCHEMA_VERSION = 1

IGNORE_DIRS: Set[str] = {
    ".git",
    ".hg",
    ".svn",
    "node_modules",
    "dist",
    "build",
    "out",
    "target",
    ".next",
    ".nuxt",
    ".svelte-kit",
    ".turbo",
    ".nx",
    ".cache",
    ".parcel-cache",
    ".venv",
    "venv",
    "env",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    "coverage",
    "vendor",
    "Pods",
    ".build",
    ".gradle",
    "bin",
    "obj",
    ".good-engineering",
    ".idea",
    ".vscode",
}

LANGUAGE_EXTENSIONS: Dict[str, str] = {
    ".ts": "typescript",
    ".tsx": "typescript",
    ".mts": "typescript",
    ".cts": "typescript",
    ".js": "javascript",
    ".jsx": "javascript",
    ".mjs": "javascript",
    ".cjs": "javascript",
    ".rs": "rust",
    ".go": "go",
    ".py": "python",
    ".pyi": "python",
    ".java": "java",
    ".kt": "kotlin",
    ".kts": "kotlin",
    ".swift": "swift",
    ".cs": "csharp",
    ".c": "c",
    ".h": "c",
    ".cc": "cpp",
    ".cpp": "cpp",
    ".cxx": "cpp",
    ".hpp": "cpp",
    ".rb": "ruby",
    ".ex": "elixir",
    ".exs": "elixir",
    ".php": "php",
    ".zig": "zig",
    ".gleam": "gleam",
}

TEST_FILE_PATTERNS = [
    re.compile(r"(^|/)(tests?|__tests__|spec|specs|e2e|integration|journeys)/", re.I),
    re.compile(r"\.(test|spec|e2e)\.[^.]+$", re.I),
    re.compile(r"_test\.(go|py|rs)$", re.I),
    re.compile(r"(^|/)test_[^/]+\.py$", re.I),
    re.compile(r"Tests?\.(java|kt|swift|cs)$"),
]

INTEGRATION_E2E_PATTERNS = [
    re.compile(r"(^|/)(e2e|integration|journeys|acceptance|contract|smoke|scenarios)/", re.I),
    re.compile(r"\.(e2e|integration|contract|journey)\.[^.]+$", re.I),
]

SNAPSHOT_PATTERNS = [
    re.compile(r"\.(snap|snapshot|golden|approved)\b", re.I),
    re.compile(r"(^|/)(__snapshots__|snapshots|goldens)/", re.I),
]

ALLOWED_ROOT_MARKDOWN = {
    "README.md",
    "CHANGELOG.md",
    "CONTRIBUTING.md",
    "SECURITY.md",
    "CODE_OF_CONDUCT.md",
    "LICENSE.md",
    "AGENTS.md",
    "CLAUDE.md",
}

CONTROL_CATALOG: List[Tuple[str, str, str]] = [
    ("shape.strict-types", "codebase_shape", "Strict typing / illegal states unrepresentable"),
    ("shape.module-boundaries", "codebase_shape", "Explicit directory & module boundary layout"),
    ("shape.codemods", "codebase_shape", "AST-based codemods for migrations"),
    ("shape.comment-policy", "codebase_shape", "Comment & unsolicited-markdown discipline"),
    ("shape.module-size", "codebase_shape", "Module size discipline / ratchet"),
    ("static.typecheck", "static_analysis", "Automated strict type checking"),
    ("static.linter", "static_analysis", "Linter & custom rules with remediation messages"),
    ("static.formatter", "static_analysis", "Deterministic automated formatter"),
    ("static.import-boundaries", "static_analysis", "Enforced import-boundary / dependency graph"),
    ("static.dead-code", "static_analysis", "Dead code & unused-export detection"),
    ("static.security-guards", "static_analysis", "Secret scanning, SAST, or license/supply-chain checks"),
    ("test.integration-e2e", "testing", "Behavior-first integration & end-to-end tests"),
    ("test.snapshots", "testing", "Snapshot / expect / golden tests"),
    ("test.property-fuzz", "testing", "Property-based testing or fuzzing"),
    ("test.contracts-model", "testing", "Contract, model-based, or differential tests"),
    ("test.mutation", "testing", "Mutation testing on core logic"),
    ("test.benchmarks", "testing", "Automated performance / benchmark regression checks"),
    ("formal.model-checking", "formal_methods", "Model checking (TLA+, Quint, Alloy)"),
    ("formal.proofs-smt", "formal_methods", "Proof assistants, code verifiers, or SMT solvers"),
    ("formal.statecharts", "formal_methods", "User-facing statechart visualizations"),
    ("runtime.feature-map", "runtime", "User-facing feature map"),
    ("runtime.driver-cli", "runtime", "Reusable app driver CLI & verification artifacts"),
    ("runtime.assertions", "runtime", "Runtime boundary schemas & invariant assertions"),
    ("runtime.simulation-replay", "runtime", "Deterministic simulation testing or record/replay"),
    ("runtime.observability-release", "runtime", "Observability, feature flags, or canary/release safety"),
    ("loop.unified-gate", "feedback_loop", "Single local verification gate command"),
    ("loop.ci-gates", "feedback_loop", "CI required checks mirroring local gate"),
    ("loop.hermetic-env", "feedback_loop", "Pinned toolchain, lockfiles, and reproducible environment"),
    ("loop.fast-incremental", "feedback_loop", "Fast incremental / affected test loop & flake checks"),
    ("loop.evals", "feedback_loop", "Evals for prompts, skills, rules, or AI features"),
    ("judgment.minimal-prose", "agent_judgment", "Concise, non-duplicative agent instructions"),
    ("judgment.promotion-loop", "agent_judgment", "Process for promoting recurring issues into checks"),
]

VALID_CONTROL_IDS = {cid for cid, _, _ in CONTROL_CATALOG}
VALID_STATUSES = {"active", "ratcheted", "deferred", "na", "missing"}


def now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def run_git(repo: Path, args: List[str]) -> Optional[str]:
    try:
        proc = subprocess.run(
            ["git", *args],
            cwd=str(repo),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=10,
            check=False,
        )
        if proc.returncode == 0:
            return proc.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None
    return None


def safe_read_text(path: Path, max_bytes: int = 512_000) -> str:
    try:
        size = path.stat().st_size
        if size > max_bytes:
            with path.open("rb") as fh:
                return fh.read(max_bytes).decode("utf-8", errors="ignore")
        return path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return ""


def safe_read_json(path: Path) -> Dict[str, Any]:
    raw = safe_read_text(path)
    if not raw:
        return {}
    try:
        data = json.loads(raw)
        return data if isinstance(data, dict) else {}
    except json.JSONDecodeError:
        cleaned = re.sub(r"//.*", "", raw)
        cleaned = re.sub(r"/\*.*?\*/", "", cleaned, flags=re.S)
        cleaned = re.sub(r",\s*([}\]])", r"\1", cleaned)
        try:
            data = json.loads(cleaned)
            return data if isinstance(data, dict) else {}
        except json.JSONDecodeError:
            return {}


def walk_repo(repo: Path) -> List[Path]:
    files: List[Path] = []
    for root, dirs, filenames in os.walk(repo):
        dirs[:] = [
            d
            for d in sorted(dirs)
            if d not in IGNORE_DIRS and not (d.startswith(".") and d not in {".github", ".devcontainer", ".cursor", ".agents", ".claude"})
        ]
        root_path = Path(root)
        for name in sorted(filenames):
            files.append(root_path / name)
    return files


def rel_posix(path: Path, repo: Path) -> str:
    return path.relative_to(repo).as_posix()


def is_test_file(rel: str) -> bool:
    return any(p.search(rel) for p in TEST_FILE_PATTERNS)


def is_integration_or_e2e(rel: str) -> bool:
    return any(p.search(rel) for p in INTEGRATION_E2E_PATTERNS)


def is_snapshot_file(rel: str) -> bool:
    return any(p.search(rel) for p in SNAPSHOT_PATTERNS)


def collect_package_json_info(repo: Path, rel_files: List[str]) -> Dict[str, Any]:
    deps: Set[str] = set()
    scripts: Dict[str, str] = {}
    has_workspaces = False
    root_pkg = repo / "package.json"
    if root_pkg.is_file():
        data = safe_read_json(root_pkg)
        for key in ("dependencies", "devDependencies", "peerDependencies", "optionalDependencies"):
            section = data.get(key)
            if isinstance(section, dict):
                deps.update(str(k) for k in section.keys())
        if isinstance(data.get("scripts"), dict):
            scripts = {str(k): str(v) for k, v in data["scripts"].items()}
        if "workspaces" in data:
            has_workspaces = True

    for rel in rel_files:
        if rel != "package.json" and rel.endswith("/package.json") and rel.count("/") <= 3:
            data = safe_read_json(repo / rel)
            for key in ("dependencies", "devDependencies"):
                section = data.get(key)
                if isinstance(section, dict):
                    deps.update(str(k) for k in section.keys())

    return {"deps": deps, "scripts": scripts, "has_workspaces": has_workspaces}


def collect_text_manifests(repo: Path) -> Dict[str, str]:
    manifest_names = [
        "Cargo.toml",
        "go.mod",
        "pyproject.toml",
        "requirements.txt",
        "requirements-dev.txt",
        "Makefile",
        "Justfile",
        "justfile",
        "Taskfile.yml",
        "Taskfile.yaml",
        "build.gradle",
        "build.gradle.kts",
        "pom.xml",
        "Package.swift",
        ".golangci.yml",
        ".golangci.yaml",
        "biome.json",
        "biome.jsonc",
        "mise.toml",
        ".tool-versions",
        "deny.toml",
        ".importlinter",
        "tach.toml",
        "sgconfig.yml",
        "sgconfig.yaml",
    ]
    out: Dict[str, str] = {}
    for name in manifest_names:
        p = repo / name
        if p.is_file():
            out[name] = safe_read_text(p)
    return out


def analyze_source_hygiene(
    repo: Path,
    source_files: List[Tuple[Path, str, str]],
    rel_files: List[str],
    module_size_limit: int = 800,
) -> Dict[str, Any]:
    total_lines = 0
    comment_lines = 0
    todo_count = 0
    oversized: List[Dict[str, Any]] = []
    escapes: Counter[str] = Counter()

    re_todo = re.compile(r"\b(TODO|FIXME|HACK|XXX)\b")
    re_ts_any = re.compile(r"(:\s*any\b|\bas\s+any\b|<any>)")
    re_ts_ignore = re.compile(r"@ts-ignore\b")
    re_ts_expect = re.compile(r"@ts-expect-error\b")
    re_ts_cast = re.compile(r"\bas\s+unknown\s+as\b")
    re_py_ignore = re.compile(r"#\s*type:\s*ignore\b")
    re_py_any = re.compile(r"(:\s*Any\b|->\s*Any\b)")
    re_rust_unsafe = re.compile(r"\bunsafe\s*\{")
    re_rust_unwrap = re.compile(r"\.unwrap\(\)")
    re_go_nolint = re.compile(r"//\s*nolint\b")

    for path, rel, lang in source_files:
        text = safe_read_text(path)
        if not text:
            continue
        lines = text.splitlines()
        line_count = len(lines)
        total_lines += line_count
        is_test = is_test_file(rel)

        if not is_test and line_count > module_size_limit:
            oversized.append({"path": rel, "lines": line_count})

        in_block = False
        for line in lines:
            s = line.strip()
            if not s:
                continue
            if lang in {"python", "ruby", "elixir"}:
                if s.startswith("#") and not s.startswith("#!"):
                    comment_lines += 1
            else:
                if in_block:
                    comment_lines += 1
                    if "*/" in s:
                        in_block = False
                elif s.startswith("//"):
                    comment_lines += 1
                elif s.startswith("/*"):
                    comment_lines += 1
                    if "*/" not in s:
                        in_block = True

            if re_todo.search(s):
                todo_count += 1

        if not is_test:
            if lang in {"typescript", "javascript"}:
                escapes["ts_any"] += len(re_ts_any.findall(text))
                escapes["ts_ignore"] += len(re_ts_ignore.findall(text))
                escapes["ts_expect_error"] += len(re_ts_expect.findall(text))
                escapes["ts_double_cast"] += len(re_ts_cast.findall(text))
            elif lang == "python":
                escapes["py_type_ignore"] += len(re_py_ignore.findall(text))
                escapes["py_any"] += len(re_py_any.findall(text))
            elif lang == "rust":
                escapes["rust_unsafe"] += len(re_rust_unsafe.findall(text))
                escapes["rust_unwrap"] += len(re_rust_unwrap.findall(text))
            elif lang == "go":
                escapes["go_nolint"] += len(re_go_nolint.findall(text))

    unsolicited_root_md = sorted(
        rel for rel in rel_files if "/" not in rel and rel.endswith(".md") and rel not in ALLOWED_ROOT_MARKDOWN
    )
    src_md = sorted(
        rel
        for rel in rel_files
        if rel.endswith(".md")
        and any(rel.startswith(prefix) for prefix in ("src/", "lib/", "app/", "internal/", "cmd/"))
        and not rel.endswith("/README.md")
    )

    prose_files: Dict[str, int] = {}
    for candidate in ("AGENTS.md", "CLAUDE.md", ".github/copilot-instructions.md"):
        p = repo / candidate
        if p.is_file():
            prose_files[candidate] = len(safe_read_text(p).splitlines())
    for rel in rel_files:
        if rel.startswith(".cursor/rules/") and (rel.endswith(".mdc") or rel.endswith(".md")):
            prose_files[rel] = len(safe_read_text(repo / rel).splitlines())

    oversized.sort(key=lambda item: (-item["lines"], item["path"]))

    comment_ratio = round((comment_lines / total_lines), 4) if total_lines else 0.0
    total_escapes = sum(escapes.values())

    return {
        "source_file_count": len(source_files),
        "total_source_lines": total_lines,
        "comment_lines": comment_lines,
        "comment_ratio": comment_ratio,
        "todo_count": todo_count,
        "oversized_module_limit": module_size_limit,
        "oversized_module_count": len(oversized),
        "oversized_modules": oversized[:25],
        "type_escape_total": total_escapes,
        "type_escapes": dict(sorted(escapes.items())),
        "unsolicited_root_markdown": unsolicited_root_md,
        "src_markdown": src_md,
        "agent_prose_files": prose_files,
        "agent_prose_total_lines": sum(prose_files.values()),
    }


def detect_repo(repo: Path) -> Dict[str, Any]:
    repo = repo.resolve()
    all_files = walk_repo(repo)
    rel_files = [rel_posix(p, repo) for p in all_files]
    rel_set = set(rel_files)

    lang_counts: Counter[str] = Counter()
    source_files: List[Tuple[Path, str, str]] = []
    test_files: List[str] = []
    integration_e2e_files: List[str] = []
    snapshot_files: List[str] = []

    for path, rel in zip(all_files, rel_files):
        ext = path.suffix.lower()
        if ext in LANGUAGE_EXTENSIONS:
            lang = LANGUAGE_EXTENSIONS[ext]
            lang_counts[lang] += 1
            source_files.append((path, rel, lang))
            if is_test_file(rel):
                test_files.append(rel)
            if is_integration_or_e2e(rel):
                integration_e2e_files.append(rel)
        if is_snapshot_file(rel):
            snapshot_files.append(rel)

    pkg_info = collect_package_json_info(repo, rel_files)
    deps: Set[str] = pkg_info["deps"]
    scripts: Dict[str, str] = pkg_info["scripts"]
    manifests = collect_text_manifests(repo)
    all_manifest_text = "\n".join(manifests.values()).lower()

    package_managers: List[str] = []
    for marker, pm in [
        ("bun.lock", "bun"),
        ("bun.lockb", "bun"),
        ("pnpm-lock.yaml", "pnpm"),
        ("yarn.lock", "yarn"),
        ("package-lock.json", "npm"),
        ("Cargo.toml", "cargo"),
        ("go.mod", "go"),
        ("uv.lock", "uv"),
        ("poetry.lock", "poetry"),
        ("pyproject.toml", "python"),
        ("pom.xml", "maven"),
        ("build.gradle", "gradle"),
        ("build.gradle.kts", "gradle"),
        ("Package.swift", "swiftpm"),
    ]:
        if marker in rel_set and pm not in package_managers:
            package_managers.append(pm)

    monorepo_tools: List[str] = []
    if pkg_info["has_workspaces"] or "pnpm-workspace.yaml" in rel_set:
        monorepo_tools.append("js-workspaces")
    if "turbo.json" in rel_set:
        monorepo_tools.append("turborepo")
    if "nx.json" in rel_set:
        monorepo_tools.append("nx")
    if any(f in rel_set for f in ("WORKSPACE", "WORKSPACE.bazel", "MODULE.bazel")):
        monorepo_tools.append("bazel")
    if "[workspace]" in manifests.get("Cargo.toml", ""):
        monorepo_tools.append("cargo-workspace")
    if "go.work" in rel_set:
        monorepo_tools.append("go-workspace")

    surfaces: Set[str] = set()
    if deps & {"react", "vue", "svelte", "solid-js", "next", "nuxt", "astro", "@angular/core", "vite", "@effect/ui"}:
        surfaces.add("web")
    if deps & {"electron", "@tauri-apps/api", "@tauri-apps/cli"} or any("src-tauri/" in r for r in rel_files):
        surfaces.add("desktop")
    if deps & {"react-native", "expo"} or any(r.endswith(".xcodeproj") or r.startswith("ios/") or r.startswith("android/") for r in rel_files):
        surfaces.add("mobile")
    if (
        deps & {"express", "fastify", "hono", "koa", "@nestjs/core", "elysia", "@trpc/server"}
        or any(tok in all_manifest_text for tok in ("axum", "actix-web", "fastapi", "django", "flask", "gin-gonic", "net/http", "spring-boot", "ktor"))
        or any(r.endswith((".proto", "openapi.yaml", "openapi.yml", "openapi.json")) for r in rel_files)
    ):
        surfaces.add("backend-api")
    if (
        "bin" in safe_read_json(repo / "package.json")
        or any(r.startswith("cmd/") for r in rel_files)
        or any(tok in all_manifest_text for tok in ("clap", "cobra", "click", "typer", "commander", "yargs"))
    ):
        surfaces.add("cli")
    if not surfaces:
        surfaces.add("library")

    has_tsconfig = "tsconfig.json" in rel_set
    tsconfig = safe_read_json(repo / "tsconfig.json") if has_tsconfig else {}
    compiler_opts = tsconfig.get("compilerOptions", {}) if isinstance(tsconfig.get("compilerOptions"), dict) else {}
    ts_strict = bool(compiler_opts.get("strict"))

    ci_files = [
        r
        for r in rel_files
        if r.startswith(".github/workflows/")
        and r.endswith((".yml", ".yaml"))
        or r in {".gitlab-ci.yml", ".circleci/config.yml", "Jenkinsfile", "buildkite.yml", ".buildkite/pipeline.yml"}
    ]
    ci_text = "\n".join(safe_read_text(repo / f) for f in ci_files).lower()
    script_values = " ".join(scripts.values()).lower()
    combined_automation = "\n".join([all_manifest_text, ci_text, script_values])

    has_formatter = bool(
        deps & {"prettier", "@biomejs/biome"}
        or rel_set & {"biome.json", "biome.jsonc", ".prettierrc", ".prettierrc.json", ".prettierrc.js", ".prettierrc.cjs", ".prettierrc.yml", "prettier.config.js", "prettier.config.mjs", "rustfmt.toml", ".rustfmt.toml", ".clang-format", ".swift-format"}
        or any(tok in combined_automation for tok in ("prettier", "biome format", "ruff format", "black ", "gofmt", "rustfmt", "cargo fmt", "spotless", "ktfmt"))
    )

    has_linter = bool(
        deps & {"eslint", "@biomejs/biome", "oxlint"}
        or rel_set & {"biome.json", "biome.jsonc", "eslint.config.js", "eslint.config.mjs", "eslint.config.ts", ".eslintrc", ".eslintrc.json", ".eslintrc.js", ".golangci.yml", ".golangci.yaml", "ruff.toml", ".ruff.toml", "clippy.toml", ".clippy.toml", "sgconfig.yml", "sgconfig.yaml", "oxlintrc.json", ".oxlintrc.json"}
        or any(tok in combined_automation for tok in ("eslint", "biome check", "biome lint", "oxlint", "ruff check", "golangci-lint", "cargo clippy", "ast-grep", "sg scan", "detekt", "ktlint"))
    )

    has_custom_lint = bool(
        any(
            re.search(r"(lint|eslint|rules|ast-grep|sg-rules|grit|dylint)/", r, re.I)
            for r in rel_files
        )
        or "sgconfig.yml" in rel_set
        or "sgconfig.yaml" in rel_set
        or any(r.endswith(".grit") for r in rel_files)
    )

    has_typecheck = bool(
        (has_tsconfig and (ts_strict or "tsc" in combined_automation or "typecheck" in scripts))
        or "rust" in lang_counts
        or "go" in lang_counts
        or "java" in lang_counts
        or "kotlin" in lang_counts
        or "swift" in lang_counts
        or any(tok in combined_automation for tok in ("mypy", "pyright", "basedpyright", "tsc --noemit", "typecheck"))
    )

    has_import_boundaries = bool(
        deps & {"dependency-cruiser", "eslint-plugin-boundaries"}
        or rel_set & {".dependency-cruiser.js", ".dependency-cruiser.cjs", ".dependency-cruiser.json", ".importlinter", "tach.toml"}
        or any(tok in combined_automation for tok in ("dependency-cruiser", "depcruise", "eslint-plugin-boundaries", "enforce-module-boundaries", "import-linter", "depguard", "archunit", "netarchtest", "tach check"))
        or "cargo-workspace" in monorepo_tools
    )

    has_dead_code = bool(
        deps & {"knip", "ts-prune"}
        or rel_set & {"knip.json", "knip.jsonc", "knip.ts"}
        or any(re.search(r"dead[-_]?code", r, re.I) for r in rel_files)
        or any(tok in combined_automation for tok in ("knip", "ts-prune", "cargo-machete", "cargo machete", "cargo-udeps", "vulture", "deptry", "deadcode", "staticcheck"))
    )

    has_security_guards = bool(
        deps & {"license-checker", "license-checker-rseidelsohn"}
        or rel_set & {".gitleaks.toml", "deny.toml"}
        or any(tok in combined_automation for tok in ("gitleaks", "trufflehog", "cargo-deny", "cargo audit", "govulncheck", "pip-audit", "semgrep", "codeql", "license-checker", "secrets"))
    )

    has_codemods = bool(
        deps & {"jscodeshift", "ts-morph", "@ast-grep/cli", "@ast-grep/napi"}
        or any(re.search(r"codemod", r, re.I) for r in rel_files)
        or any(tok in combined_automation for tok in ("jscodeshift", "ts-morph", "libcst", "ast-grep", "openrewrite"))
    )

    has_pbt_fuzz = bool(
        deps & {"fast-check", "jsverify"}
        or any(tok in combined_automation for tok in ("fast-check", "proptest", "quickcheck", "hypothesis", "cargo-fuzz", "bombadil", "fuzz", "rapid"))
        or any(re.search(r"(fuzz|property|pbt)", r, re.I) for r in test_files)
    )

    has_contracts_model = bool(
        any(r.endswith((".proto", "openapi.yaml", "openapi.yml", "openapi.json")) for r in rel_files)
        or any(tok in combined_automation for tok in ("pact", "contract", "differential", "model.test", "schemathesis"))
        or any(re.search(r"(contract|model|differential)", r, re.I) for r in test_files)
    )

    has_mutation = bool(
        deps & {"@stryker-mutator/core", "stryker"}
        or rel_set & {"stryker.config.json", "stryker.config.mjs", "stryker.conf.js", "stryker.conf.json", "mutants.toml"}
        or any(k in scripts for k in ("mutate", "mutation"))
        or any(tok in combined_automation for tok in ("stryker", "cargo-mutants", "cargo mutants", "mutmut", "cosmic-ray", "pitest", "go-mutesting"))
    )

    has_benchmarks = bool(
        any(re.search(r"(^|/)(bench|benches|benchmarks)/", r, re.I) for r in rel_files)
        or any(tok in combined_automation for tok in ("criterion", "pytest-benchmark", "tinybench", "bench:gate", "hyperfine"))
    )

    has_model_checking = bool(
        any(r.endswith((".tla", ".qnt", ".als")) for r in rel_files)
        or any(tok in combined_automation for tok in ("tlc", "tla+", "quint", "apalache"))
    )

    has_proofs_smt = bool(
        any(r.endswith((".lean", ".v", ".dfy")) for r in rel_files)
        or any(tok in combined_automation for tok in ("kani", "z3-solver", "cvc5", "verus", "dafny", "lean4"))
    )

    has_statecharts = bool(
        deps & {"xstate"}
        or any(re.search(r"statechart|state-machine", r, re.I) for r in rel_files)
    )

    has_feature_map = any(re.search(r"feature[-_]?map", r, re.I) for r in rel_files)

    has_driver_cli = bool(
        deps & {"playwright", "@playwright/test", "puppeteer", "cypress"}
        or any(re.search(r"(verify-app|app-driver|driver\.|smoke[-_]?cli|e2e[-_]?driver)", r, re.I) for r in rel_files)
    )

    has_simulation_replay = bool(
        any(tok in combined_automation for tok in ("turmoil", "madsim", "antithesis", "sim_seed", "replay:record", "deterministic simulation"))
        or any(re.search(r"(sim|simulation|replay)", r, re.I) for r in test_files)
    )

    has_observability = bool(
        any(tok in combined_automation for tok in ("opentelemetry", "@opentelemetry", "sentry", "datadog", "prometheus", "tracing", "launchdarkly", "unleash", "flagsmith", "posthog"))
    )

    has_unified_gate = bool(
        any(k in scripts for k in ("ready", "check", "verify", "ci"))
        or any(re.search(r"^(ready|check|verify|ci)\s*:", manifests.get(m, ""), re.M) for m in ("Makefile", "Justfile", "justfile"))
        or any(r in rel_set for r in ("scripts/ready.sh", "scripts/ready.ts", "scripts/ready.py", "scripts/check.sh", "scripts/check.ts"))
    )

    has_hermetic_env = bool(
        rel_set & {"mise.toml", ".tool-versions", "flake.nix", "shell.nix", ".devcontainer/devcontainer.json", "Dockerfile", "docker-compose.yml", "compose.yaml", ".nvmrc", ".python-version", "rust-toolchain.toml"}
        and bool(rel_set & {"bun.lock", "bun.lockb", "pnpm-lock.yaml", "yarn.lock", "package-lock.json", "Cargo.lock", "go.sum", "uv.lock", "poetry.lock", "gradle.lockfile", "Package.resolved"})
    )

    has_fast_incremental = bool(
        any(tok in combined_automation for tok in ("affected", "turbo run", "nx affected", "nextest", "testmon", "--randomize", "-shuffle=on", "pytest-randomly", "--repeat"))
    )

    has_evals = bool(
        any(re.search(r"(^|/)(eval|evals|prompt-evals)/", r, re.I) for r in rel_files)
        or any(tok in combined_automation for tok in ("promptfoo", "deepeval", "inspect_ai", "eval:prompts"))
    )

    hygiene = analyze_source_hygiene(repo, source_files, rel_files)

    has_boundary_dirs = any(
        any(r.startswith(prefix) for r in rel_files)
        for prefix in ("packages/", "crates/", "internal/", "src/domain/", "src/features/", "shared/", "apps/")
    )

    controls: Dict[str, Dict[str, Any]] = {}
    detected_flags: Dict[str, Tuple[bool, str]] = {
        "shape.strict-types": (ts_strict or bool(set(lang_counts) & {"rust", "go", "swift", "kotlin"}), "Compiler/type strictness detected" if (ts_strict or bool(set(lang_counts) & {"rust", "go", "swift", "kotlin"})) else ""),
        "shape.module-boundaries": (has_boundary_dirs, "Structured module/package directories detected" if has_boundary_dirs else ""),
        "shape.codemods": (has_codemods, "Codemod tooling or scripts detected" if has_codemods else ""),
        "shape.comment-policy": (hygiene["comment_ratio"] <= 0.05 and len(hygiene["unsolicited_root_markdown"]) == 0, "Low comment ratio and clean root markdown" if (hygiene["comment_ratio"] <= 0.05 and len(hygiene["unsolicited_root_markdown"]) == 0) else ""),
        "shape.module-size": (hygiene["oversized_module_count"] == 0, "No source modules exceed 800 lines" if hygiene["oversized_module_count"] == 0 else ""),
        "static.typecheck": (has_typecheck, "Type checking detected" if has_typecheck else ""),
        "static.linter": (has_linter, "Linter detected" + (" (with custom rules)" if has_custom_lint else "") if has_linter else ""),
        "static.formatter": (has_formatter, "Formatter detected" if has_formatter else ""),
        "static.import-boundaries": (has_import_boundaries, "Import/dependency boundary enforcement detected" if has_import_boundaries else ""),
        "static.dead-code": (has_dead_code, "Dead-code detection detected" if has_dead_code else ""),
        "static.security-guards": (has_security_guards, "Security/secret/license guard detected" if has_security_guards else ""),
        "test.integration-e2e": (len(integration_e2e_files) > 0, f"{len(integration_e2e_files)} integration/e2e test file(s)" if integration_e2e_files else ""),
        "test.snapshots": (len(snapshot_files) > 0, f"{len(snapshot_files)} snapshot/golden file(s)" if snapshot_files else ""),
        "test.property-fuzz": (has_pbt_fuzz, "Property-based testing or fuzzing detected" if has_pbt_fuzz else ""),
        "test.contracts-model": (has_contracts_model, "Contract/model/differential tests detected" if has_contracts_model else ""),
        "test.mutation": (has_mutation, "Mutation testing configured" if has_mutation else ""),
        "test.benchmarks": (has_benchmarks, "Benchmarks detected" if has_benchmarks else ""),
        "formal.model-checking": (has_model_checking, "TLA+/Quint/Alloy model specs detected" if has_model_checking else ""),
        "formal.proofs-smt": (has_proofs_smt, "Proof assistant / verifier / SMT detected" if has_proofs_smt else ""),
        "formal.statecharts": (has_statecharts, "Statechart definitions detected" if has_statecharts else ""),
        "runtime.feature-map": (has_feature_map, "Feature map detected" if has_feature_map else ""),
        "runtime.driver-cli": (has_driver_cli, "App driver / automation tooling detected" if has_driver_cli else ""),
        "runtime.assertions": (bool(deps & {"zod", "valibot", "arktype", "effect", "pydantic"}) or any(tok in all_manifest_text for tok in ("serde", "pydantic", "msgspec")), "Boundary schema validation library detected" if (bool(deps & {"zod", "valibot", "arktype", "effect", "pydantic"}) or any(tok in all_manifest_text for tok in ("serde", "pydantic", "msgspec"))) else ""),
        "runtime.simulation-replay": (has_simulation_replay, "Simulation or replay harness detected" if has_simulation_replay else ""),
        "runtime.observability-release": (has_observability, "Observability or feature-flag tooling detected" if has_observability else ""),
        "loop.unified-gate": (has_unified_gate, "Unified local verification command detected" if has_unified_gate else ""),
        "loop.ci-gates": (len(ci_files) > 0, f"{len(ci_files)} CI workflow file(s)" if ci_files else ""),
        "loop.hermetic-env": (has_hermetic_env, "Pinned toolchain and lockfile detected" if has_hermetic_env else ""),
        "loop.fast-incremental": (has_fast_incremental, "Affected/incremental or anti-flake test tooling detected" if has_fast_incremental else ""),
        "loop.evals": (has_evals, "Eval suite detected" if has_evals else ""),
        "judgment.minimal-prose": (0 < hygiene["agent_prose_total_lines"] <= 250, f"{hygiene['agent_prose_total_lines']} lines of agent prose" if (0 < hygiene["agent_prose_total_lines"] <= 250) else ""),
        "judgment.promotion-loop": (has_custom_lint and len(ci_files) > 0, "Custom lint rules integrated with CI" if (has_custom_lint and len(ci_files) > 0) else ""),
    }

    for cid, pillar, title in CONTROL_CATALOG:
        present, evidence = detected_flags[cid]
        controls[cid] = {
            "pillar": pillar,
            "title": title,
            "status": "active" if present else "missing",
            "evidence": evidence,
            "reason": "",
        }

    pillars_order = [
        "codebase_shape",
        "static_analysis",
        "testing",
        "formal_methods",
        "runtime",
        "feedback_loop",
        "agent_judgment",
    ]
    pillar_scores: Dict[str, Dict[str, Any]] = {}
    for pillar in pillars_order:
        items = [c for c in controls.values() if c["pillar"] == pillar]
        applicable = [c for c in items if c["status"] != "na"]
        active = [c for c in applicable if c["status"] in {"active", "ratcheted"}]
        ratio = (len(active) / len(applicable)) if applicable else 1.0
        if ratio == 0:
            level = "absent"
        elif ratio < 0.5:
            level = "basic"
        elif ratio < 0.85:
            level = "enforced"
        else:
            level = "hardened"
        pillar_scores[pillar] = {
            "active": len(active),
            "total": len(applicable),
            "level": level,
        }

    head_sha = run_git(repo, ["rev-parse", "HEAD"])
    branch = run_git(repo, ["rev-parse", "--abbrev-ref", "HEAD"])

    return {
        "schema_version": SCHEMA_VERSION,
        "scanned_at": now_iso(),
        "repo_path": str(repo),
        "git": {"head": head_sha, "branch": branch},
        "stack": {
            "languages": dict(lang_counts.most_common()),
            "package_managers": package_managers,
            "monorepo_tools": monorepo_tools,
            "surfaces": sorted(surfaces),
            "ci_files": ci_files,
            "test_file_count": len(test_files),
            "integration_e2e_file_count": len(integration_e2e_files),
            "snapshot_file_count": len(snapshot_files),
        },
        "hygiene": hygiene,
        "pillar_scores": pillar_scores,
        "controls": controls,
    }


def format_detect_markdown(report: Dict[str, Any]) -> str:
    lines: List[str] = []
    stack = report["stack"]
    hygiene = report["hygiene"]
    lines.append("# Engineering Posture Scan")
    lines.append("")
    lines.append(f"- **Repository:** `{report['repo_path']}`")
    if report["git"]["head"]:
        lines.append(f"- **Git:** `{report['git']['branch']}` @ `{report['git']['head'][:12]}`")
    langs = ", ".join(f"{k} ({v})" for k, v in stack["languages"].items()) or "none detected"
    lines.append(f"- **Languages:** {langs}")
    lines.append(f"- **Package managers:** {', '.join(stack['package_managers']) or 'none detected'}")
    lines.append(f"- **Surfaces:** {', '.join(stack['surfaces'])}")
    if stack["monorepo_tools"]:
        lines.append(f"- **Monorepo:** {', '.join(stack['monorepo_tools'])}")
    lines.append("")
    lines.append("## Pillar Summary")
    lines.append("")
    lines.append("| Pillar | Active / Total | Level |")
    lines.append("|---|---|---|")
    for pillar, score in report["pillar_scores"].items():
        lines.append(f"| `{pillar}` | {score['active']} / {score['total']} | {score['level']} |")
    lines.append("")
    lines.append("## Hygiene Snapshot")
    lines.append("")
    lines.append(f"- Source files: **{hygiene['source_file_count']}** ({hygiene['total_source_lines']} lines)")
    lines.append(f"- Tests: **{stack['test_file_count']}** total ({stack['integration_e2e_file_count']} integration/e2e, {stack['snapshot_file_count']} snapshots)")
    lines.append(f"- Comments: **{hygiene['comment_lines']}** lines ({hygiene['comment_ratio'] * 100:.1f}%)")
    lines.append(f"- TODO/FIXME markers: **{hygiene['todo_count']}**")
    lines.append(f"- Type escapes (non-test): **{hygiene['type_escape_total']}** {hygiene['type_escapes']}")
    lines.append(f"- Oversized modules (>{hygiene['oversized_module_limit']} lines): **{hygiene['oversized_module_count']}**")
    lines.append(f"- Unsolicited root markdown: **{len(hygiene['unsolicited_root_markdown'])}** {hygiene['unsolicited_root_markdown']}")
    lines.append(f"- Agent prose lines: **{hygiene['agent_prose_total_lines']}** {hygiene['agent_prose_files']}")
    lines.append("")
    lines.append("## Controls")
    lines.append("")
    lines.append("| ID | Status | Evidence |")
    lines.append("|---|---|---|")
    for cid, ctrl in report["controls"].items():
        ev = ctrl["evidence"] or ctrl["reason"] or "—"
        lines.append(f"| `{cid}` | {ctrl['status']} | {ev} |")
    return "\n".join(lines) + "\n"


def state_path(repo: Path) -> Path:
    return repo / STATE_DIR / STATE_FILE


def history_path(repo: Path) -> Path:
    return repo / STATE_DIR / HISTORY_FILE


def load_state(repo: Path) -> Dict[str, Any]:
    p = state_path(repo)
    if not p.is_file():
        raise FileNotFoundError(f"No state file at {p}. Run init-state first.")
    return json.loads(p.read_text(encoding="utf-8"))


def save_state(repo: Path, state: Dict[str, Any]) -> None:
    d = repo / STATE_DIR
    d.mkdir(parents=True, exist_ok=True)
    state_path(repo).write_text(json.dumps(state, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def append_history(repo: Path, entry: Dict[str, Any]) -> None:
    d = repo / STATE_DIR
    d.mkdir(parents=True, exist_ok=True)
    with history_path(repo).open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, sort_keys=True) + "\n")


def extract_ratchet_baselines(hygiene: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "type_escape_total": hygiene["type_escape_total"],
        "oversized_module_count": hygiene["oversized_module_count"],
        "todo_count": hygiene["todo_count"],
        "comment_lines": hygiene["comment_lines"],
        "unsolicited_root_markdown_count": len(hygiene["unsolicited_root_markdown"]),
        "agent_prose_total_lines": hygiene["agent_prose_total_lines"],
    }


def cmd_init_state(repo: Path, force: bool) -> int:
    p = state_path(repo)
    if p.exists() and not force:
        sys.stderr.write(f"State already exists at {p}. Pass --force to overwrite.\n")
        return 1
    scan = detect_repo(repo)
    state = {
        "schema_version": SCHEMA_VERSION,
        "initialized_at": scan["scanned_at"],
        "updated_at": scan["scanned_at"],
        "last_commit": scan["git"]["head"],
        "stack": scan["stack"],
        "baselines": extract_ratchet_baselines(scan["hygiene"]),
        "controls": scan["controls"],
    }
    save_state(repo, state)
    append_history(
        repo,
        {
            "event": "init",
            "timestamp": scan["scanned_at"],
            "commit": scan["git"]["head"],
            "baselines": state["baselines"],
        },
    )
    print(f"Initialized {p}")
    return 0


def compute_diff(repo: Path, saved: Dict[str, Any], current: Dict[str, Any]) -> Dict[str, Any]:
    saved_baselines = saved.get("baselines", {})
    curr_baselines = extract_ratchet_baselines(current["hygiene"])

    regressions: List[Dict[str, Any]] = []
    shrink_opportunities: List[Dict[str, Any]] = []
    metric_deltas: Dict[str, Dict[str, int]] = {}

    for key, curr_val in curr_baselines.items():
        prev_val = int(saved_baselines.get(key, curr_val))
        delta = curr_val - prev_val
        metric_deltas[key] = {"baseline": prev_val, "current": curr_val, "delta": delta}
        if delta > 0:
            regressions.append({"kind": "metric_regression", "metric": key, "baseline": prev_val, "current": curr_val, "delta": delta})
        elif delta < 0:
            shrink_opportunities.append({"metric": key, "baseline": prev_val, "current": curr_val, "delta": delta})

    saved_controls = saved.get("controls", {})
    curr_controls = current["controls"]
    lost_controls: List[Dict[str, Any]] = []
    gained_controls: List[Dict[str, Any]] = []

    for cid, s_ctrl in saved_controls.items():
        c_ctrl = curr_controls.get(cid)
        if not c_ctrl:
            continue
        if s_ctrl.get("status") == "active" and c_ctrl.get("status") == "missing":
            if not s_ctrl.get("manual_override"):
                lost_controls.append({"id": cid, "title": s_ctrl.get("title", cid)})
                regressions.append({"kind": "control_lost", "id": cid, "title": s_ctrl.get("title", cid)})
        if s_ctrl.get("status") in {"missing", "deferred"} and c_ctrl.get("status") == "active":
            gained_controls.append({"id": cid, "title": s_ctrl.get("title", cid), "evidence": c_ctrl.get("evidence", "")})

    prev_langs = set(saved.get("stack", {}).get("languages", {}).keys())
    curr_langs = set(current["stack"]["languages"].keys())
    prev_surfaces = set(saved.get("stack", {}).get("surfaces", []))
    curr_surfaces = set(current["stack"]["surfaces"])

    commits_since: Optional[int] = None
    last_commit = saved.get("last_commit")
    if last_commit and current["git"]["head"]:
        count_str = run_git(repo, ["rev-list", "--count", f"{last_commit}..HEAD"])
        if count_str and count_str.isdigit():
            commits_since = int(count_str)

    return {
        "scanned_at": current["scanned_at"],
        "last_commit": last_commit,
        "current_commit": current["git"]["head"],
        "commits_since": commits_since,
        "new_languages": sorted(curr_langs - prev_langs),
        "new_surfaces": sorted(curr_surfaces - prev_surfaces),
        "metric_deltas": metric_deltas,
        "regressions": regressions,
        "shrink_opportunities": shrink_opportunities,
        "lost_controls": lost_controls,
        "gained_controls": gained_controls,
    }


def format_diff_markdown(diff: Dict[str, Any]) -> str:
    lines = ["# Engineering Drift & Maintenance Report", ""]
    if diff["last_commit"] and diff["current_commit"]:
        c_info = f" ({diff['commits_since']} commits)" if diff["commits_since"] is not None else ""
        lines.append(f"- **Commit range:** `{diff['last_commit'][:12]}` → `{diff['current_commit'][:12]}`{c_info}")
    if diff["new_languages"]:
        lines.append(f"- **New languages detected:** {', '.join(diff['new_languages'])}")
    if diff["new_surfaces"]:
        lines.append(f"- **New app surfaces detected:** {', '.join(diff['new_surfaces'])}")
    lines.append("")
    lines.append("## Ratchet Metrics")
    lines.append("")
    lines.append("| Metric | Baseline | Current | Delta |")
    lines.append("|---|---:|---:|---:|")
    for metric, info in diff["metric_deltas"].items():
        sign = "+" if info["delta"] > 0 else ""
        lines.append(f"| `{metric}` | {info['baseline']} | {info['current']} | {sign}{info['delta']} |")
    lines.append("")
    if diff["regressions"]:
        lines.append("## Regressions")
        lines.append("")
        for reg in diff["regressions"]:
            if reg["kind"] == "metric_regression":
                lines.append(f"- `{reg['metric']}` rose from {reg['baseline']} to {reg['current']} (+{reg['delta']})")
            else:
                lines.append(f"- Active control `{reg['id']}` ({reg['title']}) is no longer detected")
        lines.append("")
    if diff["shrink_opportunities"]:
        lines.append("## Ratchet Shrink Opportunities")
        lines.append("")
        for opp in diff["shrink_opportunities"]:
            lines.append(f"- `{opp['metric']}` improved from {opp['baseline']} to {opp['current']} ({opp['delta']})")
        lines.append("")
    if diff["gained_controls"]:
        lines.append("## Newly Detected Controls")
        lines.append("")
        for g in diff["gained_controls"]:
            lines.append(f"- `{g['id']}`: {g['evidence']}")
        lines.append("")
    if not diff["regressions"] and not diff["shrink_opportunities"] and not diff["gained_controls"]:
        lines.append("No drift detected against saved baselines.")
    return "\n".join(lines) + "\n"


def cmd_check_state(repo: Path) -> int:
    try:
        saved = load_state(repo)
    except (FileNotFoundError, json.JSONDecodeError) as exc:
        sys.stderr.write(f"ERROR: {exc}\n")
        return 1

    errors: List[str] = []
    if saved.get("schema_version") != SCHEMA_VERSION:
        errors.append(f"Unsupported schema_version: {saved.get('schema_version')}")

    controls = saved.get("controls")
    if not isinstance(controls, dict):
        errors.append("Missing or invalid 'controls' object")
    else:
        for cid, ctrl in controls.items():
            if cid not in VALID_CONTROL_IDS:
                errors.append(f"Unknown control id: {cid}")
            status = ctrl.get("status")
            if status not in VALID_STATUSES:
                errors.append(f"Invalid status for {cid}: {status}")
            if status in {"deferred", "na"} and not str(ctrl.get("reason", "")).strip():
                errors.append(f"Control {cid} is '{status}' without a reason")
            if status in {"active", "ratcheted"}:
                ev = str(ctrl.get("evidence", "")).strip()
                if not ev:
                    errors.append(f"Control {cid} is '{status}' without evidence")
                elif ev.startswith("path:"):
                    target = repo / ev[len("path:"):]
                    if not target.exists():
                        errors.append(f"Control {cid} references missing path: {ev}")

    baselines = saved.get("baselines")
    if not isinstance(baselines, dict):
        errors.append("Missing 'baselines' object")
    else:
        for k, v in baselines.items():
            if not isinstance(v, int) or v < 0:
                errors.append(f"Invalid baseline value for {k}: {v}")

    if errors:
        for err in errors:
            sys.stderr.write(f"ERROR: {err}\n")
        return 1

    print(f"OK: {state_path(repo)} is valid ({len(controls)} controls)")
    return 0


def cmd_set_control(
    repo: Path,
    control_id: str,
    status: str,
    evidence: Optional[str],
    reason: Optional[str],
) -> int:
    if control_id not in VALID_CONTROL_IDS:
        sys.stderr.write(f"Unknown control id: {control_id}\n")
        return 1
    if status not in VALID_STATUSES:
        sys.stderr.write(f"Invalid status: {status}\n")
        return 1
    if status in {"deferred", "na"} and not (reason and reason.strip()):
        sys.stderr.write(f"Status '{status}' requires --reason\n")
        return 1
    if status in {"active", "ratcheted"} and not (evidence and evidence.strip()):
        sys.stderr.write(f"Status '{status}' requires --evidence\n")
        return 1

    saved = load_state(repo)
    ctrl = saved.setdefault("controls", {}).get(control_id, {})
    ctrl["status"] = status
    if evidence is not None:
        ctrl["evidence"] = evidence
    if reason is not None:
        ctrl["reason"] = reason
    if status in {"active", "ratcheted"}:
        ctrl["manual_override"] = True
    saved["controls"][control_id] = ctrl
    saved["updated_at"] = now_iso()
    save_state(repo, saved)
    print(f"Updated {control_id} -> {status}")
    return 0


def cmd_update_state(repo: Path, summary: str, allow_regression: bool) -> int:
    saved = load_state(repo)
    current = detect_repo(repo)
    diff = compute_diff(repo, saved, current)

    metric_regs = [r for r in diff["regressions"] if r["kind"] == "metric_regression"]
    if metric_regs and not allow_regression:
        sys.stderr.write("Refusing to raise ratchet baselines without --allow-regression:\n")
        for r in metric_regs:
            sys.stderr.write(f"  - {r['metric']}: {r['baseline']} -> {r['current']} (+{r['delta']})\n")
        return 1

    new_baselines = dict(saved.get("baselines", {}))
    curr_baselines = extract_ratchet_baselines(current["hygiene"])
    for k, curr_val in curr_baselines.items():
        prev_val = int(new_baselines.get(k, curr_val))
        new_baselines[k] = curr_val if allow_regression else min(prev_val, curr_val)

    merged_controls = dict(saved.get("controls", {}))
    for cid, c_ctrl in current["controls"].items():
        prev = merged_controls.get(cid)
        if not prev:
            merged_controls[cid] = c_ctrl
        elif prev.get("status") in {"deferred", "na"} and c_ctrl["status"] == "missing":
            continue
        elif prev.get("manual_override") and prev.get("status") in {"active", "ratcheted"}:
            continue
        else:
            merged_controls[cid] = c_ctrl

    saved["updated_at"] = current["scanned_at"]
    saved["last_commit"] = current["git"]["head"]
    saved["stack"] = current["stack"]
    saved["baselines"] = new_baselines
    saved["controls"] = merged_controls
    save_state(repo, saved)
    append_history(
        repo,
        {
            "event": "maintenance",
            "timestamp": current["scanned_at"],
            "commit": current["git"]["head"],
            "summary": summary or "Updated engineering baselines and controls",
            "baselines": new_baselines,
            "shrunk": diff["shrink_opportunities"],
        },
    )
    print(f"Updated {state_path(repo)}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Good Engineering deterministic scanner and state manager")
    sub = parser.add_subparsers(dest="command", required=True)

    p_detect = sub.add_parser("detect", help="Scan a repository and report engineering posture")
    p_detect.add_argument("repo", type=Path, help="Path to repository root")
    p_detect.add_argument("--format", choices=("md", "json"), default="md")

    p_init = sub.add_parser("init-state", help="Create .good-engineering/state.json from current scan")
    p_init.add_argument("repo", type=Path)
    p_init.add_argument("--force", action="store_true")

    p_diff = sub.add_parser("diff-state", help="Compare current repository scan against saved state")
    p_diff.add_argument("repo", type=Path)
    p_diff.add_argument("--format", choices=("md", "json"), default="md")
    p_diff.add_argument("--strict", action="store_true", help="Exit non-zero if any regression is found")

    p_check = sub.add_parser("check-state", help="Validate .good-engineering/state.json integrity")
    p_check.add_argument("repo", type=Path)

    p_set = sub.add_parser("set-control", help="Set status, evidence, or reason for a control")
    p_set.add_argument("repo", type=Path)
    p_set.add_argument("--id", required=True)
    p_set.add_argument("--status", required=True, choices=sorted(VALID_STATUSES))
    p_set.add_argument("--evidence")
    p_set.add_argument("--reason")

    p_upd = sub.add_parser("update-state", help="Re-scan, shrink baselines, and stamp updated state")
    p_upd.add_argument("repo", type=Path)
    p_upd.add_argument("--summary", default="")
    p_upd.add_argument("--allow-regression", action="store_true")

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    repo: Path = args.repo.resolve()
    if not repo.is_dir():
        sys.stderr.write(f"Repository path does not exist: {repo}\n")
        return 1

    if args.command == "detect":
        report = detect_repo(repo)
        if args.format == "json":
            print(json.dumps(report, indent=2, sort_keys=True))
        else:
            print(format_detect_markdown(report), end="")
        return 0

    if args.command == "init-state":
        return cmd_init_state(repo, args.force)

    if args.command == "diff-state":
        saved = load_state(repo)
        current = detect_repo(repo)
        diff = compute_diff(repo, saved, current)
        if args.format == "json":
            print(json.dumps(diff, indent=2, sort_keys=True))
        else:
            print(format_diff_markdown(diff), end="")
        if args.strict and diff["regressions"]:
            return 1
        return 0

    if args.command == "check-state":
        return cmd_check_state(repo)

    if args.command == "set-control":
        return cmd_set_control(repo, args.id, args.status, args.evidence, args.reason)

    if args.command == "update-state":
        return cmd_update_state(repo, args.summary, args.allow_regression)

    return 1


if __name__ == "__main__":
    sys.exit(main())
