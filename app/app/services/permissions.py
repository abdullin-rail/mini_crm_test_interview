from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from ..models import OrganizationMember, OrganizationRole


async def get_user_role(
    session: AsyncSession,
    user_id: int,
    organization_id: int,
) -> OrganizationRole | None:
    stmt = select(OrganizationMember.role).where(
        OrganizationMember.user_id == user_id,
        OrganizationMember.organization_id == organization_id,
    )
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


def can_manage_all(role: OrganizationRole) -> bool:
    return role in {OrganizationRole.owner, OrganizationRole.admin, OrganizationRole.manager}


def is_owner_or_admin(role: OrganizationRole) -> bool:
    return role in {OrganizationRole.owner, OrganizationRole.admin}


