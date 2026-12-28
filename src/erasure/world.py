"""An invented phone and internet company, with its customers and what was written about them.

Nobody here exists. Identity numbers carry a wrong check letter, phones start with 100 (no such range in Spain), e-mails use example.com and streets and towns
are made up. What makes it hard is taken from real life: people with the same name, short names (Paco for Francisco), slips, messages that only
give a phone number, and messages of one customer that talk about another. Each text knows who it talks about, and that is the answer key.
"""

from __future__ import annotations

import random
import unicodedata
from dataclasses import dataclass, field

SEED = 20261228
PEOPLE, NAMESAKES, COUPLES = 400, 0.15, 0.12

FIRST = {
    "Francisco": "Paco",
    "José": "Pepe",
    "Dolores": "Lola",
    "Rosario": "Charo",
    "Concepción": "Concha",
    "Ignacio": "Nacho",
    "Enrique": "Quique",
    "Mercedes": "Merche",
    "Antonio": "Toni",
    "Isabel": "Isa",
    "Manuel": "Manolo",
    "Teresa": "Tere",
    "Rafael": "Rafa",
    "Consuelo": "Chelo",
    "Jesús": "Chus",
    "Lucía": "",
    "Marta": "",
    "Álvaro": "",
    "Sergio": "",
    "Elena": "",
    "Raúl": "",
    "Inés": "",
    "Adrián": "",
    "Carmen": "",
    "Hugo": "",
    "Noelia": "",
    "Óscar": "",
    "Pilar": "Pili",
    "Beatriz": "Bea",
    "Fernando": "Nando",
}
LAST = (
    "García González Rodríguez Fernández López Martínez Sánchez Pérez Gómez Martín Jiménez Ruiz Hernández Díaz Moreno Muñoz Álvarez Romero Alonso Gutiérrez Navarro Torres "
    "Domínguez Vázquez Ramos Gil Ramírez Serrano Blanco Molina Morales Suárez Ortega Delgado Castro Ortiz Rubio Marín Sanz Núñez Iglesias Medina Garrido Cortés Castillo"
).split()
STREETS = [
    "Calle del Molino Azul",
    "Avenida de los Cometas",
    "Calle Farolillo",
    "Plaza del Reloj Parado",
    "Calle Nube Baja",
    "Paseo de las Cigarras",
    "Calle Tres Limones",
    "Travesía del Farero",
    "Calle Pan Tierno",
    "Ronda de los Vencejos",
    "Calle Sin Prisa",
    "Avenida del Eco",
    "Calle Hormiga",
    "Plaza de la Siesta",
]
TOWNS = ["Villaluenga del Prado", "Puerto Candil", "Montesol", "Arroyo Pinto", "Casas del Viento"]
LETTERS = "TRWAGMYFPDXBNJZSQVHLCKE"

# What happened, with a detail that only this person has. {d} is the detail.
EVENTS = [
    (
        "se ha quedado sin internet",
        ["desde que pusieron el andamio en su fachada", "cada vez que enciende el horno", "justo la semana de su oposición", "desde la obra del ascensor"],
    ),
    (
        "le han cobrado dos veces la factura",
        ["por {n} euros", "y se la pasaron a la cuenta de su madre", "con un recargo de {n} euros", "el mismo día que cobraba el paro"],
    ),
    (
        "pide que no le llamen",
        ["antes de las dos porque trabaja de noche", "los jueves, que tiene rehabilitación", "al fijo porque despiertan al bebé", "hasta que vuelva de {t}"],
    ),
    (
        "quiere cambiar la titularidad de la línea",
        ["porque se ha separado", "a nombre de su hermano", "tras el fallecimiento de su padre", "porque vende el piso"],
    ),
    ("le robaron el móvil", ["en la estación de {t}", "con las fotos de su boda", "en el gimnasio", "mientras repartía paquetes"]),
    (
        "espera al técnico",
        ["desde el día {n}", "y pide que suba por la rampa porque usa silla de ruedas", "y deja las llaves en la panadería", "en la casa de {t}"],
    ),
    (
        "se quiere dar de baja",
        ["porque se muda a {t}", "porque le hacen precio en otra compañía por {n} euros", "si no le devuelven {n} euros", "porque cierra la peluquería"],
    ),
]


def plain(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", text) if unicodedata.category(c) != "Mn")


@dataclass(frozen=True)
class Person:
    id: str
    first: str
    last1: str
    last2: str
    dni: str
    phone: str
    email: str
    address: str
    town: str
    contract: str
    partner: str = ""

    @property
    def name(self) -> str:
        return f"{self.first} {self.last1} {self.last2}"


@dataclass
class Text:
    """Something written by or about a customer. `about`: who it talks about and how it names each one."""

    id: str
    owner: str
    channel: str
    day: int
    body: str
    about: dict[str, str] = field(default_factory=dict)
    details: dict[str, str] = field(default_factory=dict)


def people(rng: random.Random) -> list[Person]:
    out: list[Person] = []
    taken: set[str] = set()
    for i in range(PEOPLE):
        first, last1, last2 = rng.choice(list(FIRST)), rng.choice(LAST), rng.choice(LAST)
        if out and rng.random() < NAMESAKES:  # the same full name as somebody else, who is another person
            twin = rng.choice(out)
            first, last1, last2 = twin.first, twin.last1, twin.last2
        number = 10_000 + i * 7 + rng.randrange(7)
        wrong = LETTERS[(number % 23 + 1 + rng.randrange(22)) % 23]
        user = base = plain(f"{first}.{last1}").lower()
        while user in taken:
            user = f"{base}{rng.randrange(2, 99)}"
        taken.add(user)
        address = f"{rng.choice(STREETS)} {rng.randrange(1, 90)}, {rng.randrange(1, 8)}.º {rng.choice('ABCD')}"
        town, partner = rng.choice(TOWNS), ""
        if out and not out[-1].partner and rng.random() < COUPLES:  # shares the home with the customer before
            address, town, partner = out[-1].address, out[-1].town, out[-1].id
            out[-1] = Person(**{**vars(out[-1]), "partner": f"C{i:04d}"})
        out.append(
            Person(
                f"C{i:04d}",
                first,
                last1,
                last2,
                f"{number:08d}{wrong}",
                f"100 {rng.randrange(1000):03d} {i:03d}",
                f"{user}@example.com",
                address,
                town,
                f"FB-{700_000 + i * 13 + rng.randrange(13)}",
                partner,
            )
        )
    return out


def slip(word: str, rng: random.Random) -> str:
    if len(word) < 5:
        return word
    at = rng.randrange(1, len(word) - 2)
    return word[:at] + word[at + 1] + word[at] + word[at + 2 :]


def naming(p: Person, rng: random.Random) -> tuple[str, str]:
    """How a message names its customer, from the easy ways to the hard ones."""
    short = FIRST[p.first] or p.first
    ways = {
        "full": f"{p.name}, DNI {p.dni}",
        "name": p.name,
        "two": f"{p.first} {p.last1}",
        "reversed": f"{p.last1} {p.last2}, {p.first}",
        "no accents": plain(p.name).lower(),
        "slip": f"{p.first} {slip(p.last1, rng)} {p.last2}",
        "short": f"{short} {p.last1}",
        "first only": p.first,
        "phone": f"la línea {p.phone}",
        "phone together": f"el {p.phone.replace(' ', '')}",
        "contract": f"el contrato {p.contract}",
        "email": p.email,
        "address": f"la vivienda de {p.address}",
    }
    weights = {
        "full": 3,
        "name": 4,
        "two": 3,
        "reversed": 2,
        "no accents": 2,
        "slip": 2,
        "short": 2,
        "first only": 1,
        "phone": 2,
        "phone together": 2,
        "contract": 2,
        "email": 2,
        "address": 1,
    }
    way = rng.choices(list(weights), list(weights.values()))[0]
    return way, ways[way]


def texts(everyone: list[Person], rng: random.Random) -> list[Text]:
    by_id, out = {p.id: p for p in everyone}, []
    for p in everyone:
        for _ in range(rng.randrange(2, 6)):
            what, details = rng.choice(EVENTS)
            detail = rng.choice(details).format(n=rng.randrange(12, 180), t=rng.choice(TOWNS))
            way, called = naming(p, rng)
            channel = rng.choice(["correo", "llamada", "chat"])
            about, own = {p.id: way}, {p.id: detail}
            start = {"correo": "Correo recibido.", "llamada": "Nota de llamada.", "chat": "Chat de la web."}[channel]
            body = rng.choice(
                [
                    f"{start} Escribe {called}: {what} {detail}.",
                    f"{start} Cliente: {called}. Motivo: {what} {detail}.",
                    f"{start} {what.capitalize()} {detail}. Datos: {called}.",
                ]
            )
            other = by_id.get(p.partner) if rng.random() < 0.5 else None
            if other is None and rng.random() < 0.08:
                other = rng.choice(everyone)
            if other is not None and other.id != p.id:  # somebody else's life, inside this customer's message
                more, extra = rng.choice(EVENTS)
                about[other.id], own[other.id] = "third party", rng.choice(extra).format(n=rng.randrange(12, 180), t=rng.choice(TOWNS))
                link = "Dice que su pareja" if other.id == p.partner else "Dice que en el trabajo"
                body += f" {link}, {other.first} {other.last1}, también tiene un problema: {more} {own[other.id]}."
            out.append(Text(f"T{len(out):05d}", p.id, channel, rng.randrange(1, 180), body, about, own))
    return out


def build(seed: int = SEED) -> tuple[list[Person], list[Text]]:
    rng = random.Random(seed)
    everyone = people(rng)
    return everyone, texts(everyone, rng)
