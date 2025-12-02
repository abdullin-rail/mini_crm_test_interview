from typing import Sequence

from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import Contact, Deal


class ContactRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    def _base_query(self, organization_id: int) -> Select[tuple[Contact]]:
        return select(Contact).where(Contact.organization_id == organization_id)

    async def list(
        self,
        organization_id: int,
        page: int,
        page_size: int,
        search: str | None,
        owner_id: int | None,
    ) -> Sequence[Contact]:
        stmt = self._base_query(organization_id)
        if search:
            pattern = f"%{search}%"
            stmt = stmt.where((Contact.name.ilike(pattern)) | (Contact.email.ilike(pattern)))
        if owner_id is not None:
            stmt = stmt.where(Contact.owner_id == owner_id)
        stmt = stmt.order_by(Contact.created_at.desc())
        stmt = stmt.offset((page - 1) * page_size).limit(page_size)
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_by_id(self, contact_id: int, organization_id: int) -> Contact | None:
        stmt = self._base_query(organization_id).where(Contact.id == contact_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def create(
        self,
        organization_id: int,
        owner_id: int,
        name: str,
        email: str | None,
        phone: str | None,
    ) -> Contact:
        contact = Contact(
            organization_id=organization_id,
            owner_id=owner_id,
            name=name,
            email=email,
            phone=phone,
        )
        self.session.add(contact)
        await self.session.flush()
        return contact

    async def delete(self, contact: Contact) -> None:
        await self.session.delete(contact)

    async def has_deals(self, contact_id: int) -> bool:
        stmt = select(func.count(Deal.id)).where(Deal.contact_id == contact_id)
        result = await self.session.execute(stmt)
        return result.scalar_one() > 0


