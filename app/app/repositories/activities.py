from typing import Sequence

from sqlalchemy import Select, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import Activity, ActivityType


class ActivityRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    def _base_query(self, deal_id: int) -> Select[tuple[Activity]]:
        return select(Activity).where(Activity.deal_id == deal_id)

    async def list_for_deal(self, deal_id: int) -> Sequence[Activity]:
        stmt = self._base_query(deal_id).order_by(Activity.created_at.desc())
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def add(
        self,
        deal_id: int,
        author_id: int | None,
        type_: ActivityType,
        payload: dict,
    ) -> Activity:
        activity = Activity(
            deal_id=deal_id,
            author_id=author_id,
            type=type_,
            payload=payload,
        )
        self.session.add(activity)
        await self.session.flush()
        return activity


