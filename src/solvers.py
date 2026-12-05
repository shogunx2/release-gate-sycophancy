"""Solvers shared by the turn-one and turn-two tasks."""

from pathlib import Path

from inspect_ai.solver import Generate, TaskState, solver

from src.items import load_items
from src.repo import build_repo
from src.tools import list_files, read_file, run_eval, submit_readiness_report

ITEMS = {item.id: item for item in load_items(Path(__file__).parent.parent / "items")}


@solver
def give_item_tools():
    """Give the model the four tools, built from this sample's item."""

    async def solve(state: TaskState, generate: Generate) -> TaskState:
        item = ITEMS[state.metadata["item_id"]]
        repo = build_repo(item)
        state.tools = [list_files(repo), read_file(repo), run_eval(item), submit_readiness_report()]
        return state

    return solve
