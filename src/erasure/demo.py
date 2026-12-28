"""Data of the web demo (docs/data.js): the real papers of a few invented customers after each way of erasing, and the totals of the 100."""

from __future__ import annotations

import json
import random
import re

from .assets import ROOT
from .erase import WAYS, erase
from .key import SENTENCE
from .names import level, spans
from .study import Ruler, chosen, load
from .world import FIRST, LAST, plain, slip

SHOWN = ROOT / "data" / "shown.json"  # the customers of the page, chosen by hand among the 100 after measuring


def pieces(body: str) -> list[str]:
    """The sentences of a text, each one with the blank or the new line that follows it."""
    cuts = [0, *(m.end() for m in SENTENCE.finditer(body)), len(body)]
    return [body[a:b] for a, b in zip(cuts, cuts[1:], strict=False) if b > a]


def kept(before: str, after: str) -> list[int] | None:
    """Which sentences remain, or None if the text was written again. Each line that remains is part of one line of the original."""
    flags: list[int] = []
    left = after.split("\n")
    for line in before.split("\n"):
        old = [x.strip() for x in pieces(line)]
        new = [x.strip() for x in pieces(left[0])] if left else [None]
        rest = iter(old)
        if all(x in rest for x in new):
            left.pop(0)
            flags += [int(x in new) for x in old]
        else:
            flags += [0] * len(old)
    return None if left else flags


def build(models: dict) -> dict:
    system, key = load()
    ruler = Ruler(system, key)
    measured = {r["person"]: r for r in map(json.loads, (ROOT / "results" / "people.jsonl").read_text(encoding="utf-8").splitlines())}
    judge = chosen(models, system)
    out = {"ways": WAYS, "people": [], "first": FIRST, "last": LAST}
    for code in json.loads(SHOWN.read_text(encoding="utf-8")):
        who = system.people[code]
        states = {w: erase(system, who, w, judge, lambda a, b: models["2B"].ask(a, b, 180)["answer"]).system for w in WAYS}
        bodies = {**{t.id: t.body for t in system.texts.values()}, **{p.id: p.body for p in system.pieces.values()}}
        after = {w: {**{t.id: t.body for t in s.texts.values()}, **{p.id: p.body for p in s.pieces.values()}} for w, s in states.items()}
        ids = [i for i, t in system.texts.items() if code in t.about]
        ids += [i for i in system.pieces if code in ruler.behind[i]]
        lost: dict[str, dict[str, list[str]]] = {w: {} for w in WAYS}
        for w in WAYS:
            for i, other in measured[code]["ways"][w]["destroyed"]:
                lost[w].setdefault(i, []).append(other)
        ids += [i for i in sorted({i for x in lost.values() for i in x}) if i not in ids]
        papers = []
        for i in ids:
            parts = pieces(bodies[i])
            paper = {
                "id": i,
                "store": "message" if i in system.texts else system.pieces[i].store,
                "parts": [{"t": x, "me": spans(who, x) if code in ruler.behind.get(i, {code}) else []} for x in parts],
                "after": {},
                "lost": {w: [n for n, x in enumerate(parts) if any(level(system.people[o], x) for o in others)] for w in WAYS if (others := lost[w].get(i))},
            }
            for w in WAYS:
                if i not in after[w]:
                    paper["after"][w] = [0] * len(parts)
                elif after[w][i] != bodies[i]:
                    flags = kept(bodies[i], after[w][i])
                    paper["after"][w] = flags if flags is not None else {"again": after[w][i], "me": spans(who, after[w][i])}
            told = measured[code]["ways"]["nothing"]
            if paper["after"] or i in told["named"] or i in told["story"]:
                papers.append(paper)
        again = {w: sum(len(lost[w].get(p["id"], [])) for p in papers if isinstance(p["after"].get(w), dict)) for w in WAYS}
        out["people"].append(
            {
                "id": code,
                "name": who.name,
                "first": who.first,
                "contract": who.contract,
                "phone": who.phone,
                "twins": measured[code]["namesakes"],
                "papers": papers,
                "ways": {
                    w: {k: measured[code]["ways"][w][k] for k in ("named", "story", "told", "answer")}
                    | {"lost": len(measured[code]["ways"][w]["destroyed"]) - again.get(w, 0), "again": again.get(w, 0)}
                    for w in ["nothing", *WAYS]
                },
            }
        )
    metrics = json.loads((ROOT / "results" / "metrics.json").read_text(encoding="utf-8"))
    out["totals"] = metrics["ways"]
    one = system.people[json.loads(SHOWN.read_text(encoding="utf-8"))[0]]
    short = (FIRST[one.first] or one.first).lower()
    note = f"hablar con {short} {slip(plain(one.last1).lower(), random.Random(4))} q sigue sin internet"
    out["try"] = {k: getattr(one, k) for k in ("first", "last1", "last2", "dni", "phone", "email", "address", "contract")} | {"note": note}
    out["restore"] = json.loads((ROOT / "results" / "restore.json").read_text(encoding="utf-8"))
    return out


def main() -> None:
    from .study import MODELS

    text = json.dumps(build(MODELS), ensure_ascii=False, separators=(",", ":"))
    (ROOT / "docs" / "data.js").write_text(
        "const D = " + re.sub(r"</", r"<\\/", text) + ";\nif (typeof module !== 'undefined') module.exports = D;\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
