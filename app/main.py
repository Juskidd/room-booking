import asyncio
import os
from contextlib import asynccontextmanager, suppress
from pathlib import Path
from uuid import uuid4

import httpx
from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import JSONResponse, Response

from app.db import create_sessions
from app.errors import Problem
from app.routers import auth, bookings, rooms
from app.services.auth import Auth
from app.services.bookings import Bookings
from app.services.calendar import Calendar
from app.services.cleanup import cleanup_loop
from app.services.rooms import Rooms


@asynccontextmanager
async def lifespan(app):
    engine, sessions = create_sessions()
    try:
        async with httpx.AsyncClient(
            base_url=os.getenv("CALENDAR_BASE_URL", "http://localhost:9000"),
            timeout=httpx.Timeout(2.0, connect=1.0, read=1.5),
        ) as client:
            calendar = Calendar(client)
            app.state.auth = Auth(sessions)
            app.state.bookings = Bookings(sessions, calendar)
            app.state.rooms = Rooms(sessions, calendar)
            worker = asyncio.create_task(cleanup_loop(sessions))
            try:
                yield
            finally:
                worker.cancel()
                with suppress(asyncio.CancelledError):
                    await worker
    finally:
        await engine.dispose()


app = FastAPI(
    title="Бронирование переговорных", lifespan=lifespan, docs_url=None, redoc_url=None
)
app.include_router(auth.router, prefix="/api/v1")
app.include_router(bookings.router, prefix="/api/v1")
app.include_router(rooms.router, prefix="/api/v1")


@app.get("/api/v1/health", operation_id="healthCheck")
async def health():
    return {"status": "ok"}


def error(code, message, details):
    number = {
        "INVALID_REQUEST": 400,
        "UNAUTHORIZED": 401,
        "FORBIDDEN": 403,
        "NOT_FOUND": 404,
        "VALIDATION_ERROR": 422,
        "NON_WORKING_DAY": 422,
    }.get(code, 409)
    headers = {"WWW-Authenticate": "Bearer"} if number == 401 else {}
    return JSONResponse(
        {
            "error": {
                "code": code,
                "message": message,
                "details": details,
                "request_id": str(uuid4()),
            }
        },
        status_code=number,
        headers=headers,
    )


@app.exception_handler(Problem)
async def problem(request, exc):
    details = []
    if exc.field:
        details.append({"field": exc.field, "issue": exc.code, "message": exc.message})
    return error(exc.code, exc.message, details)


@app.exception_handler(RequestValidationError)
async def invalid(request, exc):
    details = [
        {"field": str(e["loc"][-1]), "issue": e["type"], "message": e["msg"]}
        for e in exc.errors()
    ]
    return error("VALIDATION_ERROR", "Некорректные данные запроса", details)


# Swagger показывает контракт с общими ошибками и примерами запросов.
@app.get("/openapi.yaml", include_in_schema=False)
def contract():
    path = Path(__file__).resolve().parents[1] / "openapi.yaml"
    schema = path.read_text(encoding="utf-8").replace(
        "http://localhost:8000/api/v1", "/api/v1", 1
    )
    return Response(schema, media_type="application/yaml")


@app.get("/docs", include_in_schema=False)
def docs():
    return get_swagger_ui_html(openapi_url="/openapi.yaml", title=app.title)
