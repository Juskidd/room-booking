import asyncio
from datetime import date

import httpx
import pytest

from app.services.calendar import Calendar

pytestmark = pytest.mark.asyncio
MONDAY = date(2026, 12, 21)


async def test_same_day_requested_once():
    calls = []

    async def holiday(request):
        calls.append(request.url.path)
        await asyncio.sleep(0)
        return httpx.Response(200, text="1")

    async with httpx.AsyncClient(
        base_url="http://calendar", transport=httpx.MockTransport(holiday)
    ) as client:
        calendar = Calendar(client)
        results = await asyncio.gather(calendar.check(MONDAY), calendar.check(MONDAY))
        assert results == [(False, False), (False, False)]
        assert calls == ["/20261221"]


async def test_client_error_not_retried_or_cached():
    replies = iter([httpx.Response(400), httpx.Response(200, text="1")])
    async with httpx.AsyncClient(
        base_url="http://calendar",
        transport=httpx.MockTransport(lambda request: next(replies)),
    ) as client:
        calendar = Calendar(client)
        assert await calendar.check(MONDAY) == (True, True)
        assert await calendar.check(MONDAY) == (False, False)


async def test_recovery_after_server_error():
    replies = iter([httpx.Response(503), httpx.Response(200, text="0")])
    async with httpx.AsyncClient(
        base_url="http://calendar",
        transport=httpx.MockTransport(lambda request: next(replies)),
    ) as client:
        assert await Calendar(client).check(MONDAY) == (True, False)
