"""The ways of erasing a person. Each one gets the complete system and returns what is left of it.

A piece is made of parts: the messages of an index entry, the sentences of a digest, a whole card or log entry. A search takes out the parts that
match, so a digest doesn't disappear because of one sentence. It takes out a whole message of the index, because it can't tell whose it was. Once the
lineage has removed the person's own messages, any mention left is inside somebody else's, and only that sentence goes.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass, field, replace

from .derive import DIGEST, Piece
from .names import exact, first_only, home, identifiers, level, spans, tolerant
from .world import Person, Text

SENTENCE = re.compile(r"(?<=[.!?])\s+(?=[A-ZÁÉÍÓÚÑ¿¡])")
Judge = Callable[[Person, list[Person], str], bool]
WAYS = ["database only", "exact search", "tolerant search", "tolerant search + judge", "lineage", "lineage + search"]


@dataclass
class System:
    people: dict[str, Person]
    texts: dict[str, Text]
    pieces: dict[str, Piece]


@dataclass
class Result:
    system: System
    judged: int = 0  # parts that the judge read
    remade: int = 0  # pieces written again by the model
    touched: list[str] = field(default_factory=list)


def parts(piece: Piece) -> list[str]:
    if piece.store == "index":
        return piece.body.split("\n")
    return SENTENCE.split(piece.body) if piece.store == "digest" else [piece.body]


def join(piece: Piece, left: list[str]) -> str:
    return ("\n" if piece.store == "index" else " ").join(left)


def redact(body: str, matches: Callable[[str], bool]) -> str:
    """The text without the sentences that match, or nothing if what remains says nothing."""
    old = SENTENCE.split(body)
    left = [x for x in old if not matches(x)]
    return body if len(left) == len(old) else " ".join(left) if len(" ".join(left)) > 45 else ""


def cut(system: System, matches: Callable[[str], bool], own_gone: bool = False) -> tuple[System, list[str]]:
    """Take out of every message and piece the parts that match."""
    texts, pieces, touched = {}, {}, []
    for t in system.texts.values():
        if body := redact(t.body, matches):
            texts[t.id] = t if body == t.body else replace(t, body=body)
    for p in system.pieces.values():
        old = parts(p)
        left = [redact(x, matches) if own_gone and p.store == "index" else "" if matches(x) else x for x in old]
        if left == old:
            pieces[p.id] = p
            continue
        touched.append(p.id)
        if any(left):
            pieces[p.id] = replace(p, body=join(p, [x for x in left if x]))
    return System(system.people, texts, pieces), touched


def database(system: System, who: Person) -> System:
    """The row and the messages under the customer's number."""
    people = {k: p for k, p in system.people.items() if k != who.id}
    return System(people, {k: t for k, t in system.texts.items() if t.owner != who.id}, dict(system.pieces))


def namesakes(system: System, who: Person, part: str) -> list[Person]:
    """The other customers that the same words of this part could name. None if it carries something that only `who` has."""
    if identifiers(who, part) or home(who, part):
        return []
    mine = spans(who, part)
    return [
        p
        for p in system.people.values()
        if p.id != who.id and first_only(p, part) and tolerant(p, part) and any(a < d and c < b for a, b in mine for c, d in spans(p, part))
    ]


def lineage(system: System, who: Person, remake: Callable[[str, str], str]) -> tuple[System, list[str]]:
    """Make again, without them, every piece that came from their row or their messages.

    Their card goes. The index is rebuilt and the digests are written again from the other messages. An old answer of the assistant can't be made again: it goes
    if it points to them in any way, even by the first name alone, and stays if their message was only on the table.
    """
    gone = {who.id, *(t.id for t in system.texts.values() if t.owner == who.id)}
    after = database(system, who)
    touched = []
    for piece in system.pieces.values():
        if not gone & set(piece.made_from) or piece.store == "log" and not level(who, piece.body):
            continue
        touched.append(piece.id)
        rest = [s for s in piece.made_from if s not in gone and s in after.texts]
        if piece.store in ("card", "log") or not rest:
            after.pieces.pop(piece.id)
        elif piece.store == "index":
            after.pieces[piece.id] = replace(piece, made_from=rest, body="\n".join(f"Día {after.texts[s].day}. {after.texts[s].body}" for s in rest))
        else:
            body = remake(DIGEST, "Mensajes:\n" + "\n".join("- " + after.texts[s].body for s in rest))
            after.pieces[piece.id] = replace(piece, made_from=rest, body=body)
    return after, touched


def erase(system: System, who: Person, way: str, judge: Judge, remake: Callable[[str, str], str]) -> Result:
    """`judge(who, others, part)`: is this part about `who`, and not about one of the other customers it could be about? `remake`: ask the model again."""
    asked = 0

    def about(part: str) -> bool:
        nonlocal asked
        if not tolerant(who, part):
            return False
        others = namesakes(system, who, part)
        asked += bool(others)
        return not others or judge(who, others, part)

    if way == "database only":
        return Result(database(system, who))
    if way == "exact search":
        after, touched = cut(database(system, who), lambda s: exact(who, s))
        return Result(after, touched=touched)
    if way == "tolerant search":
        after, touched = cut(database(system, who), lambda s: tolerant(who, s))
        return Result(after, touched=touched)
    if way == "tolerant search + judge":
        after, touched = cut(database(system, who), about)
        return Result(after, asked, touched=touched)
    after, touched = lineage(system, who, remake)
    remade = sum(system.pieces[i].store == "digest" and i in after.pieces for i in touched)
    if way == "lineage":
        return Result(after, remade=remade, touched=touched)
    after, more = cut(after, about, own_gone=True)
    return Result(after, asked, remade, sorted({*touched, *more}))
