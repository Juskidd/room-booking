from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.errors import Problem
from app.models import Booking, BookingRequest
from app.repositories import queries
from app.repositories.bookings import lock_for_booking
from app.schemas import BookingView
from app.services.check_in import register_arrival
from app.services.cleanup import CONFIRM_TIMEOUT
from app.services.rooms import MSK


def check_time(data):
    start = data.starts_at.astimezone(MSK)
    if (
        start <= datetime.now(UTC)
        or start.minute % 15
        or start.second
        or start.microsecond
    ):
        raise Problem(
            "VALIDATION_ERROR",
            "Начало должно быть в будущем с шагом 15 минут",
            "starts_at",
        )
    if not timedelta(minutes=15) <= data.ends_at - start <= timedelta(hours=8):
        raise Problem(
            "VALIDATION_ERROR", "Длительность от 15 минут до 8 часов", "ends_at"
        )


class Bookings:
    def __init__(self, sessions, calendar):
        self.calendar = calendar
        self.sessions = sessions

    async def create(self, uid, data, key):
        payload = data.model_dump(mode="json")
        # Не держим блокировки PostgreSQL во время сетевого запроса.
        working, stale = await self.calendar.check(
            data.starts_at.astimezone(MSK).date()
        )
        async with self.sessions.begin() as db:
            room = await lock_for_booking(db, uid, data.resource_id)
            saved = await db.get(BookingRequest, (uid, key))
            if saved:
                if saved.payload != payload:
                    raise Problem(
                        "IDEMPOTENCY_MISMATCH",
                        "Ключ уже использован для другого запроса",
                    )
                return BookingView.model_validate(saved.result)
            if not room:
                raise Problem("NOT_FOUND", "Переговорная не найдена")
            if not room.is_active:
                raise Problem("RESOURCE_INACTIVE", "Переговорная недоступна")
            check_time(data)
            if not working:
                raise Problem("NON_WORKING_DAY", "Выходной день", "starts_at")
            if await db.scalar(queries.occupied(room.id, data.starts_at, data.ends_at)):
                raise Problem("SLOT_TAKEN", "Время занято")
            count = await db.scalar(
                select(func.count())
                .select_from(Booking)
                .where(
                    Booking.user_id == uid,
                    Booking.ends_at > func.now(),
                    Booking.status != "cancelled",
                )
            )
            if count >= 5:
                raise Problem("BOOKING_LIMIT_REACHED", "Уже есть пять активных броней")
            booking = Booking(
                user_id=uid, calendar_data_stale=stale, **data.model_dump()
            )
            db.add(booking)
            try:
                await db.flush()
            except IntegrityError as exc:
                if getattr(exc.orig, "sqlstate", None) == "23P01":
                    raise Problem("SLOT_TAKEN", "Время занято") from exc
                raise
            result = BookingView.model_validate(booking)
            db.add(
                BookingRequest(
                    user_id=uid,
                    key=key,
                    payload=payload,
                    result=result.model_dump(mode="json"),
                )
            )
            return result

    async def list(self, uid, room, state, start, end, sort, limit, offset):
        fields = {"starts_at": Booking.starts_at, "created_at": Booking.created_at}
        field = fields.get(sort.removeprefix("-"))
        if field is None:
            raise Problem("INVALID_REQUEST", "Неизвестное поле сортировки")
        order = field.desc() if sort.startswith("-") else field
        async with self.sessions() as db:
            return await queries.page(
                db, queries.own(uid, room, state, start, end, order), limit, offset
            )

    async def check_in(self, uid, booking_id):
        async with self.sessions.begin() as db:
            item = await db.get(Booking, booking_id, with_for_update=True)
            if item is None:
                raise Problem("NOT_FOUND", "Бронь не найдена")
            register_arrival(item, uid, datetime.now(UTC))
            return {"booking_id": item.id, "checked_in_at": item.checked_in_at}

    async def get(self, uid, booking_id, action=None):
        async with self.sessions.begin() as db:
            item = await db.get(Booking, booking_id, with_for_update=bool(action))
            if not item:
                raise Problem("NOT_FOUND", "Бронь не найдена")
            if item.user_id != uid:
                raise Problem("FORBIDDEN", "Доступно только владельцу")
            if (
                action == "confirm"
                and datetime.now(UTC) >= item.created_at + CONFIRM_TIMEOUT
            ):
                raise Problem("INVALID_TRANSITION", "Срок подтверждения истёк")
            if action:
                if item.status == "cancelled" or (
                    action == "confirm" and item.status != "pending"
                ):
                    raise Problem("INVALID_TRANSITION", "Недопустимое изменение брони")
                item.status = "confirmed" if action == "confirm" else "cancelled"
            return item
