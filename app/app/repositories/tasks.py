from datetime import date
from typing import Sequence

from sqlalchemy import Select, and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import Deal, Task


class TaskRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    def _base_query(self) -> Select[tuple[Task]]:
        return select(Task)

    async def list(
        self,
        deal_id: int | None,
        only_open: bool | None,
        due_before: date | None,
        due_after: date | None,
    ) -> Sequence[Task]:
        stmt = self._base_query()
        conditions = []
        if deal_id is not None:
            conditions.append(Task.deal_id == deal_id)
        if only_open:
            conditions.append(Task.is_done.is_(False))
        if due_before is not None:
            conditions.append(Task.due_date <= due_before)
        if due_after is not None:
            conditions.append(Task.due_date >= due_after)
        if conditions:
            stmt = stmt.where(and_(*conditions))
        stmt = stmt.order_by(Task.due_date, Task.created_at)
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_by_id(self, task_id: int) -> Task | None:
        stmt = self._base_query().where(Task.id == task_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def create(
        self,
        deal_id: int,
        owner_id: int,
        title: str,
        description: str | None,
        due_date: date,
    ) -> Task:
        task = Task(
            deal_id=deal_id,
            owner_id=owner_id,
            title=title,
            description=description,
            due_date=due_date,
        )
        self.session.add(task)
        await self.session.flush()
        return task


