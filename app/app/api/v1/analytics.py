from fastapi import APIRouter, Depends
from pydantic import BaseModel

from ...core.deps import CurrentOrgId, DbSession
from ...repositories.deals import DealRepository


router = APIRouter(prefix="/analytics/deals", tags=["analytics"])


class DealsSummaryOut(BaseModel):
    by_status: dict[str, dict[str, float | int]]
    avg_won_amount: float
    new_deals: int


class DealsFunnelOut(BaseModel):
    counts: dict[str, dict[str, int]]
    conversion: dict[str, float]


@router.get("/summary", response_model=DealsSummaryOut)
async def deals_summary(
    org_id: CurrentOrgId,
    session: DbSession,
) -> DealsSummaryOut:
    repo = DealRepository(session)
    data = await repo.get_summary(organization_id=org_id, days=30)
    return DealsSummaryOut.model_validate(data)


@router.get("/funnel", response_model=DealsFunnelOut)
async def deals_funnel(
    org_id: CurrentOrgId,
    session: DbSession,
) -> DealsFunnelOut:
    repo = DealRepository(session)
    data = await repo.get_funnel(organization_id=org_id)
    return DealsFunnelOut.model_validate(data)


