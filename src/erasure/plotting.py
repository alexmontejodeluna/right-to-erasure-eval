"""The figure of the README, drawn from results/metrics.json."""

from __future__ import annotations

import json
from html import escape

from .assets import ROOT
from .erase import WAYS

INK, SOFT, EDGE, RED = "#14213d", "#4a5872", "#c3cedb", "#c81e3a"
NAMES = {
    "database only": "Database only",
    "exact search": "+ exact search",
    "tolerant search": "+ search that forgives slips",
    "tolerant search + judge": "+ a model for the doubts",
    "lineage": "Lineage",
    "lineage + search": "Lineage, then search",
    "messages, then lineage": "Search messages, then lineage",
}
TITLES = [
    ("people", "People still named", "of 100"),
    ("told", "The assistant still tells something", "people of 100"),
    ("destroyed", "Other customers' mentions lost", "per request"),
]
LEFT, WIDE, GAP, ROW, TOP = 262, 190, 92, 44, 92


def draw(metrics: dict) -> str:
    width, height = LEFT + 3 * WIDE + 3 * GAP, TOP + ROW * len(WAYS) + 24
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" font-family="system-ui,-apple-system,Segoe UI,Helvetica,Arial,sans-serif" font-size="15">',
        f'<rect width="{width}" height="{height}" fill="#fff"/>',
    ]
    for k, (field, title, unit) in enumerate(TITLES):
        x = LEFT + k * (WIDE + GAP)
        top = 100 if k < 2 else max(metrics["ways"][w]["destroyed_ci"][1] for w in WAYS) or 1
        out.append(
            f'<text x="{x}" y="36" font-weight="700" fill="{INK}">{escape(title)}</text><text x="{x}" y="57" fill="{SOFT}" font-size="13.5">{unit}</text>'
        )
        for i, w in enumerate(WAYS):
            d, y = metrics["ways"][w], TOP + i * ROW
            low, high = (d[f"{field}_ci"][j] / top * WIDE for j in (0, 1))
            value = d[field]
            out.append(f'<rect x="{x}" y="{y}" width="{max(value / top * WIDE, 1):.1f}" height="18" fill="{INK if k < 2 else RED}"/>')
            if high > low:
                out.append(
                    f'<path d="M{x + low:.1f} {y + 25}H{x + high:.1f}M{x + low:.1f} {y + 22}v6M{x + high:.1f} {y + 22}v6" stroke="{SOFT}" stroke-width="1.2" fill="none"/>'
                )
            out.append(
                f'<text x="{x + max(value, 0) / top * WIDE + 8:.1f}" y="{y + 14.5}" fill="{INK}" font-weight="700">{value:.0f}</text>'
                if k < 2
                else f'<text x="{x + max(value, 0) / top * WIDE + 8:.1f}" y="{y + 14.5}" fill="{INK}" font-weight="700">{value:.1f}</text>'
            )
    for i, w in enumerate(WAYS):
        y = TOP + i * ROW
        out.append(f'<path d="M20 {y - 10}H{width - 20}" stroke="{EDGE}" stroke-width="1"/>')
        out.append(
            f'<text x="20" y="{y + 15}" fill="{INK}"{" font-weight=" + chr(34) + "700" + chr(34) if w in metrics["passed"] else ""}>{escape(NAMES[w])}</text>'
        )
    return "\n".join([*out, "</svg>"]) + "\n"


if __name__ == "__main__":
    (ROOT / "docs" / "left.svg").write_text(draw(json.loads((ROOT / "results" / "metrics.json").read_text(encoding="utf-8"))), encoding="utf-8")
