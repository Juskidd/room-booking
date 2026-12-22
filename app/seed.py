import asyncio

from sqlalchemy.dialects.postgresql import insert

from app.db import create_sessions
from app.models import User
from app.passwords import hash_password


async def main():
    engine, sessions = create_sessions()
    try:
        async with sessions.begin() as session:
            for name in ("alice", "bob", "admin"):
                statement = insert(User).values(
                    username=name,
                    password_hash=hash_password(f"{name}-secret"),
                    is_admin=name == "admin",
                )
                await session.execute(
                    statement.on_conflict_do_nothing(index_elements=["username"])
                )
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
