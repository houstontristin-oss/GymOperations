from datetime import date

from pydantic import BaseModel, EmailStr, Field


class Member(BaseModel):
    member_id: str = Field(min_length=1)
    first_name: str = Field(min_length=1)
    last_name: str = Field(min_length=1)
    email: EmailStr | None = None
    date_of_birth: date | None = None
    waiver_signed: bool = False