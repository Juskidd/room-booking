from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Header, Query, Request, Response
from pydantic import AwareDatetime

from app.routers.auth import CurrentUser
from app.schemas import BookingInput, BookingView, CheckInRequest, CheckInResponse, Page

router = APIRouter(prefix="/bookings")


@router.post("", operation_id="createBooking", status_code=201)
async def create(
    request: Request,
    response: Response,
    data: BookingInput,
    key: Annotated[UUID, Header(alias="Idempotency-Key")],
    user: CurrentUser,
) -> BookingView:
    item = await request.app.state.bookings.create(user.id, data, key)
    response.headers["Location"] = f"/api/v1/bookings/{item.id}"
    return item


@router.get("", operation_id="listBookings")
async def bookings(
    request: Request,
    user: CurrentUser,
    resource_id: int | None = None,
    status: Literal["pending", "confirmed", "cancelled"] | None = None,
    start: Annotated[AwareDatetime | None, Query(alias="from")] = None,
    end: Annotated[AwareDatetime | None, Query(alias="to")] = None,
    sort: str = "starts_at",
    limit: int = Query(20, ge=1),
    offset: int = Query(0, ge=0),
) -> Page[BookingView]:
    return await request.app.state.bookings.list(
        user.id, resource_id, status, start, end, sort, limit, offset
    )


@router.get("/{booking_id}", operation_id="getBooking")
async def get(booking_id: int, request: Request, user: CurrentUser) -> BookingView:
    return await request.app.state.bookings.get(user.id, booking_id)


@router.post("/{booking_id}/confirm", operation_id="confirmBooking")
async def confirm(booking_id: int, request: Request, user: CurrentUser) -> BookingView:
    return await request.app.state.bookings.get(user.id, booking_id, "confirm")


@router.post("/{booking_id}/cancel", operation_id="cancelBooking")
async def cancel(booking_id: int, request: Request, user: CurrentUser) -> BookingView:
    return await request.app.state.bookings.get(user.id, booking_id, "cancel")


@router.post("/{booking_id}/check-in", operation_id="checkInBooking")
async def check_in(
    booking_id: int,
    request: Request,
    user: CurrentUser,
    data: CheckInRequest | None = None,
) -> CheckInResponse:
    return await request.app.state.bookings.check_in(user.id, booking_id)
