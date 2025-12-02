from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import Activity, ActivityType, Deal
from ..repositories.activities import ActivityRepository
from ..repositories.deals import DealRepository


class ActivityService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.repo = ActivityRepository(session)
        self.deal_repo = DealRepository(session)

    async def _get_deal_in_org(self, deal_id: int, organization_id: int) -> Deal:
        deal = await self.deal_repo.get_by_id(deal_id, organization_id)
        if not deal:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
        return deal

    async def list_for_deal(self, organization_id: int, deal_id: int) -> list[Activity]:
        await self._get_deal_in_org(deal_id, organization_id)
        return list(await self.repo.list_for_deal(deal_id))

    async def add_comment(
        self,
        organization_id: int,
        deal_id: int,
        author_id: int,
        payload: dict,
    ) -> Activity:
        await self._get_deal_in_org(deal_id, organization_id)
        activity = await self.repo.add(
            deal_id=deal_id,
            author_id=author_id,
            type_=ActivityType.comment,
            payload=payload,
        )
        await self.session.commit()
        await self.session.refresh(activity)
        return activity


