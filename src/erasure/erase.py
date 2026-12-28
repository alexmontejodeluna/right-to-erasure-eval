"""The ways of erasing a person. Each one gets the complete system and returns what is left of it.

A piece is made of parts (the messages of an index entry, the sentences of a digest, a whole card or log entry). The searches take out the parts that
match, so a digest doesn't disappear because of one sentence. The lineage makes the piece again from the sources that remain.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass, field, replace

from .derive import DIGEST, Piece
from .names import exact, first_only, identifiers, named, tolerant
from .world import Person, Text

SENTENCE = re.compile(r"(?<=[.!?])\s+(?=[A-ZÁÉÍÓÚÑ¿¡])")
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


def cut(system: System, matches: Callable[[str], bool]) -> tuple[System, list[str]]:
    """Take out of every message and piece the parts that match."""
    texts, pieces, touched = {}, {}, []
    for t in system.texts.values():
        left = [s for s in SENTENCE.split(t.body) if not matches(s)]
        if left == SENTENCE.split(t.body):
            texts[t.id] = t
        elif len(" ".join(left)) > 30:  # what remains is more than "Call note."
            texts[t.id] = replace(t, body=" ".join(left))
    for p in system.pieces.values():
        old = parts(p)
        left = [s for s in old if not matches(s)]
        if len(left) == len(old):
            pieces[p.id] = p
            continue
        touched.append(p.id)
        if left:
            pieces[p.id] = replace(p, body=join(p, left))
    return System(system.people, texts, pieces), touched


def database(system: System, who: Person) -> System:
    """The row and the messages under the customer's number."""
    people = {k: p for k, p in system.people.items() if k != who.id}
    return System(people, {k: t for k, t in system.texts.items() if t.owner != who.id}, dict(system.pieces))


def doubtful(who: Person, part: str) -> bool:
    """Only a name points to them: it could be a namesake. A number, an e-mail or their address leaves no doubt."""
    return not identifiers(who, part) and (named(who, part) or first_only(who, part))


def lineage(system: System, who: Person, remake: Callable[[str, str], str]) -> tuple[System, list[str]]:
    """Make again, without them, every piece that came from their row or their messages."""
    gone = {who.id, *(t.id for t in system.texts.values() if t.owner == who.id)}
    after = database(system, who)
    touched = []
    for piece in system.pieces.values():
        if not gone & set(piece.made_from):
            continue
        touched.append(piece.id)
        rest = [s for s in piece.made_from if s not in gone]
        if piece.store in ("card", "log") or not rest:  # a card is about one person, and an old answer is not worth repeating
            if piece.store == "card" and piece.id[1:] != who.id[1:]:
                continue
            after.pieces.pop(piece.id)
        elif piece.store == "index":
            after.pieces[piece.id] = replace(piece, made_from=rest, body="\n".join(f"Día {after.texts[s].day}. {after.texts[s].body}" for s in rest))
        else:
            body = remake(DIGEST, "Mensajes:\n" + "\n".join("- " + after.texts[s].body for s in rest))
            after.pieces[piece.id] = replace(piece, made_from=rest, body=body)
    return after, touched


def erase(system: System, who: Person, way: str, judge: Callable[[Person, str], bool], remake: Callable[[str, str], str]) -> Result:
    """`judge`: is this part about this person and not about a namesake? `remake`: ask the model again."""
    count = 0

    def about(part: str) -> bool:
        nonlocal count
        if not tolerant(who, part):
            return False
        if not doubtful(who, part):
            return True
        count += 1
        return judge(who, part)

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
        return Result(after, count, touched=touched)
    after, touched = lineage(system, who, remake)
    remade = sum(system.pieces[i].store == "digest" and i in after.pieces for i in touched)
    if way == "lineage":
        return Result(after, remade=remade, touched=touched)
    after, more = cut(after, about)
    return Result(after, count, remade, sorted({*touched, *more}))
