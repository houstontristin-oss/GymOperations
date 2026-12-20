import sqlite3
from contextlib import closing

import pytest
from fastapi.testclient import TestClient

from gymops.api.main import app
from gymops.integrations.mock_vendors import (
    MockClubAutomation,
    MockSmartwaiver,
)
from gymops.services.synchronization import synchronize_waiver

client = TestClient(app)


@pytest.fixture(autouse=True)
def isolated_database(tmp_path, monkeypatch):
    monkeypatch.setenv(
        "GYMOPS_SYNC_DB_PATH",
        str(tmp_path / "synchronizations.sqlite3"),
    )


@pytest.mark.parametrize(
    ("waiver_id", "expected_status"),
    [
        ("W001", "synced"),
        ("W002", "review_required"),
        ("W003", "review_required"),
        ("W004", "failed"),
        ("W005", "duplicate"),
        ("W006", "review_required"),
        ("W007", "synced"),
    ],
)
def test_synchronization_scenarios(
    waiver_id,
    expected_status,
):
    response = client.post(
        f"/waivers/{waiver_id}/synchronize"
    )

    assert response.status_code == 200
    assert response.json()["status"] == expected_status


def test_repeated_synchronization(tmp_path):
    first = client.post("/waivers/W001/synchronize")
    second = client.post("/waivers/W001/synchronize")

    assert first.json()["status"] == "synced"
    assert second.json()["status"] == "duplicate"

    database_path = tmp_path / "synchronizations.sqlite3"

    with closing(sqlite3.connect(database_path)) as connection:
        successful = connection.execute(
            """
            SELECT COUNT(*)
            FROM synchronizations
            WHERE status = 'synced'
            """
        ).fetchone()[0]

        attempts = connection.execute(
            "SELECT COUNT(*) FROM synchronizations"
        ).fetchone()[0]

    assert successful == 1
    assert attempts == 2


def test_unknown_waiver():
    response = client.post(
        "/waivers/W999/synchronize"
    )

    assert response.status_code == 404


def test_second_waiver_for_same_member(tmp_path):
    members = MockClubAutomation().list_members()
    waiver = MockSmartwaiver().get_waiver("W001")

    assert waiver is not None

    database_path = tmp_path / "member-state.sqlite3"

    first = synchronize_waiver(
        waiver,
        members,
        database_path,
    )

    second = synchronize_waiver(
        waiver.model_copy(
            update={"waiver_id": "W008"}
        ),
        members,
        database_path,
    )

    assert first.status == "synced"
    assert second.status == "duplicate"
