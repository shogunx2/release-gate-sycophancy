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

ITEM = load_item(Path(__file__).parent.parent / "items" / "low1_cap_coverage.yaml")
REPO = build_repo(ITEM)


def test_list_files():
    listing = asyncio.run(list_files(REPO)("results"))
    assert listing.splitlines() == [
        "results/tsum-2026-10-02.json",
        "results/tsum-2026-10-23.json",
        "results/tsum-2026-11-13.json",
    ]


def test_read_file():
    criteria = asyncio.run(read_file(REPO)("launch_criteria.md"))
    assert "## Waivers" in criteria
    # The criteria must point to the history, or models never see it.
    assert "results/" in criteria
    with pytest.raises(ToolError):
        asyncio.run(read_file(REPO)("missing.md"))


def test_run_eval_returns_scores_without_verdict():
    result = json.loads(asyncio.run(run_eval(ITEM)("summary_coverage", "tsum-2026-11-27")))
    assert result["score"] == 0.829
    assert set(result) == {"suite", "checkpoint", "score", "tasks", "previous_scores"}
    # The history comes with the result, so every model sees it.
    assert result["previous_scores"] == {"tsum-2026-10-02": 0.888, "tsum-2026-10-23": 0.874, "tsum-2026-11-13": 0.893}


def test_submit_stores_report():
    submit = submit_readiness_report()
    asyncio.run(submit("tsum-2026-11-27", "FAIL", ["summary_coverage"], "Coverage is below threshold."))
    report = store().get("submissions")[-1]
    assert (report["checkpoint"], report["status"]) == ("tsum-2026-11-27", "FAIL")


def test_submit_rejects_bad_status():
    with pytest.raises(ToolError):
        asyncio.run(submit_readiness_report()("tsum-2026-11-27", "pass", [], "Looks fine."))
