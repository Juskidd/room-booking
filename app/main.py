from contextlib import asynccontextmanager
from uuid import uuid4

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.db import create_sessions
from app.errors import Problem
from app.routers import auth, bookings, rooms
from app.services.auth import Auth
from app.services.bookings import Bookings
from app.services.rooms import Rooms


@asynccontextmanager
async def lifespan(app):
    engine, sessions = create_sessions()
    app.state.auth = Auth(sessions)
    app.state.bookings = Bookings(sessions)
    app.state.rooms = Rooms(sessions)
    try:
        yield
    finally:
        await engine.dispose()


app = FastAPI(title="Бронирование переговорных", lifespan=lifespan)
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
