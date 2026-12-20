from fastapi import APIRouter, HTTPException

from gymops.api.reconciliation import ReconciliationResponse
from gymops.integrations.mock_vendors import (
    MockClubAutomation,
    MockSmartwaiver,
    MockVendorDataError,
)
from gymops.services.matching import match_member

router = APIRouter(
    prefix="/waivers",
    tags=["Vendor Integration"],
)


@router.get(
    "/{waiver_id}/reconciliation",
    response_model=ReconciliationResponse,
)
def reconcile_vendor_waiver(
    waiver_id: str,
) -> ReconciliationResponse:
    try:
        waiver = MockSmartwaiver().get_waiver(waiver_id)

        if waiver is None:
            raise HTTPException(
                status_code=404,
                detail="Waiver not found.",
            )

        members = MockClubAutomation().list_members()
        result = match_member(waiver, members)

    except MockVendorDataError as exc:
        raise HTTPException(
            status_code=503,
            detail="Simulated vendor data unavailable.",
        ) from exc

    return ReconciliationResponse(
        status=result.status,
        member_id=result.member_id,
        candidate_ids=list(result.candidate_ids),
        reason=result.reason,
    )
