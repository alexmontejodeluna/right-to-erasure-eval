"""The answer key: who really appears in each piece.

A person appears in a piece if it was made from something about them AND the text still names them in some way. A namesake's name doesn't count, and
neither does a summary that left them out.
"""

from __future__ import annotations

from .derive import Piece
from .names import first_only, tolerant
from .world import Person, Text


class Key:
    def __init__(self, people: list[Person], texts: list[Text]):
        self.people, self.texts = {p.id: p for p in people}, {t.id: t for t in texts}

    def about(self, piece: Piece) -> set[str]:
        ids: set[str] = set()
        for s in piece.made_from:
            ids |= {s} if s in self.people else set(self.texts[s].about)
        return {i for i in ids if self.names(self.people[i], piece.body)}

    @staticmethod
    def names(p: Person, body: str) -> bool:
        return tolerant(p, body) or first_only(p, body)
