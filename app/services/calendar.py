import asyncio
import random

import httpx


class Calendar:
    def __init__(self, client):
        self.client = client
        self.cache = {}
        self.locks = [asyncio.Lock() for _ in range(32)]

    async def check(self, day):
        # Одновременные запросы на одну дату делят результат.
        async with self.locks[day.toordinal() % len(self.locks)]:
            if day in self.cache:
                return self.cache[day], False
            for attempt in range(3):
                if attempt:
                    await asyncio.sleep(
                        0.1 * 2 ** (attempt - 1) + random.uniform(0, 0.05)
                    )
                try:
                    response = await self.client.get(day.strftime("%Y%m%d"))
                except httpx.TransportError:
                    continue
                if response.is_server_error:
                    continue
                value = response.text.strip()
                if response.is_success and value in ("0", "1"):
                    if len(self.cache) >= 512:
                        self.cache.pop(next(iter(self.cache)))
                    self.cache[day] = value == "0"
                    return self.cache[day], False
                break

            # При недоступности календаря не сохраняем приблизительный ответ.
            return day.weekday() < 5, True
