"""Command-line interface for the scanner and state manager."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .catalog import VALID_STATUSES
from .detect import detect_repo
from .render import format_detect_markdown, format_diff_markdown
from .state import (
    cmd_check_state,
    cmd_init_state,
    cmd_set_control,
    cmd_update_state,
    compute_diff,
    load_state,
    overlay_state,
    state_path,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Good Engineering deterministic scanner and state manager")
    sub = parser.add_subparsers(dest="command", required=True)

    p_detect = sub.add_parser("detect", help="Scan a repository and report engineering posture")
    p_detect.add_argument("repo", type=Path, help="Path to repository root")
    p_detect.add_argument("--format", choices=("md", "json"), default="md")
    p_detect.add_argument("--raw", action="store_true", help="Ignore .good-engineering/state.json statuses")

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


def run_detect(repo: Path, fmt: str, raw: bool) -> int:
    report = detect_repo(repo)
    if not raw and state_path(repo).is_file():
        report = overlay_state(report, load_state(repo))
    if fmt == "json":
        print(json.dumps(report, indent=2, sort_keys=True))
    else:
        print(format_detect_markdown(report), end="")
    return 0


def run_diff(repo: Path, fmt: str, strict: bool) -> int:
    diff = compute_diff(repo, load_state(repo), detect_repo(repo))
    if fmt == "json":
        print(json.dumps(diff, indent=2, sort_keys=True))
    else:
        print(format_diff_markdown(diff), end="")
    return 1 if strict and diff["regressions"] else 0


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    repo: Path = args.repo.resolve()
    if not repo.is_dir():
        sys.stderr.write(f"Repository path does not exist: {repo}\n")
        return 1

    if args.command == "detect":
        return run_detect(repo, args.format, args.raw)
    if args.command == "init-state":
        return cmd_init_state(repo, args.force)
    if args.command == "diff-state":
        return run_diff(repo, args.format, args.strict)
    if args.command == "check-state":
        return cmd_check_state(repo)
    if args.command == "set-control":
        return cmd_set_control(repo, args.id, args.status, args.evidence, args.reason)
    if args.command == "update-state":
        return cmd_update_state(repo, args.summary, args.allow_regression)
    return 1
