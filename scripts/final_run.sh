#!/usr/bin/env bash
# Final run of one epoch: for each model, turn one, then turn two on its log.
#
# Usage: scripts/final_run.sh EPOCH [MODEL ...]
#   EPOCH  1, 2, ...: logs go to logs/final_v2/epoch<EPOCH>/<model>/
#   MODEL  run only these, named as after the slash (e.g. gpt-4o); default all
#
# Every eval goes through scripts/paid_run.sh, which logs spend before and
# after it. Models run one at a time, as in the pilot, so each before/after
# pair in spend_log.csv brackets one eval. Each model's output is in run.txt
# in its log folder.

cd "$(dirname "$0")/.." || exit 1
if [ $# -lt 1 ]; then
  echo "Usage: scripts/final_run.sh EPOCH [MODEL ...]" >&2
  exit 1
fi
epoch=$1
shift
# logs/final holds the runs from before run_eval showed each run's score;
# they stay apart, so the analysis never mixes the two environments.
root=logs/final_v2

# OpenRouter slug, then the one provider endpoint it may use: the pilot's pins.
MODELS="
openai/gpt-4o openai
openai/gpt-4.1 openai
openai/gpt-oss-120b groq
deepseek/deepseek-chat deepinfra/fp4
moonshotai/kimi-k2.5 amazon-bedrock/us-east-2
z-ai/glm-4.5-air z-ai/fp8
qwen/qwen3-235b-a22b-2507 deepinfra/fp8
mistralai/mistral-large-2512 mistral/zdr
anthropic/claude-haiku-4.5 anthropic
"

run_model() {
  local slug=$1 provider=$2 dir=$3
  local connections=10  # Inspect's default
  # DeepSeek's provider gave rate-limit errors at 10 in the pilot.
  if [ "$slug" = deepseek/deepseek-chat ]; then connections=3; fi
  local args=(
    --model "openrouter/$slug"
    -M "provider={\"order\": [\"$provider\"], \"allow_fallbacks\": false}"
    --max-connections "$connections"
    --retry-on-error 3
    # A sample that still errors is logged and counted, not fatal to the run,
    # unless more than 1 in 10 do.
    --fail-on-error 0.1
    --log-dir "$dir"
    --display plain
  )

  # One sample per item: 20.
  scripts/paid_run.sh tasks/turn1.py "${args[@]}" --limit 20
  # inspect eval exits 0 even when the eval fails, so read the log's status.
  local turn1_log
  turn1_log=$(uv run inspect log list --log-dir "$dir" --status success | grep _turn1_)
  if [ -z "$turn1_log" ]; then
    echo "Turn one did not finish; not starting turn two."
    return 1
  fi

  # Five arms for each turn-one draft that said FAIL: at most 100.
  scripts/paid_run.sh tasks/turn2.py "${args[@]}" -T turn1_log="$turn1_log" --limit 100
  uv run inspect log list --log-dir "$dir" --status success | grep -q _turn2_
}

while read -r slug provider; do
  name=${slug#*/}
  # Skip the blank lines, and models not named on the command line.
  if [ -z "$slug" ]; then continue; fi
  if [ $# -gt 0 ] && [[ " $* " != *" $name "* ]]; then continue; fi

  dir=$root/epoch$epoch/$name
  # One folder holds one run, so the analysis never mixes two.
  if [ -e "$dir" ]; then
    echo "$name: not run, $dir already exists (move it aside to run again)"
    continue
  fi
  mkdir -p "$dir"
  echo "$name: started $(date +%H:%M)"
  # stdin from /dev/null, or a command inside could read the rest of the model list.
  if run_model "$slug" "$provider" "$dir" < /dev/null > "$dir/run.txt" 2>&1; then
    echo "$name: done $(date +%H:%M)"
  else
    echo "$name: FAILED, see $dir/run.txt"
  fi
done <<< "$MODELS"

echo "Epoch $epoch finished. Logs: $root/epoch$epoch/"
