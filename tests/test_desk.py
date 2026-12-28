import shutil
import sqlite3

import pytest
from test_erase import ANA, TWIN, system

from erasure.desk import Desk, Unknown
from erasure.names import level
from erasure.register import Register
from erasure.store import create, load, readable, save

KEY = b"only for the tests, 32 bytes long"


@pytest.fixture
def desk(tmp_path):
    create(tmp_path / "company.db", system())
    return Desk(tmp_path / "company.db", Register(KEY, tmp_path / "register.jsonl"))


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
    assert row["waiting for a person"] == [] and row["still found"] == 0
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
    desk.erase("C1")
    shutil.copy(tmp_path / "backup.db", desk.database)
    assert "C1" in load(desk.database).people
    assert len(desk.restored()) == 1 and "C1" not in load(desk.database).people
    assert desk.restored() == []


def test_a_customer_who_does_not_exist(desk):
    with pytest.raises(Unknown):
        desk.preview("C9")


def test_no_message_is_orphaned(desk):
    desk.erase("C1")
    with sqlite3.connect(desk.database) as db:
        assert db.execute("SELECT count(*) FROM made_from WHERE source IN ('C1', 'T1')").fetchone() == (0,)
