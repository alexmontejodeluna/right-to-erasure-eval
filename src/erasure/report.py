"""The README says what the results say.

python -m erasure.report --write   fills the tables of the README from results/
python -m erasure.report           fails if a table or one of the sentences with figures doesn't match (it runs in CI)
"""

from __future__ import annotations

import json
import re
import sys

from .assets import ROOT
from .erase import WAYS
from .plotting import NAMES, draw
from .sentences import figures

README = ROOT / "README.md"


def load(name: str) -> dict:
    return json.loads((ROOT / "results" / f"{name}.json").read_text(encoding="utf-8"))


def table(metrics: dict) -> str:
    rows = [
        "| Way of erasing | People still named, of 100 | Pieces that name them | The assistant still tells something "
        "| Other customers' mentions lost, per request | Model time |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for w in WAYS:
        d = metrics["ways"][w]
        name = f"**{NAMES[w]}**" + (" (chosen)" if w in metrics["passed"] else " (best, not good enough)") if w == metrics["best"] else NAMES[w]
        seconds = f"{d['seconds']:.0f} s" if d["seconds"] >= 1 else "–"
        rows.append(
            f"| {name} | {d['people']} ({d['people_ci'][0]:.0f}–{d['people_ci'][1]:.0f}) | {d['pieces']} "
            f"| {d['told']} ({d['told_ci'][0]:.0f}–{d['told_ci'][1]:.0f}) "
            f"| {d['destroyed']:.1f} ({d['destroyed_ci'][0]:.1f}–{d['destroyed_ci'][1]:.1f}) | {seconds} |"
        )
    return "\n".join(rows)


def expected() -> tuple[dict[str, str], list[str]]:
    metrics = load("metrics")
    return {"ways": table(metrics)}, figures(metrics, load("design"), load("restore"), load("remains"), load("reading"))


def fill(text: str, tables: dict[str, str]) -> str:
    for name, body in tables.items():
        text, n = re.subn(rf"(<!-- {name} -->\n).*?(<!-- /{name} -->)", lambda m, body=body: m[1] + body + "\n" + m[2], text, flags=re.S)
        if n != 1:
            raise SystemExit(f"README: the marks of the table {name} are missing")
    return text


def main() -> None:
    text = README.read_text(encoding="utf-8")
    tables, sentences = expected()
    if "--write" in sys.argv:
        text = fill(text, tables)
        README.write_text(text, encoding="utf-8")
        (ROOT / "docs" / "left.svg").write_text(draw(load("metrics")), encoding="utf-8")
    flat = " ".join(text.split())
    wrong = [s for s in sentences if " ".join(s.split()) not in flat]
    if fill(text, tables) != text:
        wrong.append("a table is not the one of the results")
    if (ROOT / "docs" / "left.svg").read_text(encoding="utf-8") != draw(load("metrics")):
        wrong.append("the figure is not the one of the results")
    for s in wrong:
        print("NOT IN THE README:", s)
    if wrong:
        raise SystemExit(1)
    print(f"README: {len(tables)} tables, the figure and {len(sentences)} sentences match the results")


if __name__ == "__main__":
    main()
