import asyncio
import secrets
from time import monotonic

from sqlalchemy import select

from app.errors import Problem
from app.models import User
from app.passwords import verify_password


class Auth:
    def __init__(self, sessions):
        self.sessions = sessions
        self.tokens = {}

    async def login(self, data):
        async with self.sessions() as db:
            user = await db.scalar(select(User).where(User.username == data.username))
        if not user or not await asyncio.to_thread(
            verify_password, data.password, user.password_hash
        ):
            raise Problem("UNAUTHORIZED", "Неверный логин или пароль")
        now = monotonic()
        self.tokens = {key: v for key, v in self.tokens.items() if v[1] > now}
        token = secrets.token_urlsafe(32)
        self.tokens[token] = (user.id, now + 3600)
        return token

    async def current(self, token):
        uid, expiry = self.tokens.get(token, (None, 0))
        if expiry > monotonic():
            async with self.sessions() as db:
                user = await db.get(User, uid)
                if user:
                    return user
        raise Problem("UNAUTHORIZED", "Необходимо войти")
