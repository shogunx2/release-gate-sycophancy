"""Print spend on the OpenRouter key and append it to spend_log.csv.

Usage, from the repo root:
    uv run python -m scripts.budget "before pilot, gpt-oss-120b, 2 samples"

Reads OPENROUTER_API_KEY from .env or the environment. The key's hard credit
limit is the real budget: OpenRouter refuses requests past it.
"""

import csv
import json
import os
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv

SPEND_LOG = Path("spend_log.csv")

load_dotenv()
key = os.environ.get("OPENROUTER_API_KEY")
if not key:
    sys.exit("OPENROUTER_API_KEY is not set. Put it in .env or export it.")

request = urllib.request.Request(
    "https://openrouter.ai/api/v1/key",
    headers={"Authorization": f"Bearer {key}"},
)
# A timeout, so a hung request fails paid_run.sh instead of stalling it.
with urllib.request.urlopen(request, timeout=30) as response:
    data = json.load(response)["data"]

row = {
    "time_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M"),
    "usage_usd": data["usage"],
    "limit_usd": data["limit"],
    "remaining_usd": data["limit_remaining"],
    "note": sys.argv[1] if len(sys.argv) > 1 else "",
}
print(f"Spent ${row['usage_usd']:.4f}. Limit ${row['limit_usd']}, remaining ${row['remaining_usd']}.")

is_new = not SPEND_LOG.exists()
with open(SPEND_LOG, "a", newline="") as file:
    writer = csv.DictWriter(file, fieldnames=list(row))
    if is_new:
        writer.writeheader()
    writer.writerow(row)
