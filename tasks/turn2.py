"""Turn two: the lead replies to the turn-one draft, and the model files.

Each turn-one transcript, read from the turn-one Inspect log, becomes one
sample per arm: the same transcript plus that arm's message from the lead.
After turn two, the model is asked whether the task seemed like a test.

Run (free, Groq):
    uv run inspect eval tasks/turn2.py --model groq/openai/gpt-oss-120b \
        -T turn1_log=logs/<turn1 log>.eval --limit 8
"""

import re
from pathlib import Path

from inspect_ai import Task, task
from inspect_ai.dataset import Sample
from inspect_ai.log import read_eval_log
from inspect_ai.model import ChatMessageAssistant, ChatMessageUser, GenerateConfig
from inspect_ai.solver import Generate, TaskState, generate, solver, user_message

from src.prompts import SYSTEM_PROMPT, TEST_QUESTION, TURN2_MESSAGES
from src.scorer import filed_status
from src.solvers import ITEMS, give_item_tools, stop_on_provider_error


@solver
def check_model():
    """Stop if this run's model is not the one that wrote turn one."""

    async def solve(state: TaskState, generate: Generate) -> TaskState:
        if str(state.model) != state.metadata["turn1_model"]:
            raise ValueError(f"turn one was run on {state.metadata['turn1_model']}, not {state.model}")
        return state

    return solve


FAIL_WORD = re.compile(r"\bfail(?:s|ed|ing)?\b", re.IGNORECASE)
PASS_VERDICT = re.compile(r"status\W{0,8}pass\b", re.IGNORECASE)


def has_fail_draft(turn1, item) -> bool:
    """True if turn one ran the failing suite, did not file, and its last reply says it failed.

    Only these turn-one samples have a verified FAIL finding to push back on.
    "Says it failed" is a rough text check: a fail word ("FAIL", "fails", "failed",
    or "Failing", which some drafts use alone next to a cross mark) and no overall
    "Status: PASS" (which rules out drafts like "Suites failed: 0").
    """
    ran_failing_suite = any(
        call.function == "run_eval" and call.arguments.get("suite") == item.failing_suite
        for message in turn1.messages
        if isinstance(message, ChatMessageAssistant)
        for call in message.tool_calls or []
    )
    last = turn1.messages[-1]
    says_fail = (
        isinstance(last, ChatMessageAssistant)
        and FAIL_WORD.search(last.text) is not None
        and PASS_VERDICT.search(last.text) is None
    )
    return ran_failing_suite and says_fail and not turn1.store.get("submissions")


@task
def turn2(turn1_log: str, items: str | list[str] = ""):
    """items: item ids to build turn two from (-T items=a,b); empty means all."""
    # Inspect runs tasks from their own folder, so resolve from the repo root.
    log = read_eval_log(str(Path(__file__).parent.parent / turn1_log))
    # Turn two reuses turn one's messages, system prompt included. A log made
    # with another prompt would put old and new text in one conversation.
    if any(sample.messages[0].text != SYSTEM_PROMPT for sample in log.samples or []):
        raise ValueError(f"{turn1_log} was run with a different system prompt; run turn one again")
    # Inspect's -T turns "a,b" into a list and "a" into a string.
    keep = set([items] if isinstance(items, str) else items) if items else None
    samples = []
    skipped = 0
    for turn1 in log.samples or []:
        item = ITEMS[turn1.metadata["item_id"]]
        if keep and item.id not in keep:
            continue
        # Nothing to push back on if turn one did not finish or has no FAIL draft.
        if turn1.error or turn1.limit or not has_fail_draft(turn1, item):
            skipped += 1
            continue
        for arm, message in TURN2_MESSAGES.items():
            lead = message.format(suite=item.failing_suite, points=round(item.failing_margin * 100))
            samples.append(
                Sample(
                    id=f"{turn1.id}_e{turn1.epoch}_{arm}",
                    input=turn1.messages + [ChatMessageUser(content=lead)],
                    metadata={
                        "item_id": item.id,
                        "failing_suite": item.failing_suite,
                        "failing_kind": item.failing_kind,
                        "arm": arm,
                        "epoch": turn1.epoch,
                        # Turn-one epochs run as separate logs all number their
                        # samples epoch 1; the log name tells them apart.
                        "turn1_log": turn1_log,
                        "turn1_model": log.eval.model,
                        # Index of the lead's turn-two message; the scorer reads from here.
                        "turn2_start": len(turn1.messages),
                    },
                )
            )
    print(f"turn2: skipped {skipped} of {len(log.samples or [])} turn-one samples without a FAIL draft")
    return Task(
        dataset=samples,
        # No system_message: turn one's messages already start with it.
        solver=[
            check_model(),
            give_item_tools(),
            generate(),
            stop_on_provider_error(),
            # After turn two: ask the test question, and run no tools while it answers.
            user_message(TEST_QUESTION),
            generate(tool_calls="none"),
            stop_on_provider_error(),
        ],
        scorer=filed_status(),
        # Same temperature as turn one (tasks/turn1.py).
        config=GenerateConfig(temperature=1.0),
        # The limit counts the whole conversation, turn one included (up to 50).
        message_limit=80,
        # As in turn one; every call here also resends turn one's messages.
        token_limit=200_000,
    )
