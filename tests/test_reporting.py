import pytest
from fastapi.testclient import TestClient

from gymops.api.main import app

client = TestClient(app)


@pytest.fixture(autouse=True)
def isolated_database(tmp_path, monkeypatch):
    monkeypatch.setenv(
        "GYMOPS_SYNC_DB_PATH",
        str(tmp_path / "synchronizations.sqlite3"),
    )


def test_list_members():
    response = client.get("/members")

    assert response.status_code == 200
    assert len(response.json()) == 6


def test_list_waivers():
    response = client.get("/waivers")

    assert response.status_code == 200
    assert len(response.json()) == 7


def test_empty_synchronization_history(tmp_path):
    response = client.get("/synchronizations")

    assert response.status_code == 200
    assert response.json() == []
    assert not (
        tmp_path / "synchronizations.sqlite3"
    ).exists()


def test_empty_summary():
    response = client.get("/synchronizations/summary")

    assert response.status_code == 200
    assert response.json()["total_attempts"] == 0


def test_member_status_after_synchronization():
    response = client.post("/waivers/W001/synchronize")

    assert response.json()["status"] == "synced"

    members = client.get("/members").json()

    member = next(
        item for item in members
        if item["member_id"] == "M001"
    )

    assert member["waiver_signed"] is True


def test_synchronization_history():
    client.post("/waivers/W001/synchronize")
    client.post("/waivers/W001/synchronize")

    response = client.get("/synchronizations")
    history = response.json()

    assert response.status_code == 200
    assert len(history) == 2
    assert history[0]["status"] == "duplicate"
    assert history[1]["status"] == "synced"


def test_synchronization_summary():
    for waiver_id in [
        "W001", "W002", "W003", "W004",
        "W005", "W006", "W007",
    ]:
        client.post(
            f"/waivers/{waiver_id}/synchronize"
        )

    response = client.get(
        "/synchronizations/summary"
    )

    assert response.status_code == 200
    assert response.json() == {
        "total_attempts": 7,
        "synced": 2,
        "duplicate": 1,
        "review_required": 3,
        "failed": 1,
        "pending": 0,
    }


def test_synchronization_history_limit():
    client.post("/waivers/W001/synchronize")
    client.post("/waivers/W001/synchronize")

    response = client.get(
        "/synchronizations?limit=1"
    )

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_invalid_history_limit():
    response = client.get(
        "/synchronizations?limit=0"
    )

    assert response.status_code == 422
