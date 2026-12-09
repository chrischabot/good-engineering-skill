#!/usr/bin/env python3
"""Reference shrink-only baseline ratchet check.

Adapt `measure_counts(repo)` to count any project-specific debt metric per file
(type escapes, oversized files, disallowed calls, legacy API usages, etc.).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Dict


def measure_counts(repo: Path) -> Dict[str, int]:
    """Return {relative_path: violation_count} for all files with count > 0."""
    # Replace this stub with the project's deterministic measurement logic.
    _ = repo
    return {}


def main() -> int:
    parser = argparse.ArgumentParser(description="Shrink-only metric ratchet")
    parser.add_argument("--repo", type=Path, default=Path("."))
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--update-baseline", action="store_true", help="Shrink baseline to current counts")
    args = parser.parse_args()

    current = {k: v for k, v in sorted(measure_counts(args.repo.resolve()).items()) if v > 0}

    if not args.baseline.exists():
        if args.update_baseline:
            args.baseline.parent.mkdir(parents=True, exist_ok=True)
            args.baseline.write_text(json.dumps(current, indent=2, sort_keys=True) + "\n", encoding="utf-8")
            print(f"Created baseline at {args.baseline} ({sum(current.values())} total across {len(current)} files)")
            return 0
        sys.stderr.write(f"Baseline file missing: {args.baseline}. Run with --update-baseline to initialize.\n")
        return 1

    baseline: Dict[str, int] = json.loads(args.baseline.read_text(encoding="utf-8"))
    regressions = []
    for rel, count in current.items():
        allowed = baseline.get(rel, 0)
        if count > allowed:
            regressions.append((rel, allowed, count))

    if regressions:
        sys.stderr.write("Ratchet check failed (violations increased above baseline):\n")
        for rel, allowed, count in regressions:
            sys.stderr.write(f"  {rel}: allowed {allowed}, found {count} (+{count - allowed})\n")
        return 1

    improvements = []
    for rel, allowed in baseline.items():
        count = current.get(rel, 0)
        if count < allowed:
            improvements.append((rel, allowed, count))

    if args.update_baseline:
        args.baseline.write_text(json.dumps(current, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(f"Shrunk baseline at {args.baseline}: {sum(baseline.values())} -> {sum(current.values())}")
        return 0

    if improvements:
        print(f"OK (baseline can shrink in {len(improvements)} file(s); run with --update-baseline to lock in):")
        for rel, allowed, count in improvements[:10]:
            print(f"  {rel}: {allowed} -> {count}")
    else:
        print(f"OK ({sum(current.values())} total within baseline)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
