"""Filesystem, git and text helpers that never raise on unreadable input."""

from __future__ import annotations

import datetime as dt
import json
import os
import re
import subprocess
from pathlib import Path
from typing import Any, Iterable

from .catalog import (
    IGNORE_DIRS,
    INTEGRATION_E2E_PATTERNS,
    SNAPSHOT_PATTERNS,
    TEST_FILE_PATTERNS,
    VISIBLE_DOT_DIRS,
)


def now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def run_git(repo: Path, args: list[str]) -> str | None:
    try:
        proc = subprocess.run(
            ["git", *args],
            cwd=str(repo),
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return proc.stdout.strip() if proc.returncode == 0 else None


def safe_read_text(path: Path, max_bytes: int = 512_000) -> str:
    try:
        if path.stat().st_size > max_bytes:
            with path.open("rb") as fh:
                return fh.read(max_bytes).decode("utf-8", errors="ignore")
        return path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return ""


def parse_json_object(raw: str) -> dict[str, Any]:
    """Parse JSON or JSONC (comments, trailing commas); anything else yields {}."""
    for candidate in (raw, _strip_jsonc(raw)):
        try:
            data = json.loads(candidate)
        except (json.JSONDecodeError, RecursionError):
            continue
        return data if isinstance(data, dict) else {}
    return {}


def _strip_jsonc(raw: str) -> str:
    cleaned = re.sub(r"//.*", "", raw)
    cleaned = re.sub(r"/\*.*?\*/", "", cleaned, flags=re.S)
    return re.sub(r",\s*([}\]])", r"\1", cleaned)


def safe_read_json(path: Path) -> dict[str, Any]:
    raw = safe_read_text(path)
    return parse_json_object(raw) if raw else {}


def walk_repo(repo: Path) -> list[Path]:
    files: list[Path] = []
    for root, dirs, filenames in os.walk(repo):
        dirs[:] = [d for d in sorted(dirs) if d not in IGNORE_DIRS and (not d.startswith(".") or d in VISIBLE_DOT_DIRS)]
        root_path = Path(root)
        files.extend(root_path / name for name in sorted(filenames))
    return files


def rel_posix(path: Path, repo: Path) -> str:
    return path.relative_to(repo).as_posix()


def is_test_file(rel: str) -> bool:
    return any(p.search(rel) for p in TEST_FILE_PATTERNS)


def is_integration_or_e2e(rel: str) -> bool:
    return any(p.search(rel) for p in INTEGRATION_E2E_PATTERNS)


def is_snapshot_file(rel: str) -> bool:
    return any(p.search(rel) for p in SNAPSHOT_PATTERNS)


def mentions(text: str, tokens: Iterable[str]) -> bool:
    """True when a token appears without a letter or digit touching it, so "pact" does not match "impact"."""
    return any(re.search(r"(?<![A-Za-z0-9])" + re.escape(tok) + r"(?![A-Za-z0-9])", text) for tok in tokens)


def any_path(paths: Iterable[str], pattern: str) -> bool:
    regex = re.compile(pattern, re.I)
    return any(regex.search(p) for p in paths)
