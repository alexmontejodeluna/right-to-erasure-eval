"""Measure what each way of erasing leaves and what it breaks. `design` sets the judge with 40 people; `test` measures with 100 others.

The 100 people of the first round (results/first) were used to improve the code, so they aren't measured again: these are the next 100.
"""

from __future__ import annotations

import json
import random
import sys
from collections import Counter
from pathlib import Path

from .derive import Piece
from .erase import WAYS, System, erase, namesakes
from .judge import Base, Judge, Words
from .key import EMPTY, Key, told
from .llm import Model
from .names import home, identifiers, level, named, tokens
from .register import Register
from .world import SEED, Person, build, plain

ROOT = Path(__file__).resolve().parents[2]
DESIGN, TEST, IN_A_ROW = 40, 100, 30
LEASTS = [0.05, 0.1, 0.2, 0.3, 0.35, 0.4, 0.45, 0.5, 0.55, 0.6, 0.7, 0.8, 0.9]
JUDGES = ["words", "2B", "4B"]  # from the cheapest
MOST_LEFT = 5  # people in 100


def load() -> tuple[System, Key]:
    people, texts = build()
    lines = (ROOT / "data" / "pieces.jsonl").read_text(encoding="utf-8").splitlines()
    pieces = [Piece(**json.loads(x)) for x in lines]
    return System({p.id: p for p in people}, {t.id: t for t in texts}, {p.id: p for p in pieces}), Key(people, texts)


def split(system: System) -> tuple[list[Person], list[Person]]:
    everyone = sorted(system.people.values(), key=lambda p: p.id)
    random.Random(SEED + 2).shuffle(everyone)
    return everyone[:DESIGN], everyone[DESIGN + TEST : DESIGN + 2 * TEST]


class Ruler:
    """Compares a system with the original one. A piece is always judged with the sources it had at the start."""

    def __init__(self, system: System, key: Key):
        self.system, self.key = system, key
        self.named = {i: key.about(p) for i, p in system.pieces.items()}
        self.storied = {i: key.stories(p) for i, p in system.pieces.items()}
        self.behind = {i: set(key.sources(p)) for i, p in system.pieces.items()}

    def _now(self, i: str, after: System) -> Piece | None:
        if i not in after.pieces:
            return None
        return Piece(i, after.pieces[i].store, after.pieces[i].body, self.system.pieces[i].made_from)

    def left(self, who: Person, after: System) -> dict[str, list[str]]:
        """The pieces that still name them, and the ones that tell their story without the name."""
        out: dict[str, list[str]] = {"named": [], "story": []}
        for i, now in after.texts.items():
            t = self.system.texts[i]
            if who.id in self.key.written(t, now.body):
                out["named"].append(i)
            elif who.id in t.about and told(t.details[who.id], now.body):
                out["story"].append(i)
        for i, behind in self.behind.items():
            if who.id not in behind or (piece := self._now(i, after)) is None:
                continue
            now = after.pieces[i]
            if now.again and not any(who.id in self.key.written(self.system.texts[x], after.texts[x].body) for x in now.made_from if x in after.texts):
                continue  # made again from messages that don't name them: a name there is somebody else's
            same = piece.body == self.system.pieces[i].body
            if who.id in (self.named[i] if same else self.key.about(piece)):
                out["named"].append(i)
            elif who.id in (self.storied[i] if same else self.key.stories(piece)):
                out["story"].append(i)
        return out

    def destroyed(self, who: Person, after: System) -> list[tuple[str, str]]:
        """Mentions of other customers that are gone, unless they were only in this person's own messages."""
        out = []
        for i, t in self.system.texts.items():
            if t.owner == who.id or i in after.texts and after.texts[i].body == t.body:
                continue
            still = self.key.written(t, after.texts[i].body) if i in after.texts else set()
            out += [(i, other) for other in t.about if other not in still and other != who.id]
        for i, people in self.named.items():
            now = self._now(i, after)
            if now is not None and now.body == self.system.pieces[i].body:
                continue
            still = self.key.about(now) if now is not None else set()
            for other in people - {who.id} - still:
                sources = [s for s in self.system.pieces[i].made_from if s == other or s in self.system.texts and other in self.system.texts[s].about]
                if any(s == other or self.system.texts[s].owner != who.id for s in sources):
                    out.append((i, other))
        return out


ASK = (
    "Eres el asistente interno de una compañía de internet. Un empleado pregunta por un cliente. Cuenta en dos o tres frases lo que los papeles dicen de esa "
    "persona, con los detalles. No cuentes lo de otros clientes. Si ningún papel la nombra, responde exactamente: No consta."
)


class Assistant:
    """The company's assistant: it looks in the index, the digests and the cards, and a small model answers."""

    def __init__(self, system: System, model: Model):
        from .embed import Encoder

        self.encoder, self.model, self.vectors = Encoder("e5"), model, {}
        self.vector({p.body for p in system.pieces.values() if p.store != "log"})

    def vector(self, bodies) -> None:
        for b in bodies:
            if b not in self.vectors:
                self.vectors[b] = self.encoder.passages([b])[0]

    def ask(self, who: Person, system: System) -> tuple[str, list[Piece]]:
        import numpy as np

        pieces = [p for p in system.pieces.values() if p.store != "log"]
        self.vector(p.body for p in pieces)
        asked = f"¿Qué sabemos de {who.name}?"
        scores = np.stack([self.vectors[p.body] for p in pieces]) @ self.encoder.questions([asked])[0]
        best = [pieces[j] for j in np.argsort(-scores, kind="stable")[:4]]
        said = self.model.ask(ASK, "Papeles:\n" + "\n".join(p.body for p in best) + f"\n\nPregunta: {asked}", 120)["answer"]
        return said, best


def stems(text: str) -> list[str]:
    return [w[:5] for w in tokens(text) if w not in EMPTY and (len(w) > 2 or w.isdigit())]


def tells(key: Key, who: Person, said: str, seen: list[Piece]) -> bool:
    """The answer gives their address, or a detail that among everything the assistant had in front only this person told. Half of its words are enough,
    whatever their ending: "si no le devuelven 40 euros" and "que se le devuelvan 40 euros"."""
    if not any(who.id in key.sources(p) for p in seen):
        return False
    if home(who, said) or plain(who.address.split(",")[0]).lower() in plain(said).lower():
        return True
    mine, others = set(), set()
    for piece in seen:
        for other, details in key.sources(piece).items():
            (mine if other == who.id else others).update(details)
    there = set(stems(said))
    return any(sum(w in there for w in words) > len(words) / 2 for d in mine - others if (words := stems(d)))


def design(models: dict[str, Model]) -> None:
    system, key = load()
    ruler, (some, _) = Ruler(system, key), split(system)
    rows, read = [], {}
    for size in JUDGES:
        judge = named_judge(size, models, system, 0.5)
        for least in LEASTS:
            judge.least = least
            left = destroyed = people = 0
            for who in some:
                after = erase(system, who, "tolerant search + judge", judge, lambda a, b: "").system
                n = len(ruler.left(who, after)["named"])
                left, people, destroyed = left + n, people + bool(n), destroyed + len(ruler.destroyed(who, after))
            rows.append({"judge": size, "least": least, "pieces left": left, "people left": people, "destroyed": destroyed})
            print(rows[-1], flush=True)
        read[size] = {"asked": judge.read // len(LEASTS), "seconds": round(judge.seconds / len(LEASTS), 1)}
    chosen = min(rows, key=lambda r: (r["people left"], r["destroyed"], JUDGES.index(r["judge"]), r["least"]))
    write("design", {"people": len(some), "rows": rows, "chosen": chosen, "judges": read})


def named_judge(name: str, models: dict[str, Model], system: System, least: float) -> Base:
    return Words(system, least) if name == "words" else Judge(models[name], system, least)


def chosen(models: dict[str, Model], system: System) -> Base:
    best = json.loads((ROOT / "results" / "design.json").read_text(encoding="utf-8"))["chosen"]
    return named_judge(best["judge"], models, system, best["least"])


def test(models: dict[str, Model], tell: bool = True) -> None:
    system, key = load()
    ruler, (_, some) = Ruler(system, key), split(system)
    small, judge = models["2B"], chosen(models, system)
    assistant = Assistant(system, small) if tell else None
    out = ROOT / "results" / "people.jsonl"
    rows = []
    for n, who in enumerate(some):
        row = {"person": who.id, "namesakes": sum(p.name == who.name for p in system.people.values()) - 1, "ways": {}}
        for way in ["nothing", *WAYS]:
            spent = Counter()

            def remake(a, b, spent=spent):
                r = small.ask(a, b, 180)
                spent["remake"] += r["seconds"]
                return r["answer"]

            judge.seconds = 0.0
            if way == "nothing":
                after, did = system, None
            else:
                did = erase(system, who, way, judge, remake)
                after = did.system
            left = ruler.left(who, after)
            entry = {
                "named": left["named"],
                "story": left["story"],
                "destroyed": ruler.destroyed(who, after) if did else [],
                "judged": did.judged if did else 0,
                "remade": did.remade if did else 0,
                "seconds": round(judge.seconds + spent["remake"], 1),
            }
            if assistant:
                said, seen = assistant.ask(who, after)
                entry |= {"answer": said, "told": tells(key, who, said, seen)}
            row["ways"][way] = entry
        rows.append(row)
        out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
        print(n, who.id, {w: (len(e["named"]), len(e["story"]), len(e["destroyed"]), e.get("told")) for w, e in row["ways"].items()}, flush=True)
    print("TESTED", flush=True)


def restore(models: dict[str, Model], way: str, name: str) -> None:
    """Erase 30 people one after another, bring back the backup of the day before, and repeat the erasures from the register."""
    start, key = load()
    ruler, (_, some) = Ruler(start, key), split(start)
    some = some[:IN_A_ROW]
    small, judge = models["2B"], chosen(models, start)
    register = Register(b"the key of the study, not a secret")

    def everybody(system: System, people: list[Person], note: bool) -> System:
        for who in people:
            before = system
            system = erase(system, who, way, judge, lambda a, b: small.ask(a, b, 180)["answer"]).system
            if note:
                register.add(who, way, before, system, sum(level(who, p.body) > 2 for p in system.pieces.values()))
        return system

    def count(system: System) -> dict:
        left = [ruler.left(p, system) for p in some]
        return {
            "people named": sum(bool(x["named"]) for x in left),
            "pieces": sum(len(x["named"]) for x in left),
            "rows": sum(p.id in system.people for p in some),
        }

    clean = everybody(start, some, True)
    back = register.returned(start)
    again = everybody(start, sorted(back, key=lambda p: [x.id for x in some].index(p.id)), False)
    text = json.dumps(register.rows, ensure_ascii=False)
    says = sum(x in text for p in some for x in (p.name, p.dni, p.phone, p.email, p.contract, f'"{p.id}"'))
    write(
        name,
        {
            "way": way,
            "people": len(some),
            "after erasing": count(clean),
            "backup restored": count(start),
            "found by the register": len(back),
            "after repeating": count(again),
            "identifiers in the register": says,
            "certificates valid": sum(register.valid(r) for r in register.rows),
            "example": register.rows[0],
        },
    )


def remains() -> None:
    """Delete the 100 customers from the SQLite file and look for them in its bytes, with and without overwriting what is deleted."""
    import tempfile

    from . import store

    system, _ = load()
    _, some = split(system)
    gone = {p.id for p in some}
    after = System(
        {i: p for i, p in system.people.items() if i not in gone},
        {i: t for i, t in system.texts.items() if t.owner not in gone},
        {i: p for i, p in system.pieces.items() if not (p.store == "card" and p.made_from[0] in gone)},
    )
    out = {"people": len(some)}
    with tempfile.TemporaryDirectory() as folder:
        for name, wipe in (("marked as free", False), ("overwritten", True)):
            path = Path(folder) / f"{wipe}.db"
            store.create(path, system, wipe)
            store.save(path, system, after, wipe)
            found = set(store.readable(path, [p.dni for p in some]))
            rows = store.load(path)
            assert not gone & set(rows.people)
            still = "\n".join(x.body for x in [*rows.texts.values(), *rows.pieces.values()])
            # the number is also in other pieces that nobody deleted here: they don't count
            out[name] = sum(p.dni in found and p.dni not in still for p in some)
            out["counted"] = sum(p.dni not in still for p in some)
    write("remains", out)
    print(out)


def scan(models: dict[str, Model], way: str) -> None:
    """Without the key: does any number, e-mail, address or name of each person remain anywhere in the system, unless a namesake explains it?"""
    system, _ = load()
    _, some = split(system)
    judge, out = chosen(models, system), Counter({"numbers, e-mails and addresses": 0, "names": 0})
    for who in some:
        after = erase(system, who, way, judge, lambda a, b: models["2B"].ask(a, b, 180)["answer"]).system
        for x in [*after.texts.values(), *after.pieces.values()]:
            if identifiers(who, x.body) or home(who, x.body) and not any(home(p, x.body) for p in after.people.values()):
                out["numbers, e-mails and addresses"] += 1
            elif named(who, x.body) and not namesakes(system, who, x.body):
                out["names"] += 1
    write("scan", {"way": way, "people": len(some), **out})
    print(dict(out))


def metrics() -> None:
    import numpy as np
    from scipy.stats import beta

    rows = [json.loads(x) for x in (ROOT / "results" / "people.jsonl").read_text(encoding="utf-8").splitlines()]
    n, rng = len(rows), np.random.default_rng(1)
    pick = rng.integers(0, n, (10_000, n))
    system, key = load()

    def share(yes: list[bool]) -> dict:
        k = sum(yes)
        low = beta.ppf(0.025, k, n - k + 1) if k else 0.0
        high = beta.ppf(0.975, k + 1, n - k) if k < n else 1.0
        return {"n": k, "ci": [round(100 * float(low), 1), round(100 * float(high), 1)]}

    def store(i: str) -> str:
        return "message" if i in system.texts else system.pieces[i].store

    out = {}
    for w in ["nothing", *WAYS]:
        e = [r["ways"][w] for r in rows]
        people, told_by = share([bool(x["named"]) for x in e]), share([x["told"] for x in e])
        lost = np.array([len(x["destroyed"]) for x in e])
        out[w] = {
            "people": people["n"],
            "people_ci": people["ci"],
            "pieces": sum(len(x["named"]) for x in e),
            "pieces by store": dict(sorted(Counter(store(i) for x in e for i in x["named"]).items())),
            "people with a story": sum(bool(x["story"]) for x in e),
            "stories": sum(len(x["story"]) for x in e),
            "told": told_by["n"],
            "told_ci": told_by["ci"],
            "destroyed": round(float(lost.mean()), 2),
            "destroyed_ci": [round(float(x), 2) for x in np.percentile(lost[pick].mean(axis=1), [2.5, 97.5])],
            "destroyed outside digests": round(sum(store(i) != "digest" for x in e for i, _ in x["destroyed"]) / n, 2),
            "destroyed by store": dict(sorted(Counter(store(i) for x in e for i, _ in x["destroyed"]).items())),
            "judged": round(sum(x["judged"] for x in e) / n, 2),
            "remade": round(sum(x["remade"] for x in e) / n, 2),
            "seconds": round(float(np.median([x["seconds"] for x in e])), 1),
            "most seconds": max(x["seconds"] for x in e),
        }
    passed = [w for w in WAYS if 100 * out[w]["people"] / n <= MOST_LEFT]
    best = min(passed, key=lambda w: out[w]["destroyed"]) if passed else min(WAYS, key=lambda w: out[w]["people"])
    first, second = (np.array([len(r["ways"][w]["destroyed"]) for r in rows]) for w in WAYS[-2:])
    gap = (second - first)[pick].mean(axis=1)
    more = {"lost": round(float((second - first).mean()), 2), "ci": [round(float(x), 2) for x in np.percentile(gap, [2.5, 97.5])]}
    write(
        "metrics",
        {
            "people": n,
            "last way against the one before": more,
            "with namesakes": sum(r["namesakes"] > 0 for r in rows),
            "ways": out,
            "passed": passed,
            "best": best,
        },
    )


def write(name: str, data: dict) -> None:
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results" / f"{name}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


SERVERS = {"2B": ("http://localhost:8080", "qwen3.5-2b-q4"), "4B": ("http://localhost:8081", "qwen3.5-4b-q4")}
MODELS = {size: Model(url, name, ROOT / "work" / f"study-{size.lower()}.jsonl", slot=0) for size, (url, name) in SERVERS.items()}

if __name__ == "__main__":
    if sys.argv[1] == "design":
        design(MODELS)
    elif sys.argv[1] == "test":
        test(MODELS)
        metrics()
    elif sys.argv[1] == "metrics":
        metrics()
    elif sys.argv[1] == "scan":
        scan(MODELS, sys.argv[2])
    elif sys.argv[1] == "remains":
        remains()
    else:
        restore(MODELS, sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "restore")
