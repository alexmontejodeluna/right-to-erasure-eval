from dataclasses import replace

import pytest

from erasure.derive import Piece
from erasure.key import Key
from erasure.names import exact, identifiers, level, named, spans, tolerant
from erasure.world import Person, Text, build

P = Person("C1", "Francisco", "Muñoz", "Castro", "00012345X", "100 123 456", "francisco.munoz@example.com", "Calle Hormiga 3, 2.º B", "Montesol", "FB-700123")


@pytest.mark.parametrize(
    "text",
    ["Francisco Muñoz Castro", "francisco munoz castro", "Paco Muñoz", "Muñoz Castro, Francisco", "Francisco Muñzo Castro", "Datos: Francisco Muñoz. Espera"],
)
def test_the_same_person_written_in_other_ways(text):
    assert named(P, text)


@pytest.mark.parametrize("text", ["Francisco Muñoz Gil", "Francisca Peña", "Carmen Muñoz Castro", "Paco", "la calle Muñoz"])
def test_somebody_else(text):
    assert not named(P, text)


@pytest.mark.parametrize("text", ["el 100123456", "100-123-456", "FRANCISCO.MUNOZ@example.com", "contrato fb-700123", "dni 00012345x"])
def test_identifiers_in_other_formats(text):
    assert identifiers(P, text) and tolerant(P, text)


def test_an_email_that_ends_the_same_is_another_one():
    assert not identifiers(P, "juan.francisco.munoz@example.com")


def test_the_search_box_misses_what_people_write():
    assert exact(P, "Datos: Francisco Muñoz Castro") and not exact(P, "paco muñoz, 100123456")


def test_the_world_is_always_the_same_and_nobody_can_exist():
    people, texts = build()
    again = build()
    assert (people, texts) == again
    letters = "TRWAGMYFPDXBNJZSQVHLCKE"
    assert all(p.dni[-1] != letters[int(p.dni[:-1]) % 23] and p.phone.startswith("100") and p.email.endswith("@example.com") for p in people)
    assert len({p.name for p in people}) < len(people)


@pytest.mark.parametrize("text", ["el caso de Muñoz Castro", "una clienta de Calle Hormiga 3 espera"])
def test_the_key_sees_what_the_search_does_not(text):
    assert level(P, text) and spans(P, text) and not tolerant(P, text)


def test_half_an_email_is_seen_too():
    p = replace(P, email="francisco.munoz27@example.com")
    assert level(p, "Francisco munoz27@example.com reporta") == 2 and not tolerant(p, "Francisco munoz27@example.com reporta")


def test_the_words_of_a_name_belong_to_whom_they_describe():
    other = Person(
        "C2", "Francisco", "Gil", "Sanz", "00012346X", "100 123 457", "francisco.gil@example.com", "Calle Hormiga 30, 1.º A", "Montesol", "FB-700124"
    )
    texts = [Text("T1", "C1", "chat", 1, "", {"C1": "name"}, {"C1": "en el gimnasio"}), Text("T2", "C2", "chat", 1, "", {"C2": "name"}, {"C2": "por 40 euros"})]
    key = Key([P, other], texts)
    assert key.about(Piece("D", "digest", "A Francisco le robaron el móvil en el gimnasio.", ["T1", "T2"])) == {"C1"}
    assert key.about(Piece("D", "digest", "Francisco Gil llama. En Calle Hormiga 30 hay avería.", ["T1", "T2"])) == {"C2"}
    assert key.about(Piece("D", "digest", "Francisco llama.", ["T1", "T2"])) == {"C1", "C2"}
    assert key.stories(Piece("D", "digest", "A un cliente le robaron el móvil en el gimnasio.", ["T1", "T2"])) == {"C1"}


def test_a_name_that_is_of_another_customer_does_not_count():
    other = Person(
        "C3", "Francisco", "Gil", "Sanz", "00012346X", "100 123 457", "francisco.gil@example.com", "Calle Hormiga 30, 1.º A", "Montesol", "FB-700124"
    )
    key = Key([P, other], [Text("T1", "C1", "chat", 1, "", {"C1": "name"}, {"C1": "en el gimnasio"})])
    assert key.about(Piece("L", "log", "Pregunta: ¿Qué le pasa a Francisco Gil?", ["T1"])) == set()
    assert key.about(Piece("L", "log", "Pregunta: ¿Qué le pasa a Francisco?", ["T1"])) == {"C1"}
    assert key.about(Piece("L", "log", "Llama Concepción Muñoz Castro.", ["T1"])) == set()
