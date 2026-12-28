"""The desk that receives the requests: shows what an erasure would touch, does it, keeps the certificate and repeats it when a backup comes back."""

from __future__ import annotations

from pathlib import Path

from .erase import Result, System, erase, namesakes, parts
from .names import level, tolerant
from .register import Register
from .store import load, save

WAY = "lineage + search"


class Unknown(LookupError):
    pass


class Desk:
    """Without a model nothing is guessed: the doubtful notes wait for a person, and the digests lose the sentences instead of being written again."""

    def __init__(self, database: Path, register: Register, judge=None, remake=None):
        self.database, self.register, self.judge, self.remake = database, register, judge, remake

    def _erase(self, system: System, customer: str, decided: dict[str, bool]) -> tuple[System, Result, list[dict]]:
        if customer not in system.people:
            raise Unknown(customer)
        who, waiting = system.people[customer], []

        def judge(p, others, part):
            if part in decided:
                return decided[part]
            if self.judge:
                return self.judge(p, others, part)
            waiting.append({"note": part, "could be": [o.id for o in others]})
            return False

        start = system
        if not self.remake:  # the digests made from their messages: out with every sentence that could be theirs
            start = System(system.people, system.texts, dict(system.pieces))
        result = erase(start, who, WAY, judge, self.remake or (lambda a, b: ""))
        if not self.remake:
            for i in result.touched:
                piece = system.pieces[i]
                if piece.store == "digest" and i in result.system.pieces:
                    result.system.pieces[i].body = " ".join(s for s in parts(piece) if not level(who, s))
                    if not result.system.pieces[i].body:
                        result.system.pieces.pop(i)
        seen: set[str] = set()
        return system, result, [w for w in waiting if not (w["note"] in seen or seen.add(w["note"]))]

    def preview(self, customer: str) -> dict:
        before, result, waiting = self._erase(load(self.database), customer, {})
        after = result.system
        return {
            "messages removed": len(before.texts) - len(after.texts),
            "messages redacted": [i for i, t in after.texts.items() if t.body != before.texts[i].body],
            "pieces removed": [i for i in before.pieces if i not in after.pieces],
            "pieces rewritten": [i for i, p in after.pieces.items() if p.body != before.pieces[i].body],
            "waiting for a person": waiting,
        }

    def erase(self, customer: str, decided: dict[str, bool] | None = None) -> dict:
        """`decided`: for each doubtful note of the preview, whether it is about this customer."""
        before, result, waiting = self._erase(load(self.database), customer, decided or {})
        who, after = before.people[customer], result.system
        save(self.database, before, after)
        now = load(self.database)
        found = sum(tolerant(who, x.body) and not namesakes(before, who, x.body) for x in [*now.texts.values(), *now.pieces.values()])
        return self.register.add(who, WAY, before, after, found, len(waiting)) | {"waiting for a person": waiting}

    def restored(self) -> list[dict]:
        """After bringing back a backup: erase again everybody who had asked for it."""
        return [self.erase(p.id) for p in self.register.returned(load(self.database))]
