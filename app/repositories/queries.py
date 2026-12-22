from sqlalchemy import func, select

from app.models import Booking, Resource


async def page(db, query, limit, offset):
    limit = min(limit, 100)
    total = await db.scalar(
        select(func.count()).select_from(query.order_by(None).subquery())
    )
    rows = await db.scalars(query.limit(limit).offset(offset))
    return {
        "data": rows.all(),
        "pagination": {
            "total": total,
            "limit": limit,
            "offset": offset,
            "has_more": offset + limit < total,
        },
    }


def rooms(active):
    query = select(Resource).order_by(Resource.id)
    if active is not None:
        query = query.where(Resource.is_active == active)
    return query


def occupied(room, start, end):
    return (
        select(Booking)
        .where(
            Booking.resource_id == room,
            Booking.status != "cancelled",
            Booking.starts_at < end,
            Booking.ends_at > start,
        )
        .order_by(Booking.starts_at)
    )


def own(uid, room, state, start, end, order):
    query = select(Booking).where(Booking.user_id == uid)
    if room is not None:
        query = query.where(Booking.resource_id == room)
    if state:
        query = query.where(Booking.status == state)
    if start:
        query = query.where(Booking.starts_at >= start)
    if end:
        query = query.where(Booking.starts_at < end)
    return query.order_by(order, Booking.id)
