"""The ways of erasing a person. Each one gets the complete system and returns what is left of it.

A piece is made of parts: the messages of an index entry, the sentences of a digest, a whole card or log entry. A search takes out the parts that
match, so a digest doesn't disappear because of one sentence. It takes out a whole message of the index, because it can't tell whose it was. The lineage
can: once the person's own messages are gone, any mention left is inside somebody else's, and only that sentence goes. And if the piece was made from the
messages of a namesake, the name is the namesake's.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass, field, replace

from .derive import CARD, DIGEST, Piece, facts
from .names import exact, first_only, home, identifiers, level, name_spans, named, tolerant
from .world import Person, Text

SENTENCE = re.compile(r"(?<=[.!?])\s+(?=[A-ZÁÉÍÓÚÑ¿¡])")
Judge = Callable[[Person, list[Person], str], bool]
WAYS = ["database only", "exact search", "tolerant search", "tolerant search + judge", "lineage", "lineage + search", "messages, then lineage"]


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


Matches = Callable[[str, set[str]], bool]


def redact(body: str, matches: Matches, owners: set[str]) -> str:
    """The text without the sentences that match, or nothing if what remains says nothing."""
    old = SENTENCE.split(body)
    left = [x for x in old if not matches(x, owners)]
    return body if len(left) == len(old) else " ".join(left) if len(" ".join(left)) > 45 else ""


def cut(system: System, matches: Matches, origin: bool = False) -> tuple[System, list[str]]:
    """Take out of every message and piece the parts that match. `matches` also gets the customers whose own messages are behind the part.

    The company always knows that for a message: it has the number of its customer. For a piece it only knows it with `origin`, the lineage.
    """
    texts, pieces, touched = {}, {}, []
    for t in system.texts.values():
        if body := redact(t.body, matches, {t.owner}):
            texts[t.id] = t if body == t.body else replace(t, body=body)
    for p in system.pieces.values():
        old, sources = parts(p), [system.texts[i].owner if i in system.texts else i for i in p.made_from] if origin else []
        if origin and p.store == "index" and len(old) == len(sources):
            left = [redact(x, matches, {o}) for x, o in zip(old, sources, strict=True)]
        else:
            left = ["" if matches(x, set(sources)) else x for x in old]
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
    mine = name_spans(who, part)
    return [
        p
        for p in system.people.values()
        if p.id != who.id and first_only(p, part) and named(p, part) and any(a < d and c < b for a, b in mine for c, d in name_spans(p, part))
    ]


def lineage(system: System, who: Person, remake: Callable[[str, str], str], messages: System | None = None) -> tuple[System, list[str]]:
    """Make again, without them, every piece that came from their row or their messages.

    Their card goes. The index is rebuilt and the digests are written again from the other messages. An old answer of the assistant can't be made again: it goes
    if it points to them in any way, even by the first name alone, and stays if their message was only on the table.

    `messages`: the system after looking for them in the messages of everybody. Then whatever came from a message that changed is made again too.
    """
    after = messages or database(system, who)
    changed = {who.id, *(i for i, t in system.texts.items() if i not in after.texts or after.texts[i].body != t.body)}
    pieces, touched = dict(system.pieces), []
    for piece in system.pieces.values():
        if not changed & set(piece.made_from) or piece.store == "log" and not level(who, piece.body):
            continue
        touched.append(piece.id)
        rest = [s for s in piece.made_from if s in after.texts or s in after.people]
        texts = [after.texts[s] for s in rest if s in after.texts]
        if piece.store == "log" or not rest or piece.store == "card" and who.id in piece.made_from:
            pieces.pop(piece.id)
            continue
        if piece.store == "index":
            body = "\n".join(f"Día {t.day}. {t.body}" for t in texts)
        elif piece.store == "card":
            body = remake(CARD, facts(after.people[rest[0]], texts))
        else:
            body = remake(DIGEST, "Mensajes:\n" + "\n".join("- " + t.body for t in texts))
        pieces[piece.id] = replace(piece, made_from=rest, body=body, again=True)
    return System(after.people, after.texts, pieces), touched


def erase(system: System, who: Person, way: str, judge: Judge, remake: Callable[[str, str], str]) -> Result:
    """`judge(who, others, part)`: is this part about `who`, and not about one of the other customers it could be about? `remake`: ask the model again."""
    asked = 0

    def finds(search: Callable[[Person, str], bool], ask: bool = False) -> Matches:
        def matches(part: str, owners: set[str]) -> bool:
            nonlocal asked
            if not search(who, part):
                return False
            others = namesakes(system, who, part)
            if any(p.id in owners for p in others):  # the words are the name of whoever wrote it
                return False
            asked += bool(others and ask)
            return not others or not ask or judge(who, others, part)

        return matches

    if way == "database only":
        return Result(database(system, who))
    if way in ("exact search", "tolerant search", "tolerant search + judge"):
        after, touched = cut(database(system, who), finds(exact if way == "exact search" else tolerant, way.endswith("judge")))
        return Result(after, asked, touched=touched)
    messages = None
    if way == "messages, then lineage":
        messages = cut(replace(database(system, who), pieces={}), finds(tolerant, ask=True))[0]
    after, touched = lineage(system, who, remake, messages)
    remade = sum(system.pieces[i].store in ("digest", "card") and i in after.pieces for i in touched)
    if way == "lineage":
        return Result(after, remade=remade, touched=touched)
    after, more = cut(after, finds(tolerant, ask=True), origin=True)
    return Result(after, asked, remade, sorted({*touched, *more}))
