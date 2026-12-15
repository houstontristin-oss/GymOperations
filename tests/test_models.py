from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from gymops.models.member import Member
from gymops.models.synchronization import (
    SynchronizationRecord,
    SyncStatus,
)
from gymops.models.waiver import Waiver


def test_valid_member():
    member = Member(
        member_id="1001",
        first_name="Alex",
        last_name="Morgan",
        email="alex@example.com",
    )

    assert member.member_id == "1001"
    assert member.waiver_signed is False


def test_invalid_member_email():
    with pytest.raises(ValidationError):
        Member(
            member_id="1001",
            first_name="Alex",
            last_name="Morgan",
            email="invalid-email",
        )


def test_waiver_without_member_id():
    waiver = Waiver(
        waiver_id="W001",
        first_name="Alex",
        last_name="Morgan",
        email="alex@example.com",
        signed_at=datetime.now(UTC),
    )

    assert waiver.member_id is None


def test_pending_synchronization():
    record = SynchronizationRecord(
        sync_id="S001",
        waiver_id="W001",
    )

    assert record.status == SyncStatus.PENDING


def test_invalid_synchronization_status():
    with pytest.raises(ValidationError):
        SynchronizationRecord(
            sync_id="S001",
            waiver_id="W001",
            status="invalid",
        )


def test_synced_record_requires_member():
    with pytest.raises(ValidationError):
        SynchronizationRecord(
            sync_id="S001",
            waiver_id="W001",
            status=SyncStatus.SYNCED,
        )


def test_valid_synced_record():
    record = SynchronizationRecord(
        sync_id="S001",
        waiver_id="W001",
        member_id="1001",
        status=SyncStatus.SYNCED,
        processed_at=datetime.now(UTC),
    )

    assert record.status == SyncStatus.SYNCED