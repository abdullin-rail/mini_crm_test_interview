from typing import Annotated

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from ..core.security import decode_token
from ..db.session import get_session
from ..models.user import User
from ..repositories.users import UserRepository


async def get_current_user(
    db: Annotated[AsyncSession, Depends(get_session)],
    authorization: Annotated[str | None, Header()] = None,
) -> User:
    if authorization is None or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED)
    token = authorization.split(" ", 1)[1]
    try:
        payload = decode_token(token)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED)
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED)
    repo = UserRepository(db)
    user = await repo.get_by_id(int(user_id))
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED)
    return user


async def get_org_id(x_organization_id: Annotated[int | None, Header()] = None) -> int:
    if x_organization_id is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST)
    return x_organization_id


CurrentUser = Annotated[User, Depends(get_current_user)]
CurrentOrgId = Annotated[int, Depends(get_org_id)]
DbSession = Annotated[AsyncSession, Depends(get_session)]


