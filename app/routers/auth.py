from typing import Annotated

from fastapi import APIRouter, Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.models import User
from app.schemas import Login, Token

router = APIRouter()
bearer = HTTPBearer(auto_error=False)


async def current(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
):
    return await request.app.state.auth.current(
        credentials.credentials if credentials else None
    )


@router.post("/auth/token", operation_id="issueToken")
async def login(data: Login, request: Request) -> Token:
    return Token(access_token=await request.app.state.auth.login(data))


CurrentUser = Annotated[User, Depends(current)]
