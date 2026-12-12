import os

from fastapi.testclient import TestClient

from app.main import create_app


def test_creates_a_group(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())
    response = client.post(
        "/groups",
        json={"name": "Friday dinner", "participants": ["Dev", "Rhea", "Asha"]},
    )
    assert response.status_code == 201
    assert response.json()["name"] == "Friday dinner"


def test_rejects_blank_name(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())
    response = client.post(
        "/groups",
        json={"name": "  ", "participants": ["Asha"]},
    )
    assert response.status_code in (400, 422)


def test_rejects_blank_participant(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())
    response = client.post(
        "/groups",
        json={"name": "Friday dinner", "participants": ["Asha", " "]},
    )
    assert response.status_code in (400, 422)


def test_stores_apostrophe_in_name(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())
    response = client.post(
        "/groups",
        json={"name": "Dinner", "participants": ["O'Brien"]},
    )
    assert response.status_code == 201
    assert response.json()["participants"] == ["O'Brien"]


def test_missing_group_is_not_found(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())
    response = client.get("/groups/999/settlement")
    assert response.status_code == 404
    assert client.get("/groups/999").status_code == 404


def test_reads_existing_group(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())
    created = client.post(
        "/groups",
        json={"name": "Dinner", "participants": ["Asha"]},
    )
    group_id = created.json()["id"]
    response = client.get(f"/groups/{group_id}")
    assert response.status_code == 200
    assert response.json()["name"] == "Dinner"
