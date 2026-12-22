from datetime import UTC, datetime, timedelta

import pytest

from app.errors import Problem
from app.models import Booking
from app.services.check_in import register_arrival


@pytest.fixture
def meeting():
    return Booking(
        user_id=1, status="confirmed", starts_at=datetime(2026, 12, 22, 10, tzinfo=UTC)
    )


def test_owner_at_start(meeting):
    register_arrival(meeting, 1, meeting.starts_at)
    assert meeting.checked_in_at == meeting.starts_at


def test_last_instant_in_window(meeting):
    now = meeting.starts_at + timedelta(minutes=10, microseconds=-1)
    register_arrival(meeting, 1, now)
    assert meeting.checked_in_at == now


def test_early_arrival(meeting):
    with pytest.raises(Problem) as error:
        register_arrival(meeting, 1, meeting.starts_at - timedelta(seconds=1))
    assert error.value.code == "CHECK_IN_CLOSED"
    assert meeting.checked_in_at is None


def test_exact_deadline_before_cleanup(meeting):
    with pytest.raises(Problem) as error:
        register_arrival(meeting, 1, meeting.starts_at + timedelta(minutes=10))
    assert error.value.code == "CHECK_IN_CLOSED"
    assert meeting.checked_in_at is None


def test_another_employee(meeting):
    with pytest.raises(Problem) as error:
        register_arrival(meeting, 2, meeting.starts_at)
    assert error.value.code == "FORBIDDEN"
    assert meeting.checked_in_at is None


@pytest.mark.parametrize("state", ["pending", "cancelled"])
def test_requires_confirmation(meeting, state):
    meeting.status = state
    with pytest.raises(Problem) as error:
        register_arrival(meeting, 1, meeting.starts_at)
    assert error.value.code == "NOT_CONFIRMED"
    assert meeting.checked_in_at is None


def test_second_attempt_preserves_time(meeting):
    register_arrival(meeting, 1, meeting.starts_at)
    with pytest.raises(Problem) as error:
        register_arrival(meeting, 1, meeting.starts_at + timedelta(minutes=1))
    assert error.value.code == "ALREADY_CHECKED_IN"
    assert meeting.checked_in_at == meeting.starts_at
