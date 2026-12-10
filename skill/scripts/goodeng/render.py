"""Markdown renderings of a posture scan and a drift report."""

from __future__ import annotations

from typing import Any


def _stack_lines(report: dict[str, Any]) -> list[str]:
    stack = report["stack"]
    langs = ", ".join(f"{k} ({v})" for k, v in stack["languages"].items()) or "none detected"
    lines = [f"- **Repository:** `{report['repo_path']}`"]
    if report["git"]["head"]:
        lines.append(f"- **Git:** `{report['git']['branch']}` @ `{report['git']['head'][:12]}`")
    lines.append(f"- **Languages:** {langs}")
    lines.append(f"- **Package managers:** {', '.join(stack['package_managers']) or 'none detected'}")
    lines.append(f"- **Surfaces:** {', '.join(stack['surfaces'])}")
    if stack["monorepo_tools"]:
        lines.append(f"- **Monorepo:** {', '.join(stack['monorepo_tools'])}")
    if report.get("state_overlay"):
        lines.append(
            "- **Statuses:** merged with `.good-engineering/state.json` (recorded `na`, `deferred` and verified "
            "controls); pass `--raw` for detection alone"
        )
    return lines


def _hygiene_lines(report: dict[str, Any]) -> list[str]:
    stack, h = report["stack"], report["hygiene"]
    return [
        f"- Source files: **{h['source_file_count']}** ({h['total_source_lines']} lines)",
        f"- Tests: **{stack['test_file_count']}** total ({stack['integration_e2e_file_count']} integration/e2e, "
        f"{stack['snapshot_file_count']} snapshots)",
        f"- Comments: **{h['comment_lines']}** lines ({h['comment_ratio'] * 100:.1f}%)",
        f"- TODO/FIXME markers: **{h['todo_count']}**",
        f"- Type escapes (non-test): **{h['type_escape_total']}** {h['type_escapes']}",
        f"- Oversized modules (>{h['oversized_module_limit']} lines): **{h['oversized_module_count']}**",
        f"- Unsolicited root markdown: **{len(h['unsolicited_root_markdown'])}** {h['unsolicited_root_markdown']}",
        f"- Agent prose lines: **{h['agent_prose_total_lines']}** {h['agent_prose_files']}",
    ]


def format_detect_markdown(report: dict[str, Any]) -> str:
    lines = ["# Engineering Posture Scan", "", *_stack_lines(report), ""]
    lines += ["## Pillar Summary", "", "| Pillar | Active / Applicable | Level |", "|---|---|---|"]
    for pillar, score in report["pillar_scores"].items():
        lines.append(f"| `{pillar}` | {score['active']} / {score['total']} | {score['level']} |")
    lines += ["", "## Hygiene Snapshot", "", *_hygiene_lines(report), ""]
    lines += ["## Controls", "", "| ID | Status | Evidence or reason |", "|---|---|---|"]
    for cid, ctrl in report["controls"].items():
        detail = ctrl.get("evidence") or ctrl.get("reason") or "-"
        lines.append(f"| `{cid}` | {ctrl['status']} | {detail} |")
    return "\n".join(lines) + "\n"


def _diff_header(diff: dict[str, Any]) -> list[str]:
    lines: list[str] = []
    if diff["last_commit"] and diff["current_commit"]:
        count = f" ({diff['commits_since']} commits)" if diff["commits_since"] is not None else ""
        lines.append(f"- **Commit range:** `{diff['last_commit'][:12]}` -> `{diff['current_commit'][:12]}`{count}")
    if diff["new_languages"]:
        lines.append(f"- **New languages detected:** {', '.join(diff['new_languages'])}")
    if diff["new_surfaces"]:
        lines.append(f"- **New app surfaces detected:** {', '.join(diff['new_surfaces'])}")
    return [*lines, ""] if lines else []


def _regression_line(reg: dict[str, Any]) -> str:
    if reg["kind"] == "metric_regression":
        return f"- `{reg['metric']}` rose from {reg['baseline']} to {reg['current']} (+{reg['delta']})"
    return f"- Active control `{reg['id']}` ({reg['title']}) is no longer detected"


def _section(title: str, items: list[str]) -> list[str]:
    return [f"## {title}", "", *items, ""] if items else []


def format_diff_markdown(diff: dict[str, Any]) -> str:
    lines = ["# Engineering Drift & Maintenance Report", "", *_diff_header(diff)]
    lines += ["## Ratchet Metrics", "", "| Metric | Baseline | Current | Delta |", "|---|---:|---:|---:|"]
    for metric, info in diff["metric_deltas"].items():
        sign = "+" if info["delta"] > 0 else ""
        lines.append(f"| `{metric}` | {info['baseline']} | {info['current']} | {sign}{info['delta']} |")
    lines.append("")
    lines += _section("Regressions", [_regression_line(r) for r in diff["regressions"]])
    lines += _section(
        "Ratchet Shrink Opportunities",
        [
            f"- `{o['metric']}` improved from {o['baseline']} to {o['current']} ({o['delta']})"
            for o in diff["shrink_opportunities"]
        ],
    )
    lines += _section("Newly Detected Controls", [f"- `{g['id']}`: {g['evidence']}" for g in diff["gained_controls"]])
    if not (diff["regressions"] or diff["shrink_opportunities"] or diff["gained_controls"]):
        lines.append("No drift detected against saved baselines.")
    return "\n".join(lines) + "\n"
