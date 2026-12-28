import shutil
import sqlite3
from dataclasses import replace

import pytest
from test_erase import ANA, TWIN, system

from erasure.derive import Piece
from erasure.desk import Desk, Undecided, Unknown
from erasure.names import level
from erasure.register import Register
from erasure.store import create, load, readable, save

KEY = b"only for the tests, 32 bytes long"


@pytest.fixture
def desk(tmp_path):
    create(tmp_path / "company.db", system())
    return Desk(tmp_path / "company.db", Register(KEY, tmp_path / "register.jsonl"))


def decide(desk):
    return {w["note"]: "robaron" not in w["note"] for w in desk.preview("C1")["waiting for a person"]}


def test_what_is_saved_is_what_is_read(tmp_path):
    create(tmp_path / "a.db", system())
    back = load(tmp_path / "a.db")
    assert (
        back.people == system().people and back.pieces == system().pieces and [t.body for t in back.texts.values()] == [t.body for t in system().texts.values()]
    )


def test_the_preview_changes_nothing_and_leaves_the_doubts_to_a_person(desk):
    before = desk.database.read_bytes()
    seen = desk.preview("C1")
    assert desk.database.read_bytes() == before and desk.register.rows == []
    assert [w["could be"] for w in seen["waiting for a person"]] and all(w["could be"] == ["C2"] for w in seen["waiting for a person"])


def test_after_the_answers_nothing_is_left_and_the_namesake_keeps_everything(desk):
    notes = [w["note"] for w in desk.preview("C1")["waiting for a person"]]
    row = desk.erase("C1", {n: "robaron" not in n for n in notes})
    after = load(desk.database)
    assert row["still found"] == 0
    assert "C1" not in after.people and "T1" not in after.texts and "F1" not in after.pieces
    assert "robaron" in after.texts["T2"].body and "robaron" in after.pieces["I1"].body
    assert "su pareja" not in after.texts["T3"].body and "Rafael Castro" in after.texts["T3"].body
    assert not any(level(ANA, p.body) == 4 for p in after.pieces.values())


def test_the_deleted_text_is_not_left_in_the_file(tmp_path):
    before = system()
    after = system()
    del after.people["C1"], after.texts["T1"], after.pieces["F1"]
    for name, wipe in (("kept.db", False), ("wiped.db", True)):
        create(tmp_path / name, before, wipe)
        save(tmp_path / name, before, after, wipe)
    assert readable(tmp_path / "kept.db", [ANA.dni, TWIN.dni]) == [ANA.dni, TWIN.dni]
    assert readable(tmp_path / "wiped.db", [ANA.dni, TWIN.dni]) == [TWIN.dni]


def test_a_failure_in_the_middle_leaves_the_file_as_it_was(tmp_path):
    before, after = system(), system()
    create(tmp_path / "a.db", before)
    del after.people["C1"]
    after.pieces["new"] = after.pieces["F1"]
    with pytest.raises(KeyError):
        save(tmp_path / "a.db", before, after)
    assert "C1" in load(tmp_path / "a.db").people


def test_the_backup_comes_back_and_they_are_erased_again(desk, tmp_path):
    shutil.copy(desk.database, tmp_path / "backup.db")
    decided = decide(desk)
    desk.erase("C1", decided)
    shutil.copy(tmp_path / "backup.db", desk.database)
    assert "C1" in load(desk.database).people
    (waits,) = desk.restored()
    assert waits["waiting"] == "C1" and "C1" in load(desk.database).people
    desk.erase("C1", {n["note"]: decided[n["note"]] for n in waits["notes"]})
    assert "C1" not in load(desk.database).people and desk.restored() == []


def test_with_doubts_nothing_is_erased(desk):
    before = desk.database.read_bytes()
    with pytest.raises(Undecided):
        desk.erase("C1")
    assert desk.database.read_bytes() == before and desk.register.rows == []


def test_a_customer_who_does_not_exist(desk):
    with pytest.raises(Unknown):
        desk.preview("C9")


def test_no_message_is_orphaned(desk):
    desk.erase("C1", decide(desk))
    with sqlite3.connect(desk.database) as db:
        assert db.execute("SELECT count(*) FROM made_from WHERE source IN ('C1', 'T1')").fetchone() == (0,)


def test_without_a_model_the_card_of_somebody_else_only_loses_the_sentence(tmp_path):
    s = system()
    s.pieces["F3"] = Piece("F3", "card", "Rafael Castro Sanz espera al técnico. Su pareja Teresa también tiene un problema.", ["C3", "T3"])
    create(tmp_path / "company.db", s)
    desk = Desk(tmp_path / "company.db", Register(KEY))
    notes = [w["note"] for w in desk.preview("C1")["waiting for a person"]]
    desk.erase("C1", {n: "robaron" not in n for n in notes})
    assert load(desk.database).pieces["F3"].body == "Rafael Castro Sanz espera al técnico."


def test_with_a_model_nothing_waits(tmp_path):
    class Fake:
        def ask(self, system, user, tokens=0, choices=()):
            if choices:
                return {"seconds": 0.0, "choices": {c: float(f"Cliente {c}: Teresa Muñoz Gil, Calle Hormiga 1" in user) for c in choices}}
            assert "Tere " not in user and "su pareja" not in user
            return {"answer": "Escrito de nuevo."}

    create(tmp_path / "company.db", system())
    row = Desk(tmp_path / "company.db", Register(KEY), Fake()).erase("C1")
    after = load(tmp_path / "company.db")
    assert row["still found"] == 0 and after.pieces["D1"].body == "Escrito de nuevo." and "su pareja" not in after.texts["T3"].body


def test_the_card_of_somebody_at_the_same_address_keeps_the_address(tmp_path):
    s = system()
    s.people["C3"] = replace(s.people["C3"], address=ANA.address)
    s.pieces["F3"] = Piece("F3", "card", "Rafael Castro Sanz vive en Calle Hormiga 1. Su pareja Teresa también tiene un problema.", ["C3", "T3"])
    create(tmp_path / "company.db", s)
    desk = Desk(tmp_path / "company.db", Register(KEY))
    desk.erase("C1", decide(desk))
    assert load(desk.database).pieces["F3"].body == "Rafael Castro Sanz vive en Calle Hormiga 1."
