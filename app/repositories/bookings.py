from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Resource, User


async def lock_for_booking(session: AsyncSession, user_id: int, resource_id: int):
    # Один порядок блокировок для проверки лимита и свободного времени.
    await session.scalar(select(User.id).where(User.id == user_id).with_for_update())
    return await session.scalar(
        select(Resource).where(Resource.id == resource_id).with_for_update()
    )
