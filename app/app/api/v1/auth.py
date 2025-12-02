from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr
from pydantic.types import constr
from sqlalchemy.ext.asyncio import AsyncSession

from ...core.config import get_settings
from ...core.security import create_token, hash_password, verify_password
from ...db.session import get_session
from ...models import OrganizationRole
from ...repositories.organizations import OrganizationRepository
from ...repositories.users import UserRepository


router = APIRouter(prefix="/auth", tags=["auth"])


class RegisterRequest(BaseModel):
    email: EmailStr
    password: constr(min_length=8, max_length=72)
    name: str
    organization_name: str


class TokenPair(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


@router.post("/register", response_model=TokenPair, status_code=status.HTTP_201_CREATED)
async def register(
    payload: RegisterRequest,
    session: AsyncSession = Depends(get_session),
) -> TokenPair:
    settings = get_settings()
    user_repo = UserRepository(session)
    org_repo = OrganizationRepository(session)

    existing = await user_repo.get_by_email(payload.email)
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="email_taken")

    hashed = hash_password(payload.password)
    user = await user_repo.create(email=payload.email, hashed_password=hashed, name=payload.name)
    organization = await org_repo.create(name=payload.organization_name)
    await user_repo.add_membership(
        organization_id=organization.id,
        user_id=user.id,
        role=OrganizationRole.owner,
    )
    await session.commit()

    access_expires = timedelta(minutes=settings.access_token_expire_minutes)
    refresh_expires = timedelta(days=settings.refresh_token_expire_days)
    access_token = create_token({"sub": str(user.id)}, expires_delta=access_expires)
    refresh_token = create_token({"sub": str(user.id)}, expires_delta=refresh_expires, refresh=True)
    return TokenPair(access_token=access_token, refresh_token=refresh_token)


@router.post("/login", response_model=TokenPair)
async def login(
    payload: LoginRequest,
    session: AsyncSession = Depends(get_session),
) -> TokenPair:
    settings = get_settings()
    user_repo = UserRepository(session)

    user = await user_repo.get_by_email(payload.email)
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="invalid_credentials")

    access_expires = timedelta(minutes=settings.access_token_expire_minutes)
    refresh_expires = timedelta(days=settings.refresh_token_expire_days)
    access_token = create_token({"sub": str(user.id)}, expires_delta=access_expires)
    refresh_token = create_token({"sub": str(user.id)}, expires_delta=refresh_expires, refresh=True)
    return TokenPair(access_token=access_token, refresh_token=refresh_token)


