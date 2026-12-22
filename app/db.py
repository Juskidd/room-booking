import os

from sqlalchemy import URL
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine


def database_url():
    if "DATABASE_URL" in os.environ:
        return os.environ["DATABASE_URL"]
    return URL.create(
        "postgresql+asyncpg",
        username=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
        host="db",
        database=os.environ["POSTGRES_DB"],
    )


def create_sessions():
    engine = create_async_engine(database_url())
    return engine, async_sessionmaker(engine, expire_on_commit=False)
