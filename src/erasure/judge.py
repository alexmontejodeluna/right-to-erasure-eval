"""When a note could be about several customers with the same name, a local model says which one, from what each one told the company."""

from __future__ import annotations

from .erase import System
from .llm import Model
from .world import Person

WHICH = (
    "Eres el responsable de datos de una compañía de internet. Una nota nombra a un cliente, y hay varios clientes que se llaman igual o casi igual. "
    "Lee lo que consta de cada uno y di de quién habla la nota. Fíjate en el nombre completo, en el motivo y en los detalles. "
    "Responde solo con el número del cliente, o 0 si no se puede saber."
)
MOST = 5  # customers that fit in one question


class Judge:
    """`least`: a part is erased unless the model is surer than this that it is about somebody else. "It can't be known" counts as a doubt, not as a no."""

    def __init__(self, model: Model, system: System, least: float = 0.5):
        self.model, self.system, self.least, self.seconds, self.read = model, system, least, 0.0, 0
        self.told: dict[str, list[str]] = {}
        for t in system.texts.values():
            self.told.setdefault(t.owner, []).append(t.body)

    def probability(self, who: Person, others: list[Person], part: str) -> float:
        everyone = sorted([who, *others[: MOST - 1]], key=lambda p: p.id)
        lines = [f"Cliente {i}: {p.name}, {p.address}. " + " ".join(f"[{b}]" for b in self.told.get(p.id, [])) for i, p in enumerate(everyone, 1)]
        choices = tuple(str(i) for i in range(len(everyone) + 1))
        out = self.model.ask(WHICH, "\n".join(lines) + f"\n\nNota: {part}\n\nNúmero del cliente:", 1, choices)
        self.seconds += out["seconds"]
        self.read += 1
        chance = out["choices"]
        return (chance[str(everyone.index(who) + 1)] + chance["0"]) / max(sum(chance.values()), 1e-9)

    def __call__(self, who: Person, others: list[Person], part: str) -> bool:
        return self.probability(who, others, part) >= self.least
