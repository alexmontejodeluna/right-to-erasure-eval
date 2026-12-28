"""When a note could be about several customers with the same name: who is it, from what each one told the company?

Two ways of deciding. `Words` compares the words around the name with the messages of each customer. `Judge` asks a local model.
"""

from __future__ import annotations

from .erase import System
from .key import EMPTY
from .llm import Model
from .names import spans, tokens
from .world import Person

WHICH = (
    "Una nota de una compañía de internet nombra a un cliente, y hay varios clientes que se llaman igual o casi igual. Lee lo que ha contado cada uno a la "
    "compañía y di quién es el de la nota. Fíjate en el problema que la nota cuenta de esa persona y en sus detalles. Responde solo con el número del cliente."
)
MOST = 5  # customers that fit in one question
AROUND = 14  # words before and after the name


class Base:
    """`least`: how likely it has to be that the note is about this person to erase it. A low value erases in case of doubt."""

    def __init__(self, system: System, least: float = 0.5):
        self.least, self.seconds, self.read = least, 0.0, 0
        self.told: dict[str, list[str]] = {}
        for t in system.texts.values():
            self.told.setdefault(t.owner, []).append(t.body)

    def __call__(self, who: Person, others: list[Person], part: str) -> bool:
        return self.probability(who, others, part) >= self.least


class Words(Base):
    """0.5 when this person and the best of the others fit the note equally well."""

    def probability(self, who: Person, others: list[Person], part: str) -> float:
        a, b = spans(who, part)[0]
        near = [w for w in (*tokens(part[:a])[-AROUND:], *tokens(part[b:])[:AROUND]) if w not in EMPTY and len(w) > 2]

        def fit(p: Person) -> float:
            return max((sum(w in set(tokens(x)) for w in near) for x in self.told.get(p.id, [])), default=0) / max(len(near), 1)

        self.read += 1
        return 0.5 + (fit(who) - max(map(fit, others))) / 2


class Judge(Base):
    def __init__(self, model: Model, system: System, least: float = 0.5):
        super().__init__(system, least)
        self.model = model

    def probability(self, who: Person, others: list[Person], part: str) -> float:
        everyone = sorted([who, *others[: MOST - 1]], key=lambda p: p.id)
        a, b = spans(who, part)[0]
        known = "\n".join(f"Cliente {i}: {p.name}, {p.address}.\n" + "\n".join(f"- {x}" for x in self.told.get(p.id, [])) for i, p in enumerate(everyone, 1))
        choices = tuple(str(i) for i in range(1, len(everyone) + 1))
        out = self.model.ask(WHICH, f"{known}\n\nNota: {part}\n\n¿Qué cliente es «{part[a:b]}» en la nota?", 1, choices)
        self.seconds += out["seconds"]
        self.read += 1
        return out["choices"][str(everyone.index(who) + 1)] / max(sum(out["choices"].values()), 1e-9)
