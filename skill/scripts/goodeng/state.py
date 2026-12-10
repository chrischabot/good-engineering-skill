"""The .good-engineering state file: baselines, control statuses, drift and the shrink-only ratchet."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from .catalog import (
    EXEMPT_STATUSES,
    HISTORY_FILE,
    SATISFIED_STATUSES,
    SCHEMA_VERSION,
    STATE_DIR,
    STATE_FILE,
    VALID_CONTROL_IDS,
    VALID_STATUSES,
)
from .detect import detect_repo, score_pillars
from .fsutil import now_iso, run_git


def state_path(repo: Path) -> Path:
    return repo / STATE_DIR / STATE_FILE


def history_path(repo: Path) -> Path:
    return repo / STATE_DIR / HISTORY_FILE


def load_state(repo: Path) -> dict[str, Any]:
    p = state_path(repo)
    if not p.is_file():
        raise FileNotFoundError(f"No state file at {p}. Run init-state first.")
    data = json.loads(p.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{p} does not hold a JSON object")
    return data


def save_state(repo: Path, state: dict[str, Any]) -> None:
    (repo / STATE_DIR).mkdir(parents=True, exist_ok=True)
    state_path(repo).write_text(json.dumps(state, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def append_history(repo: Path, entry: dict[str, Any]) -> None:
    (repo / STATE_DIR).mkdir(parents=True, exist_ok=True)
    with history_path(repo).open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, sort_keys=True) + "\n")


def extract_ratchet_baselines(hygiene: dict[str, Any]) -> dict[str, int]:
    return {
        "type_escape_total": hygiene["type_escape_total"],
        "oversized_module_count": hygiene["oversized_module_count"],
        "todo_count": hygiene["todo_count"],
        "comment_lines": hygiene["comment_lines"],
        "unsolicited_root_markdown_count": len(hygiene["unsolicited_root_markdown"]),
        "agent_prose_total_lines": hygiene["agent_prose_total_lines"],
    }


def ratchet_baselines(saved: dict[str, int], current: dict[str, int], allow_regression: bool) -> dict[str, int]:
    """Baselines only move down unless a regression is explicitly allowed."""
    merged = dict(saved)
    for key, value in current.items():
        merged[key] = value if allow_regression else min(int(saved.get(key, value)), value)
    return merged


def keeps_saved(prev: dict[str, Any], current: dict[str, Any]) -> bool:
    if prev.get("status") in EXEMPT_STATUSES and current.get("status") == "missing":
        return True
    return bool(prev.get("manual_override")) and prev.get("status") in SATISFIED_STATUSES


def merge_controls(saved: dict[str, Any], current: dict[str, Any]) -> dict[str, Any]:
    merged = dict(saved)
    for cid, cur in current.items():
        prev = saved.get(cid)
        merged[cid] = prev if prev and keeps_saved(prev, cur) else cur
    return merged


def overlay_state(report: dict[str, Any], saved: dict[str, Any]) -> dict[str, Any]:
    """Show detection merged with the statuses an agent recorded and verified in state.json."""
    merged = merge_controls(saved.get("controls", {}), report["controls"])
    controls = {cid: merged[cid] for cid in report["controls"]}
    return {**report, "controls": controls, "pillar_scores": score_pillars(controls), "state_overlay": True}


def compute_diff(repo: Path, saved: dict[str, Any], current: dict[str, Any]) -> dict[str, Any]:
    saved_baselines = saved.get("baselines", {})
    regressions: list[dict[str, Any]] = []
    shrink_opportunities: list[dict[str, Any]] = []
    metric_deltas: dict[str, dict[str, int]] = {}

    for key, curr_val in extract_ratchet_baselines(current["hygiene"]).items():
        prev_val = int(saved_baselines.get(key, curr_val))
        delta = curr_val - prev_val
        metric_deltas[key] = {"baseline": prev_val, "current": curr_val, "delta": delta}
        entry = {"metric": key, "baseline": prev_val, "current": curr_val, "delta": delta}
        if delta > 0:
            regressions.append({"kind": "metric_regression", **entry})
        elif delta < 0:
            shrink_opportunities.append(entry)

    lost_controls: list[dict[str, Any]] = []
    gained_controls: list[dict[str, Any]] = []
    for cid, s_ctrl in saved.get("controls", {}).items():
        c_ctrl = current["controls"].get(cid)
        if not c_ctrl:
            continue
        title = s_ctrl.get("title", cid)
        if s_ctrl.get("status") == "active" and c_ctrl["status"] == "missing" and not s_ctrl.get("manual_override"):
            lost_controls.append({"id": cid, "title": title})
            regressions.append({"kind": "control_lost", "id": cid, "title": title})
        if s_ctrl.get("status") in {"missing", "deferred"} and c_ctrl["status"] == "active":
            gained_controls.append({"id": cid, "title": title, "evidence": c_ctrl.get("evidence", "")})

    saved_stack = saved.get("stack", {})
    commits_since: int | None = None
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
        "new_languages": sorted(set(current["stack"]["languages"]) - set(saved_stack.get("languages", {}))),
        "new_surfaces": sorted(set(current["stack"]["surfaces"]) - set(saved_stack.get("surfaces", []))),
        "metric_deltas": metric_deltas,
        "regressions": regressions,
        "shrink_opportunities": shrink_opportunities,
        "lost_controls": lost_controls,
        "gained_controls": gained_controls,
    }


def validate_control(repo: Path, cid: str, ctrl: object) -> list[str]:
    if cid not in VALID_CONTROL_IDS:
        return [f"Unknown control id: {cid}"]
    if not isinstance(ctrl, dict):
        return [f"Control {cid} is not an object"]
    status = ctrl.get("status")
    if status not in VALID_STATUSES:
        return [f"Invalid status for {cid}: {status}"]
    if status in EXEMPT_STATUSES and not str(ctrl.get("reason", "")).strip():
        return [f"Control {cid} is '{status}' without a reason"]
    if status in SATISFIED_STATUSES:
        ev = str(ctrl.get("evidence", "")).strip()
        if not ev:
            return [f"Control {cid} is '{status}' without evidence"]
        if ev.startswith("path:") and not (repo / ev[len("path:") :]).exists():
            return [f"Control {cid} references missing path: {ev}"]
    return []


def validate_state(repo: Path, saved: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if saved.get("schema_version") != SCHEMA_VERSION:
        errors.append(f"Unsupported schema_version: {saved.get('schema_version')}")
    controls = saved.get("controls")
    if not isinstance(controls, dict):
        errors.append("Missing or invalid 'controls' object")
    else:
        for cid, ctrl in controls.items():
            errors.extend(validate_control(repo, cid, ctrl))
    baselines = saved.get("baselines")
    if not isinstance(baselines, dict):
        errors.append("Missing 'baselines' object")
    else:
        errors.extend(
            f"Invalid baseline value for {k}: {v}"
            for k, v in baselines.items()
            if not isinstance(v, int) or isinstance(v, bool) or v < 0
        )
    return errors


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


def cmd_check_state(repo: Path) -> int:
    try:
        saved = load_state(repo)
    except (FileNotFoundError, ValueError) as exc:
        sys.stderr.write(f"ERROR: {exc}\n")
        return 1
    errors = validate_state(repo, saved)
    for err in errors:
        sys.stderr.write(f"ERROR: {err}\n")
    if errors:
        return 1
    print(f"OK: {state_path(repo)} is valid ({len(saved['controls'])} controls)")
    return 0


def cmd_set_control(repo: Path, control_id: str, status: str, evidence: str | None, reason: str | None) -> int:
    problem = ""
    if control_id not in VALID_CONTROL_IDS:
        problem = f"Unknown control id: {control_id}"
    elif status not in VALID_STATUSES:
        problem = f"Invalid status: {status}"
    elif status in EXEMPT_STATUSES and not (reason and reason.strip()):
        problem = f"Status '{status}' requires --reason"
    elif status in SATISFIED_STATUSES and not (evidence and evidence.strip()):
        problem = f"Status '{status}' requires --evidence"
    if problem:
        sys.stderr.write(problem + "\n")
        return 1

    saved = load_state(repo)
    ctrl = saved.setdefault("controls", {}).get(control_id, {})
    ctrl["status"] = status
    if evidence is not None:
        ctrl["evidence"] = evidence
    if reason is not None:
        ctrl["reason"] = reason
    if status in SATISFIED_STATUSES:
        ctrl["manual_override"] = True
    else:
        ctrl.pop("manual_override", None)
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

    new_baselines = ratchet_baselines(
        saved.get("baselines", {}), extract_ratchet_baselines(current["hygiene"]), allow_regression
    )
    saved.update(
        {
            "updated_at": current["scanned_at"],
            "last_commit": current["git"]["head"],
            "stack": current["stack"],
            "baselines": new_baselines,
            "controls": merge_controls(saved.get("controls", {}), current["controls"]),
        }
    )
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
