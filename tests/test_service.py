import pytest
from fastapi.testclient import TestClient
from test_erase import system

from erasure.desk import Desk
from erasure.register import Register
from erasure.service import create as app
from erasure.store import create

TOKEN = "a token only for the tests"
WITH = {"Authorization": f"Bearer {TOKEN}"}


@pytest.fixture
def client(tmp_path):
    create(tmp_path / "company.db", system())
    return TestClient(app(Desk(tmp_path / "company.db", Register(b"only for the tests, 32 bytes long", tmp_path / "r.jsonl")), TOKEN))


@pytest.mark.parametrize("path", ["/erasures/preview", "/erasures", "/backups/restored", "/certificates/check"])
def test_nothing_works_without_the_token(client, path):
    assert client.post(path, json={"customer": "C1"}).status_code == 401
    assert client.post(path, json={"customer": "C1"}, headers={"Authorization": "Bearer no"}).status_code == 401


def test_preview_erase_and_check(client):
    seen = client.post("/erasures/preview", json={"customer": "C1"}, headers=WITH).json()
    assert seen["messages removed"] == 1
    assert client.post("/erasures", json={"customer": "C1"}, headers=WITH).status_code == 409
    decided = {n["note"]: True for n in seen["waiting for a person"]}
    row = client.post("/erasures", json={"customer": "C1", "decided": decided}, headers=WITH).json()
    assert client.post("/certificates/check", json=row, headers=WITH).json() == {"valid": True}
    assert client.post("/certificates/check", json={**row, "way": "x"}, headers=WITH).json() == {"valid": False}
    assert client.post("/erasures", json={"customer": "C1"}, headers=WITH).status_code == 404


def test_a_strange_customer_number_is_refused(client):
    assert client.post("/erasures", json={"customer": "C1'; DROP TABLE customers"}, headers=WITH).status_code == 422


def test_a_short_token_is_refused(tmp_path):
    with pytest.raises(ValueError):
        app(None, "short")
