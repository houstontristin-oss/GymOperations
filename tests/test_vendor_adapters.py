import pytest
from fastapi.testclient import TestClient

from gymops.api.main import app
from gymops.integrations.mock_vendors import (
    MockClubAutomation,
    MockSmartwaiver,
    MockVendorDataError,
)

client = TestClient(app)


def test_load_members():
    members = MockClubAutomation().list_members()

    assert len(members) == 6


def test_load_waivers():
    waivers = MockSmartwaiver().list_waivers()

    assert len(waivers) == 7


def test_missing_vendor_dataset(tmp_path):
    with pytest.raises(MockVendorDataError):
        MockClubAutomation(tmp_path).list_members()


@pytest.mark.parametrize(
    ("waiver_id", "status", "member_id"),
    [
        ("W001", "matched", "M001"),
        ("W002", "review", None),
        ("W003", "review", None),
        ("W004", "unmatched", None),
        ("W005", "matched", "M005"),
        ("W006", "review", None),
        ("W007", "matched", "M004"),
    ],
)
def test_vendor_reconciliation(
    waiver_id,
    status,
    member_id,
):
    response = client.get(
        f"/waivers/{waiver_id}/reconciliation"
    )

    assert response.status_code == 200
    assert response.json()["status"] == status
    assert response.json()["member_id"] == member_id


def test_unknown_waiver():
    response = client.get(
        "/waivers/W999/reconciliation"
    )

    assert response.status_code == 404
