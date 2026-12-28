"""The desk that receives the requests: shows what an erasure would touch, does it, keeps the certificate and repeats it when a backup comes back."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from .erase import SENTENCE, Result, System, erase, namesakes
from .judge import Judge
from .llm import Model
from .names import identifiers, level, name_spans, tolerant
from .register import Register
from .store import load, save

WAY = "messages, then lineage"  # the README says why


class Unknown(LookupError):
    pass


class Undecided(Exception):
    """There are notes that could be about a namesake. Nothing was erased."""

    def __init__(self, notes: list[dict]):
        super().__init__(f"{len(notes)} notes need a decision")
        self.notes = notes


class Desk:
    """With a model, it decides about the namesakes and writes the digests and cards again. Without one nothing is guessed: the doubtful notes wait for a
    person, and the digests and cards only lose the sentences that could be theirs."""

    def __init__(self, database: Path, register: Register, model: Model | None = None, least: float = 0.05):
        self.database, self.register, self.model, self.least = database, register, model, least

    def _erase(self, system: System, customer: str, decided: dict[str, bool]) -> tuple[System, Result, list[dict]]:
        if customer not in system.people:
            raise Unknown(customer)
        who, waiting = system.people[customer], {}
        model = Judge(self.model, system, self.least) if self.model else None

        def judge(p, others, part):
            if decided.get(part) is not None:
                return decided[part]
            if model:
                return model(p, others, part)
            waiting[part] = {"note": part, "could be": [o.id for o in others]}
            return False

        def remake(prompt, text):
            return self.model.ask(prompt, text, 180)["answer"] if self.model else ""

        result = erase(system, who, WAY, judge, remake)
        if not self.model:
            shared = any(p.address == who.address for p in result.system.people.values())  # then the address alone doesn't point to them

            def theirs(sentence: str) -> bool:
                return identifiers(who, sentence) or bool(name_spans(who, sentence)) or not shared and level(who, sentence) > 0

            for i in result.touched:
                piece = system.pieces[i]
                if piece.store in ("digest", "card") and i in result.system.pieces:
                    body = " ".join(s for s in SENTENCE.split(piece.body) if not theirs(s))
                    if body:
                        result.system.pieces[i] = replace(result.system.pieces[i], body=body)
                    else:
                        result.system.pieces.pop(i)
        return system, result, list(waiting.values())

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
        """`decided`: for each doubtful note of the preview, whether it is about this customer. Without all of them it erases nothing: once the customer is
        gone, nobody could tell the notes apart."""
        before, result, waiting = self._erase(load(self.database), customer, decided or {})
        if waiting:
            raise Undecided(waiting)
        who, after = before.people[customer], result.system
        save(self.database, before, after)
        now = load(self.database)
        found = sum(tolerant(who, x.body) and not namesakes(before, who, x.body) for x in [*now.texts.values(), *now.pieces.values()])
        return self.register.add(who, WAY, before, after, found)

    def restored(self) -> list[dict]:
        """After bringing back a backup: erase again everybody who had asked for it. The ones with doubtful notes wait, with their notes."""
        out = []
        for p in self.register.returned(load(self.database)):
            try:
                out.append(self.erase(p.id))
            except Undecided as doubt:
                out.append({"waiting": p.id, "notes": doubt.notes})
        return out
