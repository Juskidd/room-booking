from datetime import datetime, time, timedelta, timezone

from app.errors import Problem
from app.models import Resource
from app.repositories import queries

MSK = timezone(timedelta(hours=3))


def next_quarter(value):
    base = value.replace(minute=value.minute // 15 * 15, second=0, microsecond=0)
    return base if base == value else base + timedelta(minutes=15)


class Rooms:
    def __init__(self, sessions, calendar):
        self.calendar = calendar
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
        working, _ = await self.calendar.check(day)
        if room.is_active and working:
            start = datetime.combine(day, time.min, MSK)
            end = start + timedelta(days=1)
            async with self.sessions() as db:
                busy = await db.scalars(queries.occupied(room_id, start, end))
                cursor = max(start, next_quarter(datetime.now(MSK)))
                for item in busy:
                    if item.starts_at - cursor >= timedelta(minutes=15):
                        slots.append({"starts_at": cursor, "ends_at": item.starts_at})
                    cursor = max(cursor, next_quarter(item.ends_at.astimezone(MSK)))
                if end - cursor >= timedelta(minutes=15):
                    slots.append({"starts_at": cursor, "ends_at": end})
        return {"resource_id": room_id, "date": day, "slots": slots}
