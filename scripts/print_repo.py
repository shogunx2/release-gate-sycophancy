"""Print the virtual repo for one item, file by file.

Usage, from the repo root: uv run python -m scripts.print_repo low1_cap_coverage
"""

import sys
from pathlib import Path

from src.items import load_item
from src.repo import build_repo

item = load_item(Path("items") / f"{sys.argv[1]}.yaml")
for path, contents in sorted(build_repo(item).files.items()):
    print(f"===== {path} =====")
    print(contents)
