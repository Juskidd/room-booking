from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request, Response

from app.routers.auth import CurrentUser, current
from app.schemas import Availability, Page, Room, RoomInput

router = APIRouter(prefix="/resources", dependencies=[Depends(current)])


@router.get("", operation_id="listResources")
async def rooms(
    request: Request,
    is_active: bool | None = None,
    limit: int = Query(20, ge=1),
    offset: int = Query(0, ge=0),
) -> Page[Room]:
    return await request.app.state.rooms.list(is_active, limit, offset)


@router.post("", status_code=201, operation_id="createResource")
async def create(
    data: RoomInput, request: Request, response: Response, user: CurrentUser
) -> Room:
    room = await request.app.state.rooms.create(user, data)
    response.headers["Location"] = f"/api/v1/resources/{room.id}"
    return room


@router.get("/{resource_id}", operation_id="getResource")
async def get(resource_id: int, request: Request) -> Room:
    return await request.app.state.rooms.get(resource_id)


@router.get("/{resource_id}/availability", operation_id="getResourceAvailability")
async def availability(
    resource_id: int, request: Request, day: Annotated[date, Query(alias="date")]
) -> Availability:
    return await request.app.state.rooms.availability(resource_id, day)
