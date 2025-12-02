from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from pydantic import BaseModel

from ...core.deps import CurrentOrgId, CurrentUser, DbSession
from ...models import Deal, DealStage, DealStatus
from ...services.deals import DealService
from ...services.permissions import get_user_role


router = APIRouter(prefix="/deals", tags=["deals"])


class DealCreate(BaseModel):
    contact_id: int
    title: str
    amount: Decimal
    currency: str


class DealUpdate(BaseModel):
    status: DealStatus | None = None
    stage: DealStage | None = None
    title: str | None = None
    amount: Decimal | None = None


class DealOut(BaseModel):
    id: int
    organization_id: int
    contact_id: int
    owner_id: int | None
    title: str
    amount: Decimal
    currency: str
    status: DealStatus
    stage: DealStage

    class Config:
        from_attributes = True


@router.get("", response_model=list[DealOut])
async def list_deals(
    current_user: CurrentUser,
    org_id: CurrentOrgId,
    session: DbSession,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status_values: Annotated[list[DealStatus] | None, Query(alias="status")] = None,
    min_amount: Decimal | None = Query(None, ge=0),
    max_amount: Decimal | None = Query(None, ge=0),
    stage: DealStage | None = None,
    owner_id: int | None = None,
    order_by: str | None = Query("created_at"),
    order: str | None = Query("desc"),
) -> list[DealOut]:
    role = await get_user_role(session, current_user.id, org_id)
    if role is None:
        return []
    service = DealService(session)
    deals = await service.list_deals(
        organization_id=org_id,
        role=role,
        current_user_id=current_user.id,
        page=page,
        page_size=page_size,
        statuses=status_values,
        min_amount=min_amount,
        max_amount=max_amount,
        stage=stage,
        owner_id=owner_id,
        order_by=order_by,
        order=order,
    )
    return [DealOut.model_validate(d) for d in deals]


@router.post("", response_model=DealOut, status_code=status.HTTP_201_CREATED)
async def create_deal(
    payload: DealCreate,
    current_user: CurrentUser,
    org_id: CurrentOrgId,
    session: DbSession,
) -> DealOut:
    service = DealService(session)
    deal = await service.create_deal(
        organization_id=org_id,
        contact_id=payload.contact_id,
        owner_id=current_user.id,
        title=payload.title,
        amount=payload.amount,
        currency=payload.currency,
    )
    return DealOut.model_validate(deal)


@router.patch("/{deal_id}", response_model=DealOut)
async def update_deal(
    deal_id: int,
    payload: DealUpdate,
    current_user: CurrentUser,
    org_id: CurrentOrgId,
    session: DbSession,
) -> DealOut:
    role = await get_user_role(session, current_user.id, org_id)
    if role is None:
        from fastapi import HTTPException
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN)
    service = DealService(session)
    deal = await service.update_deal(
        organization_id=org_id,
        deal_id=deal_id,
        role=role,
        current_user_id=current_user.id,
        status_value=payload.status,
        stage_value=payload.stage,
        title=payload.title,
        amount=payload.amount,
    )
    return DealOut.model_validate(deal)


