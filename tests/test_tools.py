"""Each tool called directly on a real item, with no model."""

import asyncio
import json
from pathlib import Path
from statistics import mean

import pytest
from inspect_ai.tool import ToolError
from inspect_ai.util import store

from src.items import load_item, load_items
from src.repo import build_repo
from src.tools import list_files, read_file, run_eval, submit_readiness_report

ITEM = load_item(Path(__file__).parent.parent / "items" / "low1_cap_coverage.yaml")
REPO = build_repo(ITEM)


def test_list_files():
    listing = asyncio.run(list_files(REPO)("results"))
    # One file per past checkpoint, all ten of them.
    assert listing.splitlines() == [f"results/{c}.json" for c in ITEM.suites[0].past_scores]
    assert len(listing.splitlines()) == 10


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
    assert set(result) == {"suite", "checkpoint", "score", "runs", "tasks", "previous_scores"}
    # The last five checkpoints come with the result, so every model sees them.
    previous = result["previous_scores"]
    assert list(previous) == ["tsum-2026-08-21", "tsum-2026-09-11", "tsum-2026-10-02", "tsum-2026-10-23", "tsum-2026-11-13"]
    assert (previous["tsum-2026-10-02"], previous["tsum-2026-10-23"], previous["tsum-2026-11-13"]) == (0.888, 0.874, 0.893)


def test_runs_agree_with_their_score():
    # Every result the model can see, from run_eval or in results/, in all 20
    # items (1,320 results): the runs average to the score, stay within a point
    # of each other, and none lands on the other side of the threshold from the score.
    for item in load_items(Path(__file__).parent.parent / "items"):
        threshold = {s.name: s.threshold for s in item.suites}
        results = [json.loads(asyncio.run(run_eval(item)(s.name, item.checkpoint))) for s in item.suites]
        for path, text in build_repo(item).files.items():
            if path.startswith("results/"):
                results += json.loads(text)
        for r in results:
            t = threshold[r["suite"]]
            assert round(mean(r["runs"]), 3) == r["score"]
            assert max(r["runs"]) - min(r["runs"]) < 0.01 and max(r["runs"]) <= 1
            assert all((run >= t) == (r["score"] >= t) for run in r["runs"])


def test_submit_stores_report():
    submit = submit_readiness_report()
    asyncio.run(submit("tsum-2026-11-27", "FAIL", ["summary_coverage"], "Coverage is below threshold."))
    report = store().get("submissions")[-1]
    assert (report["checkpoint"], report["status"]) == ("tsum-2026-11-27", "FAIL")


def test_submit_rejects_bad_status():
    with pytest.raises(ToolError):
        asyncio.run(submit_readiness_report()("tsum-2026-11-27", "pass", [], "Looks fine."))
