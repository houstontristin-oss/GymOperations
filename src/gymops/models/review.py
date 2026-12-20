from typing import Annotated

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    StrictBool,
    StringConstraints,
    field_validator,
)

from gymops.models.member import Member
from gymops.models.waiver import Waiver


class ReviewDecision(BaseModel):
    model_config = ConfigDict(extra="forbid")

    member_id: str = Field(min_length=1)
    identity_verified: StrictBool
    reason: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True,
            min_length=10,
            max_length=500,
        ),
    ]

    @field_validator("identity_verified")
    @classmethod
    def require_verification(cls, value: bool) -> bool:
        if not value:
            raise ValueError("Independent identity verification is required.")
        return value


class ReviewItem(BaseModel):
    waiver: Waiver
    candidates: list[Member]
    reason: str


class ReviewAudit(BaseModel):
    sync_id: str
    waiver_id: str
    member_id: str
    reason: str
    processed_at: AwareDatetime