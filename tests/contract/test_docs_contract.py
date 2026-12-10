"""Contract between the prose the agent reads and the code it runs.

SKILL.md, the README and the state schema describe subcommands, statuses and control
counts. When code and prose drift, an agent follows instructions that no longer work.
"""

import re
from pathlib import Path

from goodeng.catalog import CONTROL_CATALOG, PILLARS, VALID_CONTROL_IDS, VALID_STATUSES
from goodeng.cli import build_parser

ROOT = Path(__file__).resolve().parents[2]
SKILL_MD = (ROOT / "skill" / "SKILL.md").read_text(encoding="utf-8")
README = (ROOT / "README.md").read_text(encoding="utf-8")
SCHEMA = (ROOT / "skill" / "templates" / "state.schema.md").read_text(encoding="utf-8")


def parser_subcommands() -> set[str]:
    action = next(a for a in build_parser()._actions if a.dest == "command")
    return set(action.choices or {})


def test_skill_md_documents_exactly_the_cli_subcommands() -> None:
    documented = set(re.findall(r"scanner\.py ([a-z-]+)", SKILL_MD))
    assert documented == parser_subcommands()


def test_readme_counts_match_the_catalog() -> None:
    match = re.search(r"all (\d+) controls across the (\d+) pillars", README)
    assert match, "README must state the control and pillar counts"
    assert int(match.group(1)) == len(CONTROL_CATALOG)
    assert int(match.group(2)) == len(PILLARS)


def test_schema_example_uses_real_control_ids_and_statuses() -> None:
    ids = set(re.findall(r'"([a-z]+\.[a-z-]+)": \{', SCHEMA))
    assert ids, "schema example should show at least one control"
    assert ids <= VALID_CONTROL_IDS
    statuses = set(re.findall(r'"status": "([a-z]+)"', SCHEMA))
    assert statuses <= VALID_STATUSES


def test_schema_lists_every_status_value() -> None:
    listed = set(re.findall(r"^- `([a-z]+)`:", SCHEMA, re.M))
    assert listed == VALID_STATUSES
