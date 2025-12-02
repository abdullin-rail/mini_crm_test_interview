from fastapi import APIRouter, Depends, Query, status
from pydantic import BaseModel, EmailStr

from ...core.deps import CurrentOrgId, CurrentUser, DbSession
from ...models import Contact, OrganizationRole
from ...services.contacts import ContactService
from ...services.permissions import get_user_role


router = APIRouter(prefix="/contacts", tags=["contacts"])


class ContactCreate(BaseModel):
    name: str
    email: EmailStr | None = None
    phone: str | None = None


class ContactOut(BaseModel):
    id: int
    organization_id: int
    owner_id: int | None
    name: str
    email: str | None
    phone: str | None

    class Config:
        from_attributes = True


@router.get("", response_model=list[ContactOut])
async def list_contacts(
    current_user: CurrentUser,
    org_id: CurrentOrgId,
    session: DbSession,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: str | None = None,
    owner_id: int | None = None,
) -> list[ContactOut]:
    role = await get_user_role(session, current_user.id, org_id)
    if role is None:
        return []
    service = ContactService(session)
    contacts = await service.list_contacts(
        organization_id=org_id,
        role=role,
        current_user_id=current_user.id,
        page=page,
        page_size=page_size,
        search=search,
        owner_id=owner_id,
    )
    return [ContactOut.model_validate(c) for c in contacts]


@router.post("", response_model=ContactOut, status_code=status.HTTP_201_CREATED)
async def create_contact(
    payload: ContactCreate,
    current_user: CurrentUser,
    org_id: CurrentOrgId,
    session: DbSession,
) -> ContactOut:
    service = ContactService(session)
    contact = await service.create_contact(
        organization_id=org_id,
        owner_id=current_user.id,
        name=payload.name,
        email=payload.email,
        phone=payload.phone,
    )
    return ContactOut.model_validate(contact)


@router.delete("/{contact_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_contact(
    contact_id: int,
    current_user: CurrentUser,
    org_id: CurrentOrgId,
    session: DbSession,
) -> None:
    role_value = await get_user_role(session, current_user.id, org_id)
    if role_value is None:
        return
    service = ContactService(session)
    await service.delete_contact(
        organization_id=org_id,
        contact_id=contact_id,
        role=role_value,
        current_user_id=current_user.id,
    )


