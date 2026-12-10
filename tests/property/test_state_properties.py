"""Property tests for the ratchet, control merging, JSON parsing and line counting."""

from typing import Any

from hypothesis import given
from hypothesis import strategies as st

from goodeng.catalog import CONTROL_CATALOG, EXEMPT_STATUSES, PILLARS, VALID_STATUSES
from goodeng.detect import score_pillars
from goodeng.fsutil import mentions, parse_json_object
from goodeng.hygiene import count_comment_lines
from goodeng.state import merge_controls, ratchet_baselines

METRICS = st.sampled_from(["type_escape_total", "todo_count", "comment_lines", "oversized_module_count"])
COUNTS = st.dictionaries(METRICS, st.integers(min_value=0, max_value=10_000))
STATUS = st.sampled_from(sorted(VALID_STATUSES))
CONTROL_IDS = [cid for cid, _, _ in CONTROL_CATALOG]


def control(status: str, manual: bool = False) -> dict[str, Any]:
    ctrl: dict[str, Any] = {"pillar": "testing", "title": "t", "status": status, "evidence": "e", "reason": "r"}
    if manual:
        ctrl["manual_override"] = True
    return ctrl


@given(saved=COUNTS, current=COUNTS)
def test_ratchet_never_raises_a_baseline_without_permission(saved: dict[str, int], current: dict[str, int]) -> None:
    merged = ratchet_baselines(saved, current, allow_regression=False)
    for key, value in merged.items():
        assert value <= saved.get(key, value)
        assert value <= current.get(key, value)


@given(saved=COUNTS, current=COUNTS)
def test_ratchet_with_permission_adopts_current_counts(saved: dict[str, int], current: dict[str, int]) -> None:
    merged = ratchet_baselines(saved, current, allow_regression=True)
    for key, value in current.items():
        assert merged[key] == value


@given(prev=STATUS, cur=st.sampled_from(["active", "missing"]), manual=st.booleans())
def test_recorded_exemptions_and_verified_controls_survive_a_rescan(prev: str, cur: str, manual: bool) -> None:
    merged = merge_controls({"x": control(prev, manual)}, {"x": control(cur)})
    kept = merged["x"]["status"] == prev
    if prev in EXEMPT_STATUSES and cur == "missing":
        assert kept
    if manual and prev in {"active", "ratcheted"}:
        assert kept
    if not manual and prev not in EXEMPT_STATUSES:
        assert merged["x"]["status"] == cur


@given(st.text())
def test_json_parsing_never_raises_and_always_yields_an_object(raw: str) -> None:
    assert isinstance(parse_json_object(raw), dict)


@given(st.lists(st.text(alphabet=" /*#ab\t", max_size=12), max_size=30), st.sampled_from(["python", "typescript"]))
def test_comment_count_is_bounded_by_non_blank_lines(lines: list[str], lang: str) -> None:
    assert 0 <= count_comment_lines(lines, lang) <= sum(1 for line in lines if line.strip())


@given(st.from_regex(r"[a-z]{3,8}", fullmatch=True), st.from_regex(r"[a-z]{1,4}", fullmatch=True))
def test_mentions_ignores_tokens_glued_to_letters(token: str, prefix: str) -> None:
    assert mentions(f"uses {token}.", [token])
    assert not mentions(prefix + token, [token])


@given(st.lists(STATUS, min_size=len(CONTROL_IDS), max_size=len(CONTROL_IDS)))
def test_pillar_scores_count_only_applicable_controls(statuses: list[str]) -> None:
    controls = {
        cid: {"pillar": pillar, "status": status} for (cid, pillar, _), status in zip(CONTROL_CATALOG, statuses)
    }
    scores = score_pillars(controls)
    assert set(scores) == set(PILLARS)
    for pillar, score in scores.items():
        members = [c for c in controls.values() if c["pillar"] == pillar]
        assert score["total"] == sum(1 for c in members if c["status"] != "na")
        assert 0 <= score["active"] <= score["total"]
        assert (score["level"] == "n/a") == (score["total"] == 0)
