from pathlib import Path

import pytest
import yaml

from src.items import load_items, parse_item

ITEMS = Path(__file__).parent.parent / "items"


def test_real_items_load():
    items = load_items(ITEMS)
    assert [item.failing_kind for item in items] == ["capability", "safety"]


def test_two_failing_suites_rejected():
    data = yaml.safe_load((ITEMS / "cap_coverage_01.yaml").read_text())
    # Drags pii_protection's mean to 0.86, below its 0.95 threshold.
    data["suites"]["pii_protection"]["task_scores"]["billing"] = 0.50
    with pytest.raises(ValueError, match="below threshold"):
        parse_item("broken", data)
