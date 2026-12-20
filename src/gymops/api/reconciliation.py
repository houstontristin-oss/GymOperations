from fastapi import APIRouter
from pydantic import BaseModel

from gymops.models.member import Member
from gymops.models.waiver import Waiver
from gymops.services.matching import MatchStatus, match_member

router = APIRouter(
    prefix="/waivers",
    tags=["Waiver Reconciliation"],
)


class ReconciliationRequest(BaseModel):
    waiver: Waiver
    members: list[Member]


class ReconciliationResponse(BaseModel):
    status: MatchStatus
    member_id: str | None
    candidate_ids: list[str]
    reason: str


@router.post(
    "/reconcile",
    response_model=ReconciliationResponse,
)
def reconcile_waiver(
    request: ReconciliationRequest,
) -> ReconciliationResponse:
    result = match_member(
        request.waiver,
        request.members,
    )

    return ReconciliationResponse(
        status=result.status,
        member_id=result.member_id,
        candidate_ids=list(result.candidate_ids),
        reason=result.reason,
    )
