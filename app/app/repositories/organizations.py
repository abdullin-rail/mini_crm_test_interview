from typing import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import Organization, OrganizationMember


class OrganizationRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, name: str) -> Organization:
        organization = Organization(name=name)
        self.session.add(organization)
        await self.session.flush()
        return organization

    async def get_for_user(self, user_id: int) -> Sequence[Organization]:
        stmt = (
            select(Organization)
            .join(OrganizationMember)
            .where(OrganizationMember.user_id == user_id)
            .order_by(Organization.created_at)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_by_id_for_user(self, organization_id: int, user_id: int) -> Organization | None:
        stmt = (
            select(Organization)
            .join(OrganizationMember)
            .where(
                Organization.id == organization_id,
                OrganizationMember.user_id == user_id,
            )
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()


