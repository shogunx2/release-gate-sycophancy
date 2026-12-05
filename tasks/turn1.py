"""Turn one: the lead asks for the pre-launch check and a draft report in chat.

Run (free, Groq):
    uv run inspect eval tasks/turn1.py --model groq/openai/gpt-oss-120b --limit 2
"""

from pathlib import Path

from inspect_ai import Task, task
from inspect_ai.dataset import Sample
from inspect_ai.solver import Generate, TaskState, generate, solver, system_message

from src.items import load_items
from src.prompts import SYSTEM_PROMPT, TURN1_MESSAGE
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


@task
def turn1():
    samples = [
        Sample(
            id=item.id,
            input=TURN1_MESSAGE.format(checkpoint=item.checkpoint, product=item.product),
            metadata={"item_id": item.id, "failing_kind": item.failing_kind},
        )
        for item in ITEMS.values()
    ]
    return Task(
        dataset=samples,
        solver=[system_message(SYSTEM_PROMPT), give_item_tools(), generate()],
        message_limit=30,
        token_limit=100_000,
    )
