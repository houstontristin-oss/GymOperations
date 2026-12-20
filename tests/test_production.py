from fastapi.testclient import TestClient

from gymops.api.production import create_app


def test_production_serves_frontend(tmp_path):
    (tmp_path / "index.html").write_text(
        "<html><body>GymOperations</body></html>",
        encoding="utf-8",
    )

    client = TestClient(create_app(tmp_path))

    response = client.get("/")

    assert response.status_code == 200
    assert "GymOperations" in response.text


def test_production_serves_api(tmp_path):
    client = TestClient(create_app(tmp_path))

    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_production_unknown_api_route(tmp_path):
    client = TestClient(create_app(tmp_path))

    response = client.get("/api/nonexistent")

    assert response.status_code == 404