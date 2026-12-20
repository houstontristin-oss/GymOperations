import pytest
from fastapi.testclient import TestClient

from gymops.api.production import create_app


def configure_demo(tmp_path, monkeypatch):
    database_path = tmp_path / "demo.sqlite3"

    monkeypatch.setenv("GYMOPS_DEMO_MODE", "1")
    monkeypatch.setenv(
        "GYMOPS_SYNC_DB_PATH",
        str(database_path),
    )

    return database_path


def test_demo_database_initialized(tmp_path, monkeypatch):
    database_path = configure_demo(tmp_path, monkeypatch)

    with TestClient(create_app(tmp_path)) as client:
        response = client.get("/api/demo-mode")
        assert response.json()["enabled"] is True

        summary = client.get(
            "/api/synchronizations/summary"
        ).json()

        assert summary["synced"] == 2
        assert summary["duplicate"] == 1
        assert summary["failed"] == 1
        assert summary["review_required"] == 1
        assert summary["total_attempts"] == 5

        reviews = client.get("/api/reviews").json()

        assert len(reviews) == 2

    assert database_path.exists()


def test_demo_blocks_mutation(tmp_path, monkeypatch):
    configure_demo(tmp_path, monkeypatch)

    with TestClient(create_app(tmp_path)) as client:
        synchronization = client.post(
            "/api/waivers/W007/synchronize"
        )

        assert synchronization.status_code == 403

        resolution = client.post(
            "/api/reviews/W003/resolve",
            json={
                "member_id": "M004",
                "identity_verified": True,
                "reason": "Synthetic verification attempt.",
            },
        )

        assert resolution.status_code == 403

        summary = client.get(
            "/api/synchronizations/summary"
        ).json()

        assert summary["total_attempts"] == 5


def test_demo_allows_reconciliation(tmp_path, monkeypatch):
    configure_demo(tmp_path, monkeypatch)

    with TestClient(create_app(tmp_path)) as client:
        response = client.get(
            "/api/waivers/W003/reconciliation"
        )

        assert response.status_code == 200
        assert response.json()["status"] == "review"


def test_demo_initialization_is_idempotent(tmp_path, monkeypatch):
    configure_demo(tmp_path, monkeypatch)

    with TestClient(create_app(tmp_path)) as client:
        first = client.get("/api/synchronizations").json()

    with TestClient(create_app(tmp_path)) as client:
        second = client.get("/api/synchronizations").json()

    assert first == second


def test_demo_requires_separate_database(tmp_path, monkeypatch):
    database_path = tmp_path / "synchronizations.sqlite3"

    monkeypatch.setenv("GYMOPS_DEMO_MODE", "1")
    monkeypatch.setenv(
        "GYMOPS_SYNC_DB_PATH",
        str(database_path),
    )

    with pytest.raises(
        RuntimeError,
        match="separate demo.sqlite3 database",
    ), TestClient(create_app(tmp_path)):
        pass

    assert not database_path.exists()