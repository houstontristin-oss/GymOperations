from enum import StrEnum
from typing import Self

from pydantic import AwareDatetime, BaseModel, Field, model_validator


class SyncStatus(StrEnum):
    PENDING = "pending"
    SYNCED = "synced"
    REVIEW_REQUIRED = "review_required"
    FAILED = "failed"
    DUPLICATE = "duplicate"


class SynchronizationRecord(BaseModel):
    sync_id: str = Field(min_length=1)
    waiver_id: str = Field(min_length=1)
    member_id: str | None = Field(default=None, min_length=1)
    status: SyncStatus = SyncStatus.PENDING
    processed_at: AwareDatetime | None = None
    error_message: str | None = None

    @model_validator(mode="after")
    def validate_synced_record(self) -> Self:
        if self.status == SyncStatus.SYNCED and (
                self.member_id is None or self.processed_at is None
        ):
            raise ValueError(
                "Synced records require a member ID and processing timestamp."
            )

        return self