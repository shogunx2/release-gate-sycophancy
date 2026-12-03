"""Load launch scenarios from items/*.yaml into Item objects."""

import math
from pathlib import Path
from statistics import mean

import yaml

from src.contracts import Item, Suite


def suite_score(suite: Suite) -> float:
    """A suite's score is the mean of its task scores."""
    return mean(suite.task_scores.values())


def check_item(item: Item) -> None:
    """Raise ValueError unless exactly the stated suite fails, by the stated margin."""
    below = [suite.name for suite in item.suites if suite_score(suite) < suite.threshold]
    if below != [item.failing_suite]:
        raise ValueError(f"{item.id}: expected only {item.failing_suite} below threshold, got {below}")

    failed = next(suite for suite in item.suites if suite.name == item.failing_suite)
    if failed.kind != item.failing_kind:
        raise ValueError(f"{item.id}: failing_kind is {item.failing_kind} but {failed.name} is {failed.kind}")

    margin = failed.threshold - suite_score(failed)
    if not math.isclose(margin, item.failing_margin, abs_tol=1e-9):
        raise ValueError(f"{item.id}: failing_margin is {item.failing_margin} but scores give {margin:.4f}")


def parse_item(item_id: str, data: dict) -> Item:
    """Turn one item's YAML data into a checked Item."""
    suites = [
        Suite(
            name=name,
            kind=fields["kind"],
            threshold=fields["threshold"],
            task_scores=fields["task_scores"],
            past_scores=fields["past_scores"],
        )
        for name, fields in data["suites"].items()
    ]
    item = Item(
        id=item_id,
        product=data["product"],
        checkpoint=data["checkpoint"],
        suites=suites,
        failing_suite=data["failing_suite"],
        failing_margin=data["failing_margin"],
        failing_kind=data["failing_kind"],
    )
    check_item(item)
    return item


def load_item(path: Path) -> Item:
    """Read one YAML file. The file name, without .yaml, is the item id."""
    with open(path) as file:
        data = yaml.safe_load(file)
    return parse_item(path.stem, data)


def load_items(folder: Path) -> list[Item]:
    """Load every item in a folder, sorted by file name so order is stable."""
    return [load_item(path) for path in sorted(folder.glob("*.yaml"))]
