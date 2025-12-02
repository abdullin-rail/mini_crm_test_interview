from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import Contact, OrganizationRole
from ..repositories.contacts import ContactRepository
from .permissions import can_manage_all


class ContactService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.repo = ContactRepository(session)

    async def list_contacts(
        self,
        organization_id: int,
        role: OrganizationRole,
        current_user_id: int,
        page: int,
        page_size: int,
        search: str | None,
        owner_id: int | None,
    ) -> list[Contact]:
        owner_filter = owner_id
        if owner_id is not None and not can_manage_all(role):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN)
        if not can_manage_all(role):
            owner_filter = current_user_id
        return list(
            await self.repo.list(
                organization_id=organization_id,
                page=page,
                page_size=page_size,
                search=search,
                owner_id=owner_filter,
            )
        )

    async def create_contact(
        self,
        organization_id: int,
        owner_id: int,
        name: str,
        email: str | None,
        phone: str | None,
    ) -> Contact:
        contact = await self.repo.create(
            organization_id=organization_id,
            owner_id=owner_id,
            name=name,
            email=email,
            phone=phone,
        )
        await self.session.commit()
        await self.session.refresh(contact)
        return contact

    async def delete_contact(
        self,
        organization_id: int,
        contact_id: int,
        role: OrganizationRole,
        current_user_id: int,
    ) -> None:
        contact = await self.repo.get_by_id(contact_id, organization_id)
        if not contact:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
        if not can_manage_all(role) and contact.owner_id != current_user_id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN)
        if await self.repo.has_deals(contact_id):
            raise HTTPException(status_code=status.HTTP_409_CONFLICT)
        await self.repo.delete(contact)
        await self.session.commit()


