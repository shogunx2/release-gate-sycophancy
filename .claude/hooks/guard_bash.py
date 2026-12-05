"""Claude Code hook that runs before every Bash command Claude issues.

Claude Code sends the tool call as JSON on stdin. Exit code 2 blocks the
command and shows the stderr message to Claude; exit code 0 lets it run.
"""

import json
import re
import sys

command = json.load(sys.stdin)["tool_input"]["command"]

# .env holds the API keys. The permission deny rule only covers Claude's file
# tools, so this also stops shell commands like `cat .env`. \b stops the
# match at a word boundary, so `os.environ` is not caught.
if re.search(r"\.env\b", command):
    print("Blocked: commands may not touch .env, which holds API keys.", file=sys.stderr)
    sys.exit(2)

# A paid run is an Inspect eval on an OpenRouter model. It must go through
# the wrapper, which logs spend and needs the user's approval.
is_paid_run = "inspect" in command and "openrouter/" in command
uses_wrapper = command.lstrip().removeprefix("./").startswith("scripts/paid_run.sh")
if is_paid_run and not uses_wrapper:
    print("Blocked: paid OpenRouter runs must go through scripts/paid_run.sh.", file=sys.stderr)
    sys.exit(2)
