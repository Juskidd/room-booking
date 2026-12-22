from fastapi import APIRouter, Depends, Request
from fastapi.security import HTTPBearer
from app.schemas import Login, Token

router = APIRouter()
bearer = HTTPBearer(auto_error=False)


async def current(request: Request, credentials=Depends(bearer)):
    return await request.app.state.auth.current(
        credentials.credentials if credentials else None
    )


@router.post("/auth/token", operation_id="issueToken")
async def login(data: Login, request: Request) -> Token:
    return Token(access_token=await request.app.state.auth.login(data))
