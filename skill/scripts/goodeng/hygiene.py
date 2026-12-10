"""Quantitative hygiene counts that feed the shrink-only ratchets."""

from __future__ import annotations

import re
from collections import Counter
from pathlib import Path
from typing import Any

from .catalog import (
    AGENT_PROSE_FILES,
    ALLOWED_ROOT_MARKDOWN,
    HASH_COMMENT_LANGUAGES,
    MODULE_SIZE_LIMIT,
)
from .fsutil import is_test_file, safe_read_text

RE_TODO = re.compile(r"(?:#|//|/\*|\*)\s*(?:TODO|FIXME|HACK|XXX)\b")

TYPE_ESCAPE_PATTERNS = {
    "typescript": (
        ("ts_any", re.compile(r"(:\s*any\b|\bas\s+any\b|<any>)")),
        ("ts_ignore", re.compile(r"@ts-ignore\b")),
        ("ts_expect_error", re.compile(r"@ts-expect-error\b")),
        ("ts_double_cast", re.compile(r"\bas\s+unknown\s+as\b")),
    ),
    "python": (
        ("py_type_ignore", re.compile(r"#\s*type:\s*ignore\b")),
        ("py_any", re.compile(r"(:\s*Any\b|->\s*Any\b)")),
    ),
    "rust": (
        ("rust_unsafe", re.compile(r"\bunsafe\s*\{")),
        ("rust_unwrap", re.compile(r"\.unwrap\(\)")),
    ),
    "go": (("go_nolint", re.compile(r"//\s*nolint\b")),),
}
TYPE_ESCAPE_PATTERNS["javascript"] = TYPE_ESCAPE_PATTERNS["typescript"]

SRC_DOC_PREFIXES = ("src/", "lib/", "app/", "internal/", "cmd/")


def count_comment_lines(lines: list[str], lang: str) -> int:
    count = 0
    in_block = False
    for line in lines:
        s = line.strip()
        if not s:
            continue
        if lang in HASH_COMMENT_LANGUAGES:
            count += s.startswith("#") and not s.startswith("#!")
        elif in_block:
            count += 1
            in_block = "*/" not in s
        elif s.startswith("//"):
            count += 1
        elif s.startswith("/*"):
            count += 1
            in_block = "*/" not in s
    return count


def count_todo_markers(lines: list[str]) -> int:
    return sum(1 for line in lines if RE_TODO.search(line))


def count_type_escapes(text: str, lang: str) -> Counter[str]:
    found: Counter[str] = Counter()
    for name, pattern in TYPE_ESCAPE_PATTERNS.get(lang, ()):
        found[name] += len(pattern.findall(text))
    return found


def agent_prose_files(repo: Path, rel_files: list[str]) -> dict[str, int]:
    prose: dict[str, int] = {}
    for candidate in AGENT_PROSE_FILES:
        p = repo / candidate
        if p.is_file():
            prose[candidate] = len(safe_read_text(p).splitlines())
    for rel in rel_files:
        if rel.startswith(".cursor/rules/") and rel.endswith((".mdc", ".md")):
            prose[rel] = len(safe_read_text(repo / rel).splitlines())
    return prose


def analyze_source_hygiene(
    repo: Path,
    source_files: list[tuple[Path, str, str]],
    rel_files: list[str],
    module_size_limit: int = MODULE_SIZE_LIMIT,
) -> dict[str, Any]:
    total_lines = 0
    comment_lines = 0
    todo_count = 0
    oversized: list[dict[str, Any]] = []
    escapes: Counter[str] = Counter()

    for path, rel, lang in source_files:
        text = safe_read_text(path)
        if not text:
            continue
        lines = text.splitlines()
        total_lines += len(lines)
        comment_lines += count_comment_lines(lines, lang)
        if is_test_file(rel):
            continue
        todo_count += count_todo_markers(lines)
        escapes.update(count_type_escapes(text, lang))
        if len(lines) > module_size_limit:
            oversized.append({"path": rel, "lines": len(lines)})

    oversized.sort(key=lambda item: (-item["lines"], item["path"]))
    prose = agent_prose_files(repo, rel_files)

    return {
        "source_file_count": len(source_files),
        "total_source_lines": total_lines,
        "comment_lines": comment_lines,
        "comment_ratio": round(comment_lines / total_lines, 4) if total_lines else 0.0,
        "todo_count": todo_count,
        "oversized_module_limit": module_size_limit,
        "oversized_module_count": len(oversized),
        "oversized_modules": oversized[:25],
        "type_escape_total": sum(escapes.values()),
        "type_escapes": dict(sorted(escapes.items())),
        "unsolicited_root_markdown": sorted(
            rel for rel in rel_files if "/" not in rel and rel.endswith(".md") and rel not in ALLOWED_ROOT_MARKDOWN
        ),
        "src_markdown": sorted(
            rel
            for rel in rel_files
            if rel.endswith(".md") and rel.startswith(SRC_DOC_PREFIXES) and not rel.endswith("/README.md")
        ),
        "agent_prose_files": prose,
        "agent_prose_total_lines": sum(prose.values()),
    }
