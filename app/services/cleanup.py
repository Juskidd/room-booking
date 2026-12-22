import asyncio
import logging
from datetime import timedelta

from sqlalchemy import func, update
from sqlalchemy.exc import SQLAlchemyError

from app.models import Booking

CONFIRM_TIMEOUT = timedelta(minutes=15)


async def expire_pending(sessions):
    async with sessions.begin() as db:
        await db.execute(
            update(Booking)
            .where(
                Booking.status == "pending",
                Booking.created_at <= func.now() - CONFIRM_TIMEOUT,
            )
            .values(status="cancelled")
        )


async def cleanup_loop(sessions):
    while True:
        try:
            await expire_pending(sessions)
        except SQLAlchemyError:
            logging.getLogger(__name__).exception(
                "Не удалось отменить просроченные брони"
            )
        await asyncio.sleep(5)
