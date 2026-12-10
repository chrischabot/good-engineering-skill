"""Static tables: languages, file patterns, the control catalog and state file names."""

from __future__ import annotations

import re

STATE_DIR = ".good-engineering"
STATE_FILE = "state.json"
HISTORY_FILE = "history.jsonl"
SCHEMA_VERSION = 1
MODULE_SIZE_LIMIT = 800
AGENT_PROSE_LIMIT = 250
COMMENT_RATIO_LIMIT = 0.05

IGNORE_DIRS = frozenset(
    {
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
        ".hypothesis",
        "coverage",
        "vendor",
        "Pods",
        ".build",
        ".gradle",
        "bin",
        "obj",
        STATE_DIR,
        ".idea",
        ".vscode",
    }
)

VISIBLE_DOT_DIRS = frozenset({".github", ".devcontainer", ".cursor", ".agents", ".claude"})

LANGUAGE_EXTENSIONS = {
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

HASH_COMMENT_LANGUAGES = frozenset({"python", "ruby", "elixir"})

TEST_FILE_PATTERNS = (
    re.compile(r"(^|/)(tests?|__tests__|spec|specs|e2e|integration|journeys)/", re.I),
    re.compile(r"\.(test|spec|e2e)\.[^.]+$", re.I),
    re.compile(r"_test\.(go|py|rs)$", re.I),
    re.compile(r"(^|/)test_[^/]+\.py$", re.I),
    re.compile(r"Tests?\.(java|kt|swift|cs)$"),
)

INTEGRATION_E2E_PATTERNS = (
    re.compile(r"(^|/)(e2e|integration|journeys|acceptance|contract|smoke|scenarios)/", re.I),
    re.compile(r"\.(e2e|integration|contract|journey)\.[^.]+$", re.I),
)

SNAPSHOT_PATTERNS = (
    re.compile(r"\.(snap|snapshot|golden|approved)\b", re.I),
    re.compile(r"(^|/)(__snapshots__|snapshots|goldens)/", re.I),
)

NON_EVIDENCE_DIRS = re.compile(r"(^|/)(templates?|fixtures?|examples?|testdata)/", re.I)

ALLOWED_ROOT_MARKDOWN = frozenset(
    {
        "README.md",
        "CHANGELOG.md",
        "CONTRIBUTING.md",
        "SECURITY.md",
        "CODE_OF_CONDUCT.md",
        "LICENSE.md",
        "AGENTS.md",
        "CLAUDE.md",
    }
)

AGENT_PROSE_FILES = ("AGENTS.md", "CLAUDE.md", ".github/copilot-instructions.md")

PILLARS = (
    "codebase_shape",
    "static_analysis",
    "testing",
    "formal_methods",
    "runtime",
    "feedback_loop",
    "agent_judgment",
)

CONTROL_CATALOG = (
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
)

VALID_CONTROL_IDS = frozenset(cid for cid, _, _ in CONTROL_CATALOG)
VALID_STATUSES = frozenset({"active", "ratcheted", "deferred", "na", "missing"})
SATISFIED_STATUSES = frozenset({"active", "ratcheted"})
EXEMPT_STATUSES = frozenset({"deferred", "na"})
