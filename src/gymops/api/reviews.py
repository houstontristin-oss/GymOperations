import os
import sqlite3
from pathlib import Path

from fastapi import APIRouter, HTTPException

from gymops.integrations.mock_vendors import (
    MockClubAutomation,
    MockSmartwaiver,
    MockVendorDataError,
)
from gymops.models.review import (
    ReviewAudit,
    ReviewDecision,
    ReviewItem,
)
from gymops.models.synchronization import SynchronizationRecord
from gymops.services.reviews import (
    list_open_reviews,
    list_review_decisions,
)
from gymops.services.synchronization import (
    DEFAULT_DB_PATH,
    ReviewConflict,
    synchronize_waiver,
)

router = APIRouter(
    prefix="/reviews",
    tags=["Manual Review"],
)


def get_database_path() -> Path:
    return Path(
        os.environ.get(
            "GYMOPS_SYNC_DB_PATH",
            str(DEFAULT_DB_PATH),
        )
    )


@router.get("", response_model=list[ReviewItem])
def get_reviews() -> list[ReviewItem]:
    try:
        return list_open_reviews(
            MockSmartwaiver().list_waivers(),
            MockClubAutomation().list_members(),
            get_database_path(),
        )

    except MockVendorDataError as exc:
        raise HTTPException(
            status_code=503,
            detail="Simulated vendor data unavailable.",
        ) from exc

    except (OSError, sqlite3.Error) as exc:
        raise HTTPException(
            status_code=503,
            detail="Review storage unavailable.",
        ) from exc


@router.get(
    "/decisions",
    response_model=list[ReviewAudit],
)
def get_review_decisions() -> list[ReviewAudit]:
    try:
        return list_review_decisions(get_database_path())

    except (OSError, sqlite3.Error) as exc:
        raise HTTPException(
            status_code=503,
            detail="Review storage unavailable.",
        ) from exc


@router.get(
    "/{waiver_id}",
    response_model=ReviewItem,
)
def get_review(waiver_id: str) -> ReviewItem:
    for review in get_reviews():
        if review.waiver.waiver_id == waiver_id:
            return review

    raise HTTPException(
        status_code=404,
        detail="Open review not found.",
    )


@router.post(
    "/{waiver_id}/resolve",
    response_model=SynchronizationRecord,
)
def resolve_review(
    waiver_id: str,
    decision: ReviewDecision,
) -> SynchronizationRecord:
    try:
        waiver = MockSmartwaiver().get_waiver(waiver_id)

        if waiver is None:
            raise HTTPException(
                status_code=404,
                detail="Waiver not found.",
            )

        return synchronize_waiver(
            waiver,
            MockClubAutomation().list_members(),
            get_database_path(),
            manual_review=decision,
        )

    except ReviewConflict as exc:
        raise HTTPException(
            status_code=409,
            detail=str(exc),
        ) from exc

    except MockVendorDataError as exc:
        raise HTTPException(
            status_code=503,
            detail="Simulated vendor data unavailable.",
        ) from exc

    except (OSError, sqlite3.Error) as exc:
        raise HTTPException(
            status_code=503,
            detail="Review storage unavailable.",
        ) from exc