from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from ...core.deps import CurrentUser
from ...db.session import get_session
from ...repositories.organizations import OrganizationRepository


router = APIRouter(prefix="/organizations", tags=["organizations"])


class OrganizationOut(BaseModel):
    id: int
    name: str

    class Config:
        from_attributes = True


@router.get("/me", response_model=list[OrganizationOut])
async def get_my_organizations(
    current_user: CurrentUser,
    session: AsyncSession = Depends(get_session),
) -> list[OrganizationOut]:
    repo = OrganizationRepository(session)
    organizations = await repo.get_for_user(current_user.id)
    return [OrganizationOut.model_validate(o) for o in organizations]


