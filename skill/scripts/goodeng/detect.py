"""Assemble a full posture report: stack, hygiene, controls and pillar scores."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .catalog import CONTROL_CATALOG, PILLARS, SATISFIED_STATUSES, SCHEMA_VERSION
from .controls import detect_controls
from .fsutil import now_iso, run_git
from .hygiene import analyze_source_hygiene
from .stack import gather_facts


def pillar_level(active: int, applicable: int) -> str:
    if applicable == 0:
        return "n/a"
    ratio = active / applicable
    if ratio == 0:
        return "absent"
    if ratio < 0.5:
        return "basic"
    if ratio < 0.85:
        return "enforced"
    return "hardened"


def score_pillars(controls: dict[str, dict[str, Any]]) -> dict[str, dict[str, Any]]:
    scores: dict[str, dict[str, Any]] = {}
    for pillar in PILLARS:
        applicable = [c for c in controls.values() if c["pillar"] == pillar and c["status"] != "na"]
        active = sum(1 for c in applicable if c["status"] in SATISFIED_STATUSES)
        scores[pillar] = {"active": active, "total": len(applicable), "level": pillar_level(active, len(applicable))}
    return scores


def detect_repo(repo: Path) -> dict[str, Any]:
    repo = repo.resolve()
    facts = gather_facts(repo)
    hygiene = analyze_source_hygiene(repo, facts.source_files, facts.rel_files)
    flags = detect_controls(facts, hygiene)

    controls = {
        cid: {
            "pillar": pillar,
            "title": title,
            "status": "active" if flags[cid][0] else "missing",
            "evidence": flags[cid][1],
            "reason": "",
        }
        for cid, pillar, title in CONTROL_CATALOG
    }

    return {
        "schema_version": SCHEMA_VERSION,
        "scanned_at": now_iso(),
        "repo_path": str(repo),
        "git": {
            "head": run_git(repo, ["rev-parse", "HEAD"]),
            "branch": run_git(repo, ["rev-parse", "--abbrev-ref", "HEAD"]),
        },
        "stack": {
            "languages": dict(facts.lang_counts.most_common()),
            "package_managers": facts.package_managers,
            "monorepo_tools": facts.monorepo_tools,
            "surfaces": facts.surfaces,
            "ci_files": facts.ci_files,
            "test_file_count": len(facts.test_files),
            "integration_e2e_file_count": len(facts.integration_e2e_files),
            "snapshot_file_count": len(facts.snapshot_files),
        },
        "hygiene": hygiene,
        "pillar_scores": score_pillars(controls),
        "controls": controls,
    }
