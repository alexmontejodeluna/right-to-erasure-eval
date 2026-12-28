"""The answer key: who really appears in each piece.

A person appears in a piece if it was made from something about them AND the text still points to them. When two of its sources are namesakes, each
sentence belongs to the one it describes better: the one whose problem it tells, or the one it names more precisely. A tie counts for both.
"""

from __future__ import annotations

import re

from .derive import Piece
from .names import level, tokens
from .world import Person, Text, plain

SENTENCE = re.compile(r"(?<=[.!?])\s+(?=[A-ZÁÉÍÓÚÑ¿¡])|\n")
EMPTY = set("a al con de del desde el en en la le los las no por porque que se si su un una y lo cada vez dia".split())


def told(detail: str, text: str) -> bool:
    """The text tells the detail: most of its words that mean something are there."""
    words = [w for w in tokens(detail) if w not in EMPTY]
    there = set(tokens(text))
    return sum(w in there for w in words) >= max(1, 0.7 * len(words))


class Key:
    def __init__(self, people: list[Person], texts: list[Text]):
        self.people, self.texts = {p.id: p for p in people}, {t.id: t for t in texts}

    def sources(self, piece: Piece) -> dict[str, list[str]]:
        """The people behind a piece, with what its sources tell about each one."""
        out: dict[str, list[str]] = {}
        for s in piece.made_from:
            if s in self.people:
                out.setdefault(s, [])
            else:
                for who, detail in self.texts[s].details.items():
                    out.setdefault(who, []).append(detail)
        return out

    def about(self, piece: Piece) -> set[str]:
        behind = self.sources(piece)
        found: set[str] = set()
        for part in SENTENCE.split(piece.body):
            levels = {i: n for i in behind if (n := level(self.people[i], part))}
            for i, n in levels.items():
                first = plain(self.people[i].first)
                score = (n if n == 4 else 0, any(told(d, part) for d in behind[i]), n)
                rivals = [
                    (m if m == 4 else 0, any(told(d, part) for d in behind[j]), m) for j, m in levels.items() if j != i and plain(self.people[j].first) == first
                ]
                if all(score >= r for r in rivals):
                    found.add(i)
        return found

    def stories(self, piece: Piece) -> set[str]:
        """Whose problem is still told, detail included, without saying whose it is."""
        behind, named = self.sources(piece), self.about(piece)
        told_by = {i: {d for d in details if any(told(d, part) for part in SENTENCE.split(piece.body))} for i, details in behind.items()}
        return {i for i, d in told_by.items() if i not in named and any(all(x not in o for j, o in told_by.items() if j != i) for x in d)}
