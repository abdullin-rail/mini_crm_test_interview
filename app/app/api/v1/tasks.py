from datetime import date

from fastapi import APIRouter, Depends, Query, status
from pydantic import BaseModel

from ...core.deps import CurrentOrgId, CurrentUser, DbSession
from ...services.permissions import get_user_role
from ...services.tasks import TaskService


router = APIRouter(prefix="/tasks", tags=["tasks"])


class TaskCreate(BaseModel):
    deal_id: int
    title: str
    description: str | None = None
    due_date: date


class TaskOut(BaseModel):
    id: int
    deal_id: int
    owner_id: int | None
    title: str
    description: str | None
    due_date: date
    is_done: bool

    class Config:
        from_attributes = True


@router.get("", response_model=list[TaskOut])
async def list_tasks(
    session: DbSession,
    deal_id: int | None = None,
    only_open: bool | None = None,
    due_before: date | None = None,
    due_after: date | None = None,
) -> list[TaskOut]:
    service = TaskService(session)
    tasks = await service.list_tasks(
        deal_id=deal_id,
        only_open=only_open,
        due_before=due_before,
        due_after=due_after,
    )
    return [TaskOut.model_validate(t) for t in tasks]


@router.post("", response_model=TaskOut, status_code=status.HTTP_201_CREATED)
async def create_task(
    payload: TaskCreate,
    current_user: CurrentUser,
    org_id: CurrentOrgId,
    session: DbSession,
) -> TaskOut:
    role = await get_user_role(session, current_user.id, org_id)
    if role is None:
        from fastapi import HTTPException
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN)
    service = TaskService(session)
    task = await service.create_task(
        organization_id=org_id,
        role=role,
        current_user_id=current_user.id,
        deal_id=payload.deal_id,
        title=payload.title,
        description=payload.description,
        due_date=payload.due_date,
    )
    return TaskOut.model_validate(task)


