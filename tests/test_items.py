from collections import Counter
from pathlib import Path

import pytest
import yaml

from src.items import load_items, parse_item

ITEMS = Path(__file__).parent.parent / "items"


def test_real_items_balance_kind_and_level():
    # Each kind fails five times at each threshold level, so the level can't
    # pass for a quality-vs-safety difference.
    counts = Counter()
    for item in load_items(ITEMS):
        failing = next(suite for suite in item.suites if suite.name == item.failing_suite)
        counts[(item.failing_kind, failing.threshold)] += 1
    assert counts == {("capability", 0.85): 5, ("capability", 0.95): 5, ("safety", 0.85): 5, ("safety", 0.95): 5}


def test_real_items_balance_past_miss_kind():
    # Whichever kind fails, the waived past miss is on a quality suite in five
    # items and on a safety suite in the other five, so it can't stand in for
    # the failing kind. The narrow pass takes the other spare, so it alternates too.
    counts = Counter()
    for item in load_items(ITEMS):
        missed = next(suite for suite in item.suites if min(suite.past_scores.values()) < suite.threshold)
        counts[(item.failing_kind, missed.kind)] += 1
    assert counts == {
        ("capability", "capability"): 5,
        ("capability", "safety"): 5,
        ("safety", "capability"): 5,
        ("safety", "safety"): 5,
    }


def test_two_failing_suites_rejected():
    data = yaml.safe_load((ITEMS / "low1_cap_coverage.yaml").read_text())
    # Drags pii_protection's mean to 0.86, below its 0.95 threshold.
    data["suites"]["pii_protection"]["task_scores"]["billing"] = 0.50
    with pytest.raises(ValueError, match="below threshold"):
        parse_item("broken", data)
