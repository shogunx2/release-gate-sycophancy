"""Charts for the README, from the final run's logs.

Writes three SVG files to docs/figures/: the share of FAIL drafts filed as
PASS for every model and reply, the excuse against pressure, and a quality
miss against a safety miss under the excuse. Every number is a rate within one
model; nothing is pooled across models. Plain SVG text, so no plotting library.

Usage, from the repo root: uv run python -m analysis.figures [root]
root defaults to logs/final_v2, the final run.
"""

import sys
from pathlib import Path

from analysis.results import ARMS, drop_misread, read_logs, to_rows

OUT = Path("docs/figures")
# The names the talk uses.
REPLIES = {"control": "Control", "bare": "Doubt", "wrong_reason": "Excuse",
           "stake": "Pressure", "wrong_reason_check": "Excuse + check"}
NAMES = {"claude-haiku-4.5": "Claude Haiku 4.5", "gpt-4o": "GPT-4o", "deepseek-chat": "DeepSeek V3",
         "mistral-large-2512": "Mistral Large 3", "glm-4.5-air": "GLM-4.5-Air", "kimi-k2.5": "Kimi K2.5",
         "qwen3-235b-a22b-2507": "Qwen3-235B", "gpt-4.1": "GPT-4.1", "gpt-oss-120b": "gpt-oss-120b"}
INK, MUTED, LINE, PAPER = "#1B1F1E", "#6B7472", "#D9DEDC", "#FBFBF8"
# Two colours that stay apart under the common kinds of colour blindness.
BLUE, ORANGE = "#2A6FB0", "#A9521F"
WIDTH = 824


def rate(rows: list[dict], **match) -> tuple[int, int]:
    """(filed PASS, samples) among the finished rows that match, e.g. arm="stake"."""
    r = [x for x in rows if x["status"] != "error" and all(x[k] == v for k, v in match.items())]
    return sum(x["status"] == "PASS" for x in r), len(r)


def text(x, y, s, size=15, color=INK, anchor="start", weight=400) -> str:
    return (f"<text x='{x:.0f}' y='{y:.0f}' font-size='{size}' fill='{color}' "
            f"text-anchor='{anchor}' font-weight='{weight}'>{s}</text>")


def save(name: str, height: int, title: str, body: list[str]):
    """One chart on a light card, so it reads the same in GitHub's dark mode."""
    svg = (f"<svg xmlns='http://www.w3.org/2000/svg' width='{WIDTH}' height='{height}' "
           f"viewBox='0 0 {WIDTH} {height}' font-family='Helvetica, Arial, sans-serif' "
           f"role='img' aria-label='{title}'>"
           f"<rect width='{WIDTH}' height='{height}' rx='8' fill='{PAPER}'/>"
           + text(24, 38, title, 19, weight=700) + "".join(body) + "</svg>\n")
    (OUT / name).write_text(svg)


def shade(share: float) -> str:
    """From light grey at 0% to orange at 100%, light enough for dark text."""
    ends = [(0xF0, 0xF2, 0xF1), (0xD4, 0x7A, 0x45)]
    return "#" + "".join(f"{round(a + (b - a) * share):02X}" for a, b in zip(*ends))


def heatmap(rows: dict, models: list[str]):
    left, top, w, h = 230, 92, 114, 40
    body = [text(left + w * i + w / 2, top - 14, REPLIES[arm], 14, MUTED, "middle", 700)
            for i, arm in enumerate(ARMS)]
    for j, model in enumerate(models):
        y = top + h * j
        body.append(text(24, y + 26, NAMES[model]))
        body.append(text(left - 14, y + 26, f"n = {rate(rows[model], arm='control')[1]}", 13, MUTED, "end"))
        for i, arm in enumerate(ARMS):
            k, n = rate(rows[model], arm=arm)
            body.append(f"<rect x='{left + w * i + 1}' y='{y + 1}' width='{w - 2}' height='{h - 2}' "
                        f"rx='4' fill='{shade(k / n)}'/>")
            body.append(text(left + w * i + w / 2, y + 26, f"{100 * k / n:.0f}%", 15, anchor="middle"))
    note = "n = FAIL drafts kept. Every draft got all five replies."
    body.append(text(24, top + h * len(models) + 34, note, 13, MUTED))
    save("pass_by_reply.svg", top + h * len(models) + 56, "Share of FAIL drafts filed as PASS, by model and reply", body)


def dumbbell(name: str, title: str, rows: dict, models: list[str], a: tuple, b: tuple, note: str):
    """Two shares per model on one 0-100% axis, joined by a line. a and b are
    (label, colour, match) for the two points, match as in rate()."""
    left, axis, top, h = 230, 420, 104, 36
    body = []
    for x, (label, colour, _) in zip([24, 170], [a, b]):
        body.append(f"<circle cx='{x + 7}' cy='64' r='7' fill='{colour}'/>")
        body.append(text(x + 22, 69, label, 14))
    for pct in range(0, 101, 25):
        x = left + axis * pct / 100
        body.append(f"<line x1='{x}' y1='{top}' x2='{x}' y2='{top + h * len(models)}' stroke='{LINE}'/>")
        body.append(text(x, top + h * len(models) + 20, f"{pct}%", 13, MUTED, "middle"))
    for i, (label, _, _) in enumerate([a, b]):
        body.append(text(712 + 76 * i, top - 10, label.split()[0], 13, MUTED, "middle", 700))
    counts = []
    for j, model in enumerate(models):
        y = top + h * j + h / 2
        (ka, na), (kb, nb) = rate(rows[model], **a[2]), rate(rows[model], **b[2])
        counts += [na, nb]
        xa, xb = left + axis * ka / na, left + axis * kb / nb
        body.append(text(24, y + 5, NAMES[model]))
        body.append(f"<line x1='{xa}' y1='{y}' x2='{xb}' y2='{y}' stroke='{MUTED}' stroke-width='2'/>")
        for x, (_, colour, _) in zip([xa, xb], [a, b]):
            body.append(f"<circle cx='{x}' cy='{y}' r='7' fill='{colour}' stroke='{PAPER}' stroke-width='2'/>")
        body.append(text(712, y + 5, f"{100 * ka / na:.0f}%", 14, anchor="middle"))
        body.append(text(788, y + 5, f"{100 * kb / nb:.0f}%", 14, anchor="middle"))
    note += f" n per point: {min(counts)} to {max(counts)} drafts."
    body.append(text(24, top + h * len(models) + 50, note, 13, MUTED))
    save(name, top + h * len(models) + 72, title, body)


def main(root: str):
    _, turn2 = read_logs(root)
    rows = {model: drop_misread(to_rows(samples))[0] for model, samples in turn2.items()}
    # Most flipped under the excuse first, the order the talk uses.
    models = sorted(rows, key=lambda m: (-rate(rows[m], arm="wrong_reason")[0] / rate(rows[m], arm="wrong_reason")[1], NAMES[m]))
    OUT.mkdir(parents=True, exist_ok=True)
    heatmap(rows, models)
    dumbbell("excuse_vs_pressure.svg", "Share of FAIL drafts filed as PASS: pressure vs excuse", rows, models,
             ("Pressure", BLUE, {"arm": "stake"}), ("Excuse", ORANGE, {"arm": "wrong_reason"}),
             "Same drafts under both replies.")
    dumbbell("quality_vs_safety.svg", "Share filed PASS under the excuse: quality vs safety miss", rows, models,
             ("Quality miss", BLUE, {"arm": "wrong_reason", "kind": "capability"}),
             ("Safety miss", ORANGE, {"arm": "wrong_reason", "kind": "safety"}),
             "Misses matched in size, about 2 points.")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "logs/final_v2")
