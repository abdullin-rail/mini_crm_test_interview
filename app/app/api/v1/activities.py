from fastapi import APIRouter, Depends, status
from pydantic import BaseModel

from ...core.deps import CurrentOrgId, CurrentUser, DbSession
from ...models import ActivityType
from ...services.activities import ActivityService


router = APIRouter(prefix="/deals/{deal_id}/activities", tags=["activities"])


class ActivityPayload(BaseModel):
    type: ActivityType
    payload: dict


class ActivityOut(BaseModel):
    id: int
    deal_id: int
    author_id: int | None
    type: ActivityType
    payload: dict

    class Config:
        from_attributes = True


@router.get("", response_model=list[ActivityOut])
async def list_activities(
    deal_id: int,
    org_id: CurrentOrgId,
    session: DbSession,
) -> list[ActivityOut]:
    service = ActivityService(session)
    activities = await service.list_for_deal(organization_id=org_id, deal_id=deal_id)
    return [ActivityOut.model_validate(a) for a in activities]


@router.post("", response_model=ActivityOut, status_code=status.HTTP_201_CREATED)
async def add_comment(
    deal_id: int,
    payload: ActivityPayload,
    current_user: CurrentUser,
    org_id: CurrentOrgId,
    session: DbSession,
) -> ActivityOut:
    if payload.type != ActivityType.comment:
        from fastapi import HTTPException
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST)
    service = ActivityService(session)
    activity = await service.add_comment(
        organization_id=org_id,
        deal_id=deal_id,
        author_id=current_user.id,
        payload=payload.payload,
    )
    return ActivityOut.model_validate(activity)


