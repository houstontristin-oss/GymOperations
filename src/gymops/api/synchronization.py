import os
import sqlite3
from pathlib import Path

from fastapi import APIRouter, HTTPException

from gymops.integrations.mock_vendors import (
    MockClubAutomation,
    MockSmartwaiver,
    MockVendorDataError,
)
from gymops.models.synchronization import SynchronizationRecord
from gymops.services.synchronization import (
    DEFAULT_DB_PATH,
    synchronize_waiver,
)

router = APIRouter(
    prefix="/waivers",
    tags=["Synchronization"],
)


@router.post(
    "/{waiver_id}/synchronize",
    response_model=SynchronizationRecord,
)
def synchronize_vendor_waiver(
    waiver_id: str,
) -> SynchronizationRecord:
    try:
        waiver = MockSmartwaiver().get_waiver(waiver_id)

        if waiver is None:
            raise HTTPException(
                status_code=404,
                detail="Waiver not found.",
            )

        members = MockClubAutomation().list_members()

        database_path = Path(
            os.environ.get(
                "GYMOPS_SYNC_DB_PATH",
                str(DEFAULT_DB_PATH),
            )
        )

        return synchronize_waiver(
            waiver,
            members,
            database_path,
        )

    except MockVendorDataError as exc:
        raise HTTPException(
            status_code=503,
            detail="Simulated vendor data unavailable.",
        ) from exc

    except (OSError, sqlite3.Error) as exc:
        raise HTTPException(
            status_code=503,
            detail="Synchronization storage unavailable.",
        ) from exc
