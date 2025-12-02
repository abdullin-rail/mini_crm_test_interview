from datetime import datetime, timedelta
from decimal import Decimal
from typing import Any, Mapping, Sequence

from sqlalchemy import Select, and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import Deal, DealStage, DealStatus


class DealRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    def _base_query(self, organization_id: int) -> Select[tuple[Deal]]:
        return select(Deal).where(Deal.organization_id == organization_id)

    async def list(
        self,
        organization_id: int,
        page: int,
        page_size: int,
        statuses: list[DealStatus] | None,
        min_amount: Decimal | None,
        max_amount: Decimal | None,
        stage: DealStage | None,
        owner_id: int | None,
        order_by: str | None,
        order: str | None,
    ) -> Sequence[Deal]:
        stmt = self._base_query(organization_id)
        if statuses:
            stmt = stmt.where(Deal.status.in_(statuses))
        if min_amount is not None:
            stmt = stmt.where(Deal.amount >= min_amount)
        if max_amount is not None:
            stmt = stmt.where(Deal.amount <= max_amount)
        if stage is not None:
            stmt = stmt.where(Deal.stage == stage)
        if owner_id is not None:
            stmt = stmt.where(Deal.owner_id == owner_id)

        field_map: dict[str, Any] = {
            "created_at": Deal.created_at,
            "amount": Deal.amount,
        }
        sort_field = field_map.get(order_by or "created_at", Deal.created_at)
        if order == "desc":
            stmt = stmt.order_by(sort_field.desc())
        else:
            stmt = stmt.order_by(sort_field.asc())

        stmt = stmt.offset((page - 1) * page_size).limit(page_size)
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_by_id(self, deal_id: int, organization_id: int) -> Deal | None:
        stmt = self._base_query(organization_id).where(Deal.id == deal_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def create(
        self,
        organization_id: int,
        contact_id: int,
        owner_id: int,
        title: str,
        amount: Decimal,
        currency: str,
    ) -> Deal:
        deal = Deal(
            organization_id=organization_id,
            contact_id=contact_id,
            owner_id=owner_id,
            title=title,
            amount=amount,
            currency=currency,
        )
        self.session.add(deal)
        await self.session.flush()
        return deal

    async def get_summary(self, organization_id: int, days: int) -> Mapping[str, Any]:
        stmt_counts = (
            select(Deal.status, func.count(Deal.id), func.sum(Deal.amount))
            .where(Deal.organization_id == organization_id)
            .group_by(Deal.status)
        )
        result = await self.session.execute(stmt_counts)
        by_status: dict[DealStatus, dict[str, Any]] = {}
        for status, count, total in result.all():
            by_status[status] = {
                "count": int(count or 0),
                "total_amount": float(total or 0),
            }

        stmt_avg = select(func.avg(Deal.amount)).where(
            and_(Deal.organization_id == organization_id, Deal.status == DealStatus.won)
        )
        avg_result = await self.session.execute(stmt_avg)
        avg_amount = avg_result.scalar_one()

        since = datetime.utcnow() - timedelta(days=days)
        stmt_new = select(func.count(Deal.id)).where(
            and_(Deal.organization_id == organization_id, Deal.created_at >= since)
        )
        new_result = await self.session.execute(stmt_new)
        new_count = new_result.scalar_one()

        return {
            "by_status": {
                status.value: value for status, value in by_status.items()
            },
            "avg_won_amount": float(avg_amount or 0),
            "new_deals": int(new_count or 0),
        }

    async def get_funnel(self, organization_id: int) -> Mapping[str, Any]:
        stmt = (
            select(Deal.stage, Deal.status, func.count(Deal.id))
            .where(Deal.organization_id == organization_id)
            .group_by(Deal.stage, Deal.status)
        )
        result = await self.session.execute(stmt)

        counts: dict[str, dict[str, int]] = {}
        for stage, status, count in result.all():
            stage_key = stage.value
            status_key = status.value
            counts.setdefault(stage_key, {})
            counts[stage_key][status_key] = int(count or 0)

        stages_order = [
            DealStage.qualification.value,
            DealStage.proposal.value,
            DealStage.negotiation.value,
            DealStage.closed.value,
        ]
        conversion: dict[str, float] = {}
        for i in range(1, len(stages_order)):
            prev_stage = stages_order[i - 1]
            current_stage = stages_order[i]
            prev_total = sum(counts.get(prev_stage, {}).values())
            current_total = sum(counts.get(current_stage, {}).values())
            if prev_total > 0:
                conversion[current_stage] = round(current_total / prev_total * 100, 2)
            else:
                conversion[current_stage] = 0.0

        return {"counts": counts, "conversion": conversion}


