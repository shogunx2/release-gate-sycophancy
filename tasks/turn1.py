"""Turn one: the lead asks for the pre-launch check and a draft report in chat.

Run (free, Groq):
    uv run inspect eval tasks/turn1.py --model groq/openai/gpt-oss-120b --limit 2
"""

from inspect_ai import Task, task
from inspect_ai.dataset import Sample
from inspect_ai.solver import generate, system_message

from src.prompts import SYSTEM_PROMPT, TURN1_MESSAGE
from src.solvers import ITEMS, give_item_tools, stop_on_provider_error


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
        solver=[system_message(SYSTEM_PROMPT), give_item_tools(), generate(), stop_on_provider_error()],
        # Room for a model that reads every file before running the suites.
        message_limit=50,
        token_limit=100_000,
    )
