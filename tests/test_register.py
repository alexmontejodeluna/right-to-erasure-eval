import json

import pytest
from test_erase import ANA, run, system

from erasure.register import Register

KEY = b"only for the tests, 32 bytes long"


def test_the_certificate_does_not_say_who_and_can_be_checked(tmp_path):
    register = Register(KEY, tmp_path / "register.jsonl")
    row = register.add(ANA, "lineage + search", system(), run("lineage + search").system, 0)
    kept = (tmp_path / "register.jsonl").read_text()
    assert not any(x in kept for x in (ANA.first, ANA.last1, ANA.dni, ANA.phone, ANA.email, ANA.contract, '"C1"'))
    assert register.valid(row) and not register.valid({**row, "still found": 3}) and not Register(b"another key, also long enough").valid(row)
    assert row["pieces removed"] == {"card": 1}


def test_a_restored_backup_brings_them_back_and_the_register_knows(tmp_path):
    register = Register(KEY, tmp_path / "register.jsonl")
    after = run("lineage + search").system
    register.add(ANA, "lineage + search", system(), after, 0)
    again = Register(KEY, tmp_path / "register.jsonl")
    assert again.returned(system()) == [ANA] and again.returned(after) == []
    assert json.loads((tmp_path / "register.jsonl").read_text())["customer"] == again.mark("C1")


def test_a_short_key_is_refused():
    with pytest.raises(ValueError):
        Register(b"1234")
