from datetime import timedelta

from app.errors import Problem

CHECK_IN_WINDOW = timedelta(minutes=10)


def register_arrival(booking, user_id, now):
    if booking.user_id != user_id:
        raise Problem("FORBIDDEN", "Отметиться может только владелец")
    if booking.status != "confirmed":
        raise Problem("NOT_CONFIRMED", "Нужна подтверждённая бронь")
    if booking.checked_in_at is not None:
        raise Problem("ALREADY_CHECKED_IN", "Приход уже зарегистрирован")
    if not booking.starts_at <= now < booking.starts_at + CHECK_IN_WINDOW:
        raise Problem(
            "CHECK_IN_CLOSED", "Регистрация доступна в первые 10 минут встречи"
        )
    booking.checked_in_at = now
