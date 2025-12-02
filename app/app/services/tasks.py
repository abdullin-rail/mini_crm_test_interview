from datetime import date

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import ActivityType, Deal, OrganizationRole, Task
from ..repositories.activities import ActivityRepository
from ..repositories.deals import DealRepository
from ..repositories.tasks import TaskRepository
from .permissions import can_manage_all


class TaskService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.repo = TaskRepository(session)
        self.deal_repo = DealRepository(session)
        self.activity_repo = ActivityRepository(session)

    async def list_tasks(
        self,
        deal_id: int | None,
        only_open: bool | None,
        due_before: date | None,
        due_after: date | None,
    ) -> list[Task]:
        return list(
            await self.repo.list(
                deal_id=deal_id,
                only_open=only_open,
                due_before=due_before,
                due_after=due_after,
            )
        )

    async def _get_deal_in_org(self, deal_id: int, organization_id: int) -> Deal:
        deal = await self.deal_repo.get_by_id(deal_id, organization_id)
        if not deal:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
        return deal

    async def create_task(
        self,
        organization_id: int,
        role: OrganizationRole,
        current_user_id: int,
        deal_id: int,
        title: str,
        description: str | None,
        due_date: date,
    ) -> Task:
        if due_date < date.today():
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST)

        deal = await self._get_deal_in_org(deal_id, organization_id)
        if not can_manage_all(role) and deal.owner_id != current_user_id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN)

        task = await self.repo.create(
            deal_id=deal_id,
            owner_id=current_user_id,
            title=title,
            description=description,
            due_date=due_date,
        )
        await self.activity_repo.add(
            deal_id=deal_id,
            author_id=current_user_id,
            type_=ActivityType.task_created,
            payload={"task_id": task.id, "title": task.title},
        )
        await self.session.commit()
        await self.session.refresh(task)
        return task


