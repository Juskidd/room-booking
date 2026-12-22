from datetime import datetime, timedelta, time, timezone
from app.models import Resource
from app.errors import Problem
from app.repositories import queries

MSK = timezone(timedelta(hours=3))


class Rooms:
    def __init__(self, sessions):
        self.sessions = sessions

    async def create(self, user, data):
        if not user.is_admin:
            raise Problem(
                "FORBIDDEN", "Создавать переговорные может только администратор"
            )
        async with self.sessions.begin() as db:
            room = Resource(**data.model_dump())
            db.add(room)
        return room

    async def get(self, room_id):
        async with self.sessions() as db:
            room = await db.get(Resource, room_id)
            if not room:
                raise Problem("NOT_FOUND", "Переговорная не найдена")
            return room

    async def list(self, active, limit, offset):
        async with self.sessions() as db:
            return await queries.page(db, queries.rooms(active), limit, offset)

    async def availability(self, room_id, day):
        room = await self.get(room_id)
        slots = []
        if room.is_active and day.weekday() < 5:
            start = datetime.combine(day, time.min, MSK)
            end = start + timedelta(days=1)
            async with self.sessions() as db:
                busy = await db.scalars(queries.occupied(room_id, start, end))
                cursor = max(start, datetime.now(MSK))
                for item in busy:
                    if item.starts_at - cursor >= timedelta(minutes=15):
                        slots.append(dict(starts_at=cursor, ends_at=item.starts_at))
                    cursor = max(cursor, item.ends_at)
                if end - cursor >= timedelta(minutes=15):
                    slots.append(dict(starts_at=cursor, ends_at=end))
        return dict(resource_id=room_id, date=day, slots=slots)
