#!/usr/bin/env python3
"""Custom rule: code under skill/ may import only the Python 3.8 standard library.

The README promises that the scanner runs on a bare Python 3.8 with nothing installed.
This rule turns that promise into a check, so a convenient third-party import or a
module added to the standard library after 3.8 fails the gate with a fix in the message.
"""

from __future__ import annotations

import ast
import sys
from pathlib import Path

LOCAL_PACKAGES = frozenset({"goodeng", "__future__"})
NEWER_THAN_PY38 = frozenset({"graphlib", "tomllib", "zoneinfo"})


def imported_modules(tree: ast.AST) -> list[tuple[int, str]]:
    found: list[tuple[int, str]] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found.extend((node.lineno, alias.name) for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            found.append((node.lineno, node.module))
    return found


def check_file(path: Path) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    problems: list[str] = []
    for lineno, module in imported_modules(tree):
        top = module.split(".")[0]
        if top in LOCAL_PACKAGES:
            continue
        if top in NEWER_THAN_PY38:
            problems.append(
                f"{path}:{lineno}: '{module}' joined the standard library after Python 3.8. "
                "The scanner supports 3.8, so use an older module or guard the import with a fallback."
            )
        elif top not in sys.stdlib_module_names:
            problems.append(
                f"{path}:{lineno}: '{module}' is not in the standard library. The scanner must run with "
                "nothing installed; reimplement it with the standard library or move the code out of skill/."
            )
    return problems


def python_files(targets: list[Path]) -> list[Path]:
    files: list[Path] = []
    for target in targets:
        files.extend([target] if target.is_file() else sorted(target.rglob("*.py")))
    return files


def main(argv: list[str]) -> int:
    targets = [Path(a) for a in argv] or [Path("skill")]
    problems = [p for f in python_files(targets) for p in check_file(f)]
    for problem in problems:
        print(problem, file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
