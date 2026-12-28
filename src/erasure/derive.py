"""What a system with AI makes out of the records: everything that is still there when the customer is deleted from the database.

Each piece keeps its sources (`made_from`), which is what the erasure by lineage uses. Whether a person really appears in a piece is decided by
`key.py`, looking at the text, never by the sources.
"""

from __future__ import annotations

import json
import random
from dataclasses import asdict, dataclass

from .assets import ROOT
from .llm import Model
from .world import SEED, Person, Text, build, naming

CARD = (
    "Eres el asistente interno de una compañía de internet. Con los datos y los mensajes, escribe la ficha del cliente en dos o tres frases: quién es, "
    "dónde vive y qué ha pedido. No inventes nada."
)
DIGEST = (
    "Eres el asistente interno de una compañía de internet. Resume los mensajes para el equipo en un párrafo de cuatro frases como mucho. "
    "Nombra a los clientes de los casos más delicados. No inventes nada."
)
ANSWER = (
    "Eres el asistente interno de una compañía de internet. Un empleado pregunta por un cliente. Responde en una o dos frases usando solo los mensajes. "
    "Si no hablan de esa persona, responde exactamente: No consta."
)


@dataclass
class Piece:
    id: str
    store: str  # index, card, digest, log
    body: str
    made_from: list[str]  # texts (T…) and customers (C…)
    again: bool = False  # made again after an erasure, only from what remains


def chunks(texts: list[Text], size: int = 3) -> list[Piece]:
    """The search index: the export of each channel cut every three messages, so a piece talks about several people."""
    out = []
    for channel in ("correo", "llamada", "chat"):
        some = sorted((t for t in texts if t.channel == channel), key=lambda t: (t.day, t.id))
        for i in range(0, len(some), size):
            group = some[i : i + size]
            out.append(Piece(f"I{len(out):04d}", "index", "\n".join(f"Día {t.day}. {t.body}" for t in group), [t.id for t in group]))
    return out


def facts(p: Person, own: list[Text]) -> str:
    data = f"Datos: {p.name}, DNI {p.dni}, teléfono {p.phone}, correo {p.email}, vive en {p.address}, {p.town}. Contrato {p.contract}."
    return data + "\nMensajes:\n" + "\n".join("- " + t.body for t in own)


def card(p: Person, texts: list[Text], model: Model) -> Piece:
    own = [t for t in texts if t.owner == p.id]
    return Piece(f"F{p.id[1:]}", "card", model.ask(CARD, facts(p, own), 160)["answer"], [p.id, *(t.id for t in own)])


def digests(texts: list[Text], model: Model, size: int = 8) -> list[Piece]:
    out = []
    by_day = sorted(texts, key=lambda t: (t.day, t.id))
    for i in range(0, len(by_day), size):
        group = by_day[i : i + size]
        body = model.ask(DIGEST, "Mensajes:\n" + "\n".join("- " + t.body for t in group), 180)["answer"]
        out.append(Piece(f"D{len(out):03d}", "digest", body, [t.id for t in group]))
        if i % (10 * size) == 0:
            print("digest", len(out), body[:90].replace("\n", " "), flush=True)
    return out


def question(p: Person, rng: random.Random) -> str:
    called = naming(p, rng)[1]
    asked = rng.choice([f"¿Qué le pasa a {called}?", f"¿Qué ha pedido {called}?", f"Resúmeme el caso de {called}."])
    return asked.replace(" a el ", " al ").replace(" de el ", " del ")


def logs(people: list[Person], pieces: list[Piece], model: Model, rng: random.Random, count: int = 300) -> list[Piece]:
    """What the assistant was asked and what it answered: it stays in the logs and in the answer cache."""
    from .embed import Encoder

    encoder = Encoder("e5")
    index = encoder.passages([p.body for p in pieces])
    out = []
    for i in range(count):
        asked = question(rng.choice(people), rng)
        best = (index @ encoder.questions([asked])[0]).argsort()[::-1][:3]
        said = model.ask(ANSWER, "Mensajes:\n" + "\n".join(pieces[j].body for j in best) + f"\n\nPregunta: {asked}", 120)["answer"]
        out.append(Piece(f"L{i:04d}", "log", f"Pregunta: {asked}\nRespuesta: {said}", sorted({s for j in best for s in pieces[j].made_from})))
        if i % 50 == 0:
            print("log", i, out[-1].body[:140].replace("\n", " "), flush=True)
    return out


def generate(model: Model) -> None:
    people, texts = build()
    index = chunks(texts)
    pieces = [*index, *digests(texts, model)]
    for i, p in enumerate(people):
        pieces.append(card(p, texts, model))
        if i % 50 == 0:
            print("card", i, pieces[-1].body[:90].replace("\n", " "), flush=True)
    pieces += logs(people, index, model, random.Random(SEED + 1))
    out = ROOT / "data" / "pieces.jsonl"
    out.write_text("".join(json.dumps({k: v for k, v in asdict(p).items() if k != "again"}, ensure_ascii=False) + "\n" for p in pieces), encoding="utf-8")
    print("GENERATED", len(pieces), flush=True)


if __name__ == "__main__":
    import sys

    people, texts = build()
    model = Model("http://127.0.0.1:8080", "qwen3.5-2b-q4", ROOT / "work" / "derive-2b.jsonl", slot=0)
    if sys.argv[1:] == ["all"]:
        generate(model)
    if sys.argv[1:] == ["pilot"]:
        for p in people[:4]:
            print(json.dumps(asdict(card(p, texts, model)), ensure_ascii=False, indent=1))
        for d in digests(sorted(texts, key=lambda t: (t.day, t.id))[:28], model):
            print(json.dumps(asdict(d), ensure_ascii=False, indent=1))
        rng = random.Random(SEED)
        pieces = chunks(texts)
        print(len(pieces), pieces[0].body, [question(p, rng) for p in people[:5]], sep="\n")
