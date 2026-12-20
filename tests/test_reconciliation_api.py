from fastapi.testclient import TestClient

from gymops.api.main import app

client = TestClient(app)


def make_payload():
    return {
        "waiver": {
            "waiver_id": "W001",
            "first_name": "Alex",
            "last_name": "Smith",
            "email": "alex@example.com",
            "date_of_birth": "2000-01-01",
            "signed_at": "2026-12-20T10:00:00+00:00",
        },
        "members": [
            {
                "member_id": "M001",
                "first_name": "Alex",
                "last_name": "Smith",
                "email": "alex@example.com",
                "date_of_birth": "2000-01-01",
            }
        ],
    }


def test_reconcile_matching_member():
    response = client.post(
        "/waivers/reconcile",
        json=make_payload(),
    )

    assert response.status_code == 200
    assert response.json()["status"] == "matched"
    assert response.json()["member_id"] == "M001"


def test_reconcile_multiple_candidates():
    payload = make_payload()

    duplicate = payload["members"][0].copy()
    duplicate["member_id"] = "M002"
    payload["members"].append(duplicate)

    response = client.post(
        "/waivers/reconcile",
        json=payload,
    )

    assert response.status_code == 200
    assert response.json()["status"] == "review"
    assert response.json()["member_id"] is None
    assert response.json()["candidate_ids"] == [
        "M001",
        "M002",
    ]


def test_reconcile_unmatched_member():
    payload = make_payload()
    payload["members"] = []

    response = client.post(
        "/waivers/reconcile",
        json=payload,
    )

    assert response.status_code == 200
    assert response.json()["status"] == "unmatched"


def test_reconcile_conflicting_information():
    payload = make_payload()
    payload["waiver"]["email"] = "different@example.com"

    response = client.post(
        "/waivers/reconcile",
        json=payload,
    )

    assert response.status_code == 200
    assert response.json()["status"] == "review"


def test_reconcile_invalid_request():
    response = client.post(
        "/waivers/reconcile",
        json={},
    )

    assert response.status_code == 422
