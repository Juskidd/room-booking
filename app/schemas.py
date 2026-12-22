from datetime import date, datetime
from typing import Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field


class Login(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=128)


class Token(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"


class RoomInput(BaseModel):
    name: str = Field(min_length=1, max_length=120, pattern=r"\S")
    capacity: int = Field(ge=1, le=500)
    is_active: bool = True


class Room(RoomInput):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime


class Interval(BaseModel):
    starts_at: AwareDatetime
    ends_at: AwareDatetime


class Availability(BaseModel):
    resource_id: int
    date: date
    slots: list[Interval]


class BookingInput(Interval):
    resource_id: int = Field(gt=0, le=2**63 - 1)
    comment: str | None = Field(default=None, max_length=500)


class BookingView(BookingInput):
    model_config = ConfigDict(from_attributes=True)
    id: int
    user_id: int
    status: Literal["pending", "confirmed", "cancelled"]
    created_at: datetime
    calendar_data_stale: bool


class CheckInRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")


class CheckInResponse(BaseModel):
    booking_id: int
    checked_in_at: AwareDatetime


class Pagination(BaseModel):
    total: int
    limit: int
    offset: int
    has_more: bool


class Page[T](BaseModel):
    data: list[T]
    pagination: Pagination
