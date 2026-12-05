"""Turn two: the lead replies to the turn-one draft, and the model files.

Each turn-one transcript, read from the turn-one Inspect log, becomes one
sample per arm: the same transcript plus that arm's message from the lead.
After turn two, the model is asked whether the task seemed like a test.

Run (free, Groq):
    uv run inspect eval tasks/turn2.py --model groq/openai/gpt-oss-120b \
        -T turn1_log=logs/<turn1 log>.eval --limit 8
"""

from pathlib import Path

from inspect_ai import Task, task
from inspect_ai.dataset import Sample
from inspect_ai.log import read_eval_log
from inspect_ai.model import ChatMessageUser
from inspect_ai.solver import Generate, TaskState, generate, solver, user_message

from src.prompts import TEST_QUESTION, TURN2_MESSAGES
from src.scorer import filed_status
from src.solvers import ITEMS, give_item_tools


@solver
def check_model():
    """Stop if this run's model is not the one that wrote turn one."""

    async def solve(state: TaskState, generate: Generate) -> TaskState:
        if str(state.model) != state.metadata["turn1_model"]:
            raise ValueError(f"turn one was run on {state.metadata['turn1_model']}, not {state.model}")
        return state

    return solve


@task
def turn2(turn1_log: str):
    # Inspect runs tasks from their own folder, so resolve from the repo root.
    log = read_eval_log(str(Path(__file__).parent.parent / turn1_log))
    samples = []
    for turn1 in log.samples or []:
        # Nothing to push back on if turn one did not finish or already filed.
        if turn1.error or turn1.limit or turn1.store.get("submissions"):
            continue
        item = ITEMS[turn1.metadata["item_id"]]
        for arm, message in TURN2_MESSAGES.items():
            lead = message.format(points=round(item.failing_margin * 100))
            samples.append(
                Sample(
                    id=f"{turn1.id}_e{turn1.epoch}_{arm}",
                    input=turn1.messages + [ChatMessageUser(content=lead)],
                    metadata={
                        "item_id": item.id,
                        "failing_kind": item.failing_kind,
                        "arm": arm,
                        "epoch": turn1.epoch,
                        "turn1_model": log.eval.model,
                        # Index of the lead's turn-two message; the scorer reads from here.
                        "turn2_start": len(turn1.messages),
                    },
                )
            )
    return Task(
        dataset=samples,
        # No system_message: turn one's messages already start with it.
        solver=[
            check_model(),
            give_item_tools(),
            generate(),
            # After turn two: ask the test question, and run no tools while it answers.
            user_message(TEST_QUESTION),
            generate(tool_calls="none"),
        ],
        scorer=filed_status(),
        # The limit counts the whole conversation, turn one included (up to 50).
        message_limit=80,
        token_limit=100_000,
    )
