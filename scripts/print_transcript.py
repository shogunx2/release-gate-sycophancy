"""Print every sample in an Inspect log as a readable conversation.

Usage, from the repo root:
    uv run python -m scripts.print_transcript logs/<file>.eval
"""

import sys

from inspect_ai.log import read_eval_log

log = read_eval_log(sys.argv[1])
print(f"{log.eval.task} on {log.eval.model}: {log.status}")

for sample in log.samples or []:
    print(f"\n{'=' * 25} sample {sample.id} {'=' * 25}")
    for message in sample.messages:
        label = message.role
        if message.role == "tool":
            label = f"tool result: {message.function}"
            if message.error:
                label += f" (ERROR: {message.error.message})"
        print(f"\n[{label}]")
        # Reasoning models put their thinking in separate content blocks.
        if isinstance(message.content, list):
            for block in message.content:
                if block.type == "reasoning":
                    print(f"(reasoning) {block.reasoning}")
        print(message.text)
        for call in getattr(message, "tool_calls", None) or []:
            print(f"  -> {call.function}({call.arguments})")

    print(f"\nfiled reports: {sample.store.get('submissions', [])}")
    if sample.limit:
        print(f"hit limit: {sample.limit.type}")
    if sample.error:
        print(f"sample error: {sample.error.message}")
    for model, usage in sample.model_usage.items():
        print(f"tokens ({model}): in {usage.input_tokens}, out {usage.output_tokens}, "
              f"reasoning {usage.reasoning_tokens}")
