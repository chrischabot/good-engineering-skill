"""Gather the facts about a repository that every control detector reads."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from .catalog import LANGUAGE_EXTENSIONS, NON_EVIDENCE_DIRS
from .fsutil import (
    is_integration_or_e2e,
    is_snapshot_file,
    is_test_file,
    mentions,
    rel_posix,
    safe_read_json,
    safe_read_text,
    walk_repo,
)

MANIFEST_NAMES = (
    "Cargo.toml",
    "go.mod",
    "pyproject.toml",
    "setup.cfg",
    "mypy.ini",
    "pyrightconfig.json",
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
)

PACKAGE_MANAGER_MARKERS = (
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
)

CI_FILES = frozenset(
    {".gitlab-ci.yml", ".circleci/config.yml", "Jenkinsfile", "buildkite.yml", ".buildkite/pipeline.yml"}
)
GATE_SCRIPTS = ("scripts/ready.sh", "scripts/ready.ts", "scripts/ready.py", "scripts/check.sh", "scripts/check.ts")
API_SPEC_SUFFIXES = (".proto", "openapi.yaml", "openapi.yml", "openapi.json")


@dataclass
class RepoFacts:
    repo: Path
    rel_files: list[str] = field(default_factory=list)
    rel_set: set[str] = field(default_factory=set)
    evidence_paths: list[str] = field(default_factory=list)
    lang_counts: Counter[str] = field(default_factory=Counter)
    source_files: list[tuple[Path, str, str]] = field(default_factory=list)
    test_files: list[str] = field(default_factory=list)
    integration_e2e_files: list[str] = field(default_factory=list)
    snapshot_files: list[str] = field(default_factory=list)
    deps: set[str] = field(default_factory=set)
    scripts: dict[str, str] = field(default_factory=dict)
    has_workspaces: bool = False
    has_bin: bool = False
    manifests: dict[str, str] = field(default_factory=dict)
    manifest_text: str = ""
    ci_files: list[str] = field(default_factory=list)
    automation: str = ""
    ts_strict: bool = False
    package_managers: list[str] = field(default_factory=list)
    monorepo_tools: list[str] = field(default_factory=list)
    surfaces: list[str] = field(default_factory=list)


def _classify_files(facts: RepoFacts, all_files: list[Path]) -> None:
    for path, rel in zip(all_files, facts.rel_files):
        lang = LANGUAGE_EXTENSIONS.get(path.suffix.lower())
        if lang:
            facts.lang_counts[lang] += 1
            facts.source_files.append((path, rel, lang))
            if is_test_file(rel):
                facts.test_files.append(rel)
            if is_integration_or_e2e(rel):
                facts.integration_e2e_files.append(rel)
        if is_snapshot_file(rel):
            facts.snapshot_files.append(rel)


def _read_package_json(facts: RepoFacts) -> None:
    root = safe_read_json(facts.repo / "package.json")
    for key in ("dependencies", "devDependencies", "peerDependencies", "optionalDependencies"):
        section = root.get(key)
        if isinstance(section, dict):
            facts.deps.update(str(k) for k in section)
    if isinstance(root.get("scripts"), dict):
        facts.scripts = {str(k): str(v) for k, v in root["scripts"].items()}
    facts.has_workspaces = "workspaces" in root
    facts.has_bin = "bin" in root
    for rel in facts.rel_files:
        if rel.endswith("/package.json") and rel.count("/") <= 3:
            data = safe_read_json(facts.repo / rel)
            for key in ("dependencies", "devDependencies"):
                section = data.get(key)
                if isinstance(section, dict):
                    facts.deps.update(str(k) for k in section)


def _read_manifests_and_ci(facts: RepoFacts) -> None:
    for name in MANIFEST_NAMES:
        p = facts.repo / name
        if p.is_file():
            facts.manifests[name] = safe_read_text(p)
    facts.manifest_text = "\n".join(facts.manifests.values()).lower()
    facts.ci_files = [
        r
        for r in facts.rel_files
        if (r.startswith(".github/workflows/") and r.endswith((".yml", ".yaml"))) or r in CI_FILES
    ]
    gate_files = [g for g in GATE_SCRIPTS if g in facts.rel_set]
    ci_text = "\n".join(safe_read_text(facts.repo / f) for f in [*facts.ci_files, *gate_files]).lower()
    script_text = " ".join(facts.scripts.values()).lower()
    facts.automation = "\n".join([facts.manifest_text, ci_text, script_text])
    tsconfig = safe_read_json(facts.repo / "tsconfig.json")
    opts = tsconfig.get("compilerOptions")
    facts.ts_strict = isinstance(opts, dict) and bool(opts.get("strict"))


def _package_managers(facts: RepoFacts) -> list[str]:
    found: list[str] = []
    for marker, pm in PACKAGE_MANAGER_MARKERS:
        if marker in facts.rel_set and pm not in found:
            found.append(pm)
    return found


def _monorepo_tools(facts: RepoFacts) -> list[str]:
    checks = (
        ("js-workspaces", facts.has_workspaces or "pnpm-workspace.yaml" in facts.rel_set),
        ("turborepo", "turbo.json" in facts.rel_set),
        ("nx", "nx.json" in facts.rel_set),
        ("bazel", bool(facts.rel_set & {"WORKSPACE", "WORKSPACE.bazel", "MODULE.bazel"})),
        ("cargo-workspace", "[workspace]" in facts.manifests.get("Cargo.toml", "")),
        ("go-workspace", "go.work" in facts.rel_set),
    )
    return [name for name, present in checks if present]


def _surfaces(facts: RepoFacts) -> list[str]:
    deps, rels, text = facts.deps, facts.rel_files, facts.manifest_text
    web = deps & {"react", "vue", "svelte", "solid-js", "next", "nuxt", "astro", "@angular/core", "vite", "@effect/ui"}
    desktop = deps & {"electron", "@tauri-apps/api", "@tauri-apps/cli"} or any("src-tauri/" in r for r in rels)
    mobile = deps & {"react-native", "expo"} or any(
        r.endswith(".xcodeproj") or r.startswith(("ios/", "android/")) for r in rels
    )
    backend = (
        deps & {"express", "fastify", "hono", "koa", "@nestjs/core", "elysia", "@trpc/server"}
        or mentions(text, ("axum", "actix-web", "fastapi", "django", "flask", "gin-gonic", "spring-boot", "ktor"))
        or any(r.endswith(API_SPEC_SUFFIXES) for r in rels)
    )
    cli = (
        facts.has_bin
        or any(r.startswith("cmd/") for r in rels)
        or mentions(text, ("clap", "cobra", "click", "typer", "commander", "yargs"))
    )
    found = [
        name
        for name, present in (
            ("backend-api", backend),
            ("cli", cli),
            ("desktop", desktop),
            ("mobile", mobile),
            ("web", web),
        )
        if present
    ]
    return found or ["library"]


def gather_facts(repo: Path) -> RepoFacts:
    all_files = walk_repo(repo)
    facts = RepoFacts(repo=repo)
    facts.rel_files = [rel_posix(p, repo) for p in all_files]
    facts.rel_set = set(facts.rel_files)
    facts.evidence_paths = [r for r in facts.rel_files if not NON_EVIDENCE_DIRS.search(r)]
    _classify_files(facts, all_files)
    _read_package_json(facts)
    _read_manifests_and_ci(facts)
    facts.package_managers = _package_managers(facts)
    facts.monorepo_tools = _monorepo_tools(facts)
    facts.surfaces = _surfaces(facts)
    return facts
