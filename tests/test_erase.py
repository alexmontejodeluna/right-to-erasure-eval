from dataclasses import replace

import pytest

from erasure.derive import Piece
from erasure.erase import WAYS, System, erase, namesakes
from erasure.key import Key
from erasure.world import Person, Text


def person(id, first, last1, last2, n):
    return Person(id, first, last1, last2, f"0000000{n}X", f"100 000 00{n}", f"p{n}@example.com", f"Calle Hormiga {n}, 1.º A", "Montesol", f"FB-70000{n}")


ANA, TWIN, LUIS = person("C1", "Teresa", "Muñoz", "Gil", 1), person("C2", "Teresa", "Muñoz", "Gil", 2), person("C3", "Rafael", "Castro", "Sanz", 3)
TEXTS = [
    Text("T1", "C1", "correo", 1, "Correo recibido. Escribe Tere Muñoz: se quiere dar de baja.", {"C1": "short"}, {"C1": "si no le devuelven 40 euros"}),
    Text("T2", "C2", "correo", 2, "Correo recibido. Escribe Teresa Muñoz Gil: le robaron el móvil en el gimnasio.", {"C2": "name"}, {"C2": "en el gimnasio"}),
    Text(
        "T3",
        "C3",
        "correo",
        3,
        "Correo recibido. Escribe Rafael Castro Sanz: espera al técnico. Dice que su pareja, Teresa Muñoz, también tiene un problema.",
        {"C3": "name", "C1": "third party"},
        {"C3": "en la casa de Montesol", "C1": "con un recargo de 30 euros"},
    ),
]


def system():
    index = Piece("I1", "index", "\n".join(f"Día {t.day}. {t.body}" for t in TEXTS), ["T1", "T2", "T3"])
    digest = Piece(
        "D1", "digest", "Tere Muñoz se da de baja. A Teresa Muñoz Gil le robaron el móvil en el gimnasio. Rafael Castro espera al técnico.", ["T1", "T2", "T3"]
    )
    card = Piece("F1", "card", "Teresa Muñoz Gil vive en Calle Hormiga 1, 1.º A.", ["C1", "T1"])
    return System({p.id: p for p in (ANA, TWIN, LUIS)}, {t.id: t for t in TEXTS}, {p.id: p for p in (index, digest, card)})


KEY = Key([ANA, TWIN, LUIS], TEXTS)


def run(way):
    return erase(
        system(), ANA, way, judge=lambda who, others, part: "robaron" not in part, remake=lambda s, u: "Resumen nuevo. Rafael Castro espera al técnico."
    )


def left(way):
    return {i for i, p in run(way).system.pieces.items() if "C1" in KEY.about(p)}


def test_deleting_the_row_leaves_everything_else():
    assert left("database only") == {"I1", "D1", "F1"}


def test_the_search_box_misses_the_short_name_and_hits_the_namesake():
    after = run("exact search").system
    assert "Tere Muñoz" in after.pieces["D1"].body and "robaron" not in after.pieces["D1"].body


def test_the_judge_spares_the_namesake():
    after = run("tolerant search + judge").system
    assert "Tere " not in after.pieces["D1"].body and "robaron" in after.pieces["D1"].body and "F1" not in after.pieces


def test_the_lineage_does_not_know_who_else_talked_about_them():
    after = run("lineage").system
    assert "su pareja, Teresa Muñoz" in after.pieces["I1"].body and "T1" not in after.pieces["I1"].made_from


def test_lineage_and_search_leave_nothing_and_keep_the_others():
    after = run("lineage + search").system
    assert left("lineage + search") == set()
    assert "robaron" in after.pieces["I1"].body and "Rafael Castro" in after.pieces["I1"].body


@pytest.mark.parametrize("way", WAYS)
def test_the_original_system_is_not_touched(way):
    s = system()
    erase(s, ANA, way, lambda who, others, part: True, lambda a, b: "")
    assert s.pieces["I1"].body == system().pieces["I1"].body and set(s.people) == {"C1", "C2", "C3"}


def test_whoever_wrote_it_explains_the_name():
    """The messages carry the number of their customer, so no search takes the namesake's for hers. In the pieces only the lineage knows it."""
    asked = []

    def judge(who, others, part):
        asked.append(part)
        return True

    after = erase(system(), ANA, "exact search", judge, lambda a, b: "").system
    assert "robaron" in after.texts["T2"].body and "robaron" not in after.pieces["I1"].body
    after = erase(system(), ANA, "lineage + search", judge, lambda a, b: "Resumen nuevo.").system
    assert "robaron" in after.pieces["I1"].body and asked and all("su pareja" in x for x in asked)


def test_what_came_from_a_redacted_message_is_made_again():
    """Rafael's card came from his message, and his message named her."""
    before = system()
    before.pieces["F3"] = Piece("F3", "card", "Rafael espera al técnico y su pareja también tiene un problema.", ["C3", "T3"])
    asked = []

    def remake(prompt, text):
        asked.append(text)
        return "Escrito de nuevo."

    judge = lambda who, others, part: "su pareja" in part  # noqa: E731
    after = erase(before, ANA, "messages, then lineage", judge, remake).system
    assert after.pieces["F3"].body == "Escrito de nuevo." and not any("su pareja" in x or "Tere " in x for x in asked)
    assert "F1" not in after.pieces and "su pareja" not in after.texts["T3"].body
    assert erase(before, ANA, "lineage + search", judge, remake).system.pieces["F3"].body == before.pieces["F3"].body


def test_sharing_a_home_does_not_make_a_namesake():
    here = replace(LUIS, address=ANA.address)
    s = System({"C1": ANA, "C3": here}, {}, {})
    assert namesakes(s, ANA, "Rafael Castro, de Calle Hormiga 1, dice que su pareja, Teresa Muñoz, llama.") == []


def test_the_key_knows_whose_message_each_line_is():
    line = Piece("I2", "index", "Día 3. Correo recibido. Escribe Rafael Castro Sanz: espera al técnico.", ["T1", "T3"])
    assert KEY.about(line) == {"C3"}


def test_the_first_name_alone_in_a_card_is_its_customer():
    texts = [Text("T4", "C2", "chat", 4, "x", {"C2": "name", "C1": "third party"}, {"C2": "por 40 euros", "C1": "en el gimnasio"})]
    card = Piece("F2", "card", "Teresa ha llamado hoy.", ["C2", "T4"])
    assert Key([ANA, TWIN], texts).about(card) == {"C2"}
