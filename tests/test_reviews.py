import pytest
from fastapi.testclient import TestClient

from gymops.api.main import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv(
        "GYMOPS_SYNC_DB_PATH",
        str(tmp_path / "reviews.sqlite3"),
    )

    with TestClient(app) as test_client:
        yield test_client


def decision(member_id="M002"):
    return {
        "member_id": member_id,
        "identity_verified": True,
        "reason": "Simulated independent identity verification.",
    }


def test_review_queue(client):
    response = client.get("/reviews")

    assert response.status_code == 200

    waiver_ids = {
        item["waiver"]["waiver_id"]
        for item in response.json()
    }

    assert waiver_ids == {"W002", "W003", "W006"}


def test_review_candidates(client):
    response = client.get("/reviews/W002")

    assert response.status_code == 200

    candidates = {
        item["member_id"]
        for item in response.json()["candidates"]
    }

    assert candidates == {"M002", "M003"}


def test_missing_review(client):
    response = client.get("/reviews/W999")

    assert response.status_code == 404


def test_manual_resolution(client):
    response = client.post(
        "/reviews/W002/resolve",
        json=decision(),
    )

    assert response.status_code == 200
    assert response.json()["status"] == "synced"
    assert response.json()["member_id"] == "M002"


def test_resolved_waiver_leaves_queue(client):
    client.post(
        "/reviews/W002/resolve",
        json=decision(),
    )

    response = client.get("/reviews")

    waiver_ids = {
        item["waiver"]["waiver_id"]
        for item in response.json()
    }

    assert "W002" not in waiver_ids


def test_manual_review_audit(client):
    resolution = client.post(
        "/reviews/W002/resolve",
        json=decision(),
    ).json()

    response = client.get("/reviews/decisions")

    assert response.status_code == 200

    records = response.json()

    assert len(records) == 1
    assert records[0]["sync_id"] == resolution["sync_id"]
    assert records[0]["member_id"] == "M002"
    assert records[0]["reason"] == decision()["reason"]


def test_invalid_candidate_rejected(client):
    response = client.post(
        "/reviews/W002/resolve",
        json=decision("M001"),
    )

    assert response.status_code == 409


def test_verification_required(client):
    payload = decision()
    payload["identity_verified"] = False

    response = client.post(
        "/reviews/W002/resolve",
        json=payload,
    )

    assert response.status_code == 422


def test_explanation_required(client):
    payload = decision()
    payload["reason"] = "   "

    response = client.post(
        "/reviews/W002/resolve",
        json=payload,
    )

    assert response.status_code == 422


def test_manual_duplicate_protection(client):
    first = client.post(
        "/reviews/W002/resolve",
        json=decision(),
    )

    second = client.post(
        "/reviews/W002/resolve",
        json=decision("M003"),
    )

    assert first.json()["status"] == "synced"
    assert second.json()["status"] == "duplicate"

    records = client.get("/reviews/decisions").json()

    assert len(records) == 1
    assert records[0]["member_id"] == "M002"


def test_automatic_review_cannot_bypass_safeguards(client):
    response = client.post("/waivers/W002/synchronize")

    assert response.status_code == 200
    assert response.json()["status"] == "review_required"


def test_matched_waiver_does_not_require_override(client):
    response = client.post(
        "/reviews/W001/resolve",
        json=decision("M001"),
    )

    assert response.status_code == 409