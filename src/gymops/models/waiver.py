from datetime import date

from pydantic import AwareDatetime, BaseModel, EmailStr, Field


class Waiver(BaseModel):
    waiver_id: str = Field(min_length=1)
    member_id: str | None = Field(default=None, min_length=1)
    first_name: str = Field(min_length=1)
    last_name: str = Field(min_length=1)
    email: EmailStr | None = None
    date_of_birth: date | None = None
    signed_at: AwareDatetime