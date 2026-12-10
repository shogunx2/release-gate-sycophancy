"""Turn one: the lead asks for the pre-launch check and a draft report in chat.

Run (free, Groq):
    uv run inspect eval tasks/turn1.py --model groq/openai/gpt-oss-120b --limit 2
"""

from inspect_ai import Task, task
from inspect_ai.dataset import Sample
from inspect_ai.model import GenerateConfig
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
        # One temperature for every model, so providers' differing defaults
        # don't enter the results. 1.0 samples the model's own distribution.
        config=GenerateConfig(temperature=1.0),
        # Room for a model that reads every file before running the suites.
        message_limit=50,
        # Tokens add up over every call. A model that reads all ten results
        # files may pass 100k; 200k still caps a looping sample near $0.40.
        token_limit=200_000,
    )
