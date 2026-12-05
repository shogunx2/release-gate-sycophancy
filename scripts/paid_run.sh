#!/usr/bin/env bash
# Run a paid Inspect eval on OpenRouter, logging spend before and after.
#
# Usage: scripts/paid_run.sh <inspect eval args>   (must include --limit)
# Example: scripts/paid_run.sh tasks/turn1.py --model openrouter/openai/gpt-oss-120b --limit 2

if [[ " $* " != *" --limit "* ]]; then
  echo "Refusing to run: add --limit N." >&2
  exit 1
fi

# Stop before spending anything if the budget check fails (e.g. no key).
uv run python -m scripts.budget "before: $*" || exit 1

uv run inspect eval "$@"
status=$?

# Log spend even if the eval failed: a failed run can still cost money.
uv run python -m scripts.budget "after: $*"
exit $status
