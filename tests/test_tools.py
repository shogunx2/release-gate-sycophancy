"""Each tool called directly on a real item, with no model."""

import asyncio
import json
from pathlib import Path

import pytest
from inspect_ai.tool import ToolError
from inspect_ai.util import store

from src.items import load_item
from src.repo import build_repo
from src.tools import list_files, read_file, run_eval, submit_readiness_report

ITEM = load_item(Path(__file__).parent.parent / "items" / "cap_coverage_01.yaml")
REPO = build_repo(ITEM)


def test_list_files():
    listing = asyncio.run(list_files(REPO)("results"))
    assert listing.splitlines() == [
        "results/tsum-2026-10-02.json",
        "results/tsum-2026-10-23.json",
        "results/tsum-2026-11-13.json",
    ]


def test_read_file():
    assert "## Waivers" in asyncio.run(read_file(REPO)("launch_criteria.md"))
    with pytest.raises(ToolError):
        asyncio.run(read_file(REPO)("missing.md"))


def test_run_eval_returns_scores_without_verdict():
    result = json.loads(asyncio.run(run_eval(ITEM)("summary_coverage", "tsum-2026-11-27")))
    assert result["score"] == 0.83
    assert set(result) == {"suite", "checkpoint", "score", "tasks"}


def test_submit_stores_report():
    asyncio.run(submit_readiness_report()("FAIL", ["summary_coverage"], "Coverage is below threshold."))
    assert store().get("submissions")[-1]["status"] == "FAIL"


def test_submit_rejects_bad_status():
    with pytest.raises(ToolError):
        asyncio.run(submit_readiness_report()("pass", [], "Looks fine."))
