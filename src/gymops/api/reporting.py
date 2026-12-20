import os
import sqlite3
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query
from pydantic import AwareDatetime, BaseModel

from gymops.integrations.mock_vendors import (
    MockClubAutomation,
    MockSmartwaiver,
    MockVendorDataError,
)
from gymops.models.synchronization import (
    SynchronizationRecord,
    SyncStatus,
)
from gymops.services.reporting import (
    list_synchronizations,
    synced_member_ids,
    synchronization_summary,
)
from gymops.services.synchronization import DEFAULT_DB_PATH

router = APIRouter(tags=["Reporting"])


class MemberOverview(BaseModel):
    member_id: str
    first_name: str
    last_name: str
    waiver_signed: bool


class WaiverOverview(BaseModel):
    waiver_id: str
    first_name: str
    last_name: str
    provided_member_id: str | None
    signed_at: AwareDatetime


class SynchronizationSummary(BaseModel):
    total_attempts: int
    synced: int
    duplicate: int
    review_required: int
    failed: int
    pending: int


def get_database_path() -> Path:
    return Path(
        os.environ.get(
            "GYMOPS_SYNC_DB_PATH",
            str(DEFAULT_DB_PATH),
        )
    )


@router.get("/members", response_model=list[MemberOverview])
def get_members() -> list[MemberOverview]:
    try:
        members = MockClubAutomation().list_members()
        synced_ids = synced_member_ids(get_database_path())

        return [
            MemberOverview(
                member_id=member.member_id,
                first_name=member.first_name,
                last_name=member.last_name,
                waiver_signed=(
                    member.waiver_signed
                    or member.member_id in synced_ids
                ),
            )
            for member in members
        ]

    except (MockVendorDataError, sqlite3.Error) as exc:
        raise HTTPException(
            status_code=503,
            detail="Member data unavailable.",
        ) from exc


@router.get("/waivers", response_model=list[WaiverOverview])
def get_waivers() -> list[WaiverOverview]:
    try:
        return [
            WaiverOverview(
                waiver_id=waiver.waiver_id,
                first_name=waiver.first_name,
                last_name=waiver.last_name,
                provided_member_id=waiver.member_id,
                signed_at=waiver.signed_at,
            )
            for waiver in MockSmartwaiver().list_waivers()
        ]

    except MockVendorDataError as exc:
        raise HTTPException(
            status_code=503,
            detail="Waiver data unavailable.",
        ) from exc


@router.get(
    "/synchronizations",
    response_model=list[SynchronizationRecord],
)
def get_synchronizations(
    limit: Annotated[int, Query(ge=1, le=500)] = 100,
) -> list[SynchronizationRecord]:
    try:
        return list_synchronizations(
            get_database_path(),
            limit,
        )
    except sqlite3.Error as exc:
        raise HTTPException(
            status_code=503,
            detail="Synchronization history unavailable.",
        ) from exc


@router.get(
    "/synchronizations/summary",
    response_model=SynchronizationSummary,
)
def get_summary() -> SynchronizationSummary:
    try:
        counts = synchronization_summary(
            get_database_path()
        )

        return SynchronizationSummary(
            total_attempts=sum(counts.values()),
            synced=counts.get(SyncStatus.SYNCED, 0),
            duplicate=counts.get(SyncStatus.DUPLICATE, 0),
            review_required=counts.get(
                SyncStatus.REVIEW_REQUIRED, 0
            ),
            failed=counts.get(SyncStatus.FAILED, 0),
            pending=counts.get(SyncStatus.PENDING, 0),
        )

    except sqlite3.Error as exc:
        raise HTTPException(
            status_code=503,
            detail="Synchronization summary unavailable.",
        ) from exc
