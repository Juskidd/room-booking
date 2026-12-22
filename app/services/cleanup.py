import asyncio
import logging
from datetime import timedelta

from sqlalchemy import func, update
from sqlalchemy.exc import SQLAlchemyError

from app.models import Booking
from app.services.check_in import CHECK_IN_WINDOW

CONFIRM_TIMEOUT = timedelta(minutes=15)


async def expire_bookings(sessions):
    async with sessions.begin() as db:
        await db.execute(
            update(Booking)
            .where(
                (
                    (Booking.status == "pending")
                    & (Booking.created_at <= func.now() - CONFIRM_TIMEOUT)
                )
                | (
                    (Booking.status == "confirmed")
                    & Booking.checked_in_at.is_(None)
                    & (Booking.starts_at <= func.now() - CHECK_IN_WINDOW)
                )
            )
            .values(status="cancelled")
        )


async def cleanup_loop(sessions):
    while True:
        try:
            await expire_bookings(sessions)
        except SQLAlchemyError:
            logging.getLogger(__name__).exception(
                "Не удалось отменить просроченные брони"
            )
        await asyncio.sleep(5)
