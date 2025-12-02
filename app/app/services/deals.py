from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import (
    ActivityType,
    Contact,
    Deal,
    DealStage,
    DealStatus,
    OrganizationRole,
)
from ..repositories.activities import ActivityRepository
from ..repositories.contacts import ContactRepository
from ..repositories.deals import DealRepository
from .permissions import can_manage_all, is_owner_or_admin


stage_order = [
    DealStage.qualification,
    DealStage.proposal,
    DealStage.negotiation,
    DealStage.closed,
]


class DealService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.repo = DealRepository(session)
        self.contact_repo = ContactRepository(session)
        self.activity_repo = ActivityRepository(session)

    async def list_deals(
        self,
        organization_id: int,
        role: OrganizationRole,
        current_user_id: int,
        page: int,
        page_size: int,
        statuses: list[DealStatus] | None,
        min_amount: Decimal | None,
        max_amount: Decimal | None,
        stage: DealStage | None,
        owner_id: int | None,
        order_by: str | None,
        order: str | None,
    ) -> list[Deal]:
        owner_filter = owner_id
        if owner_id is not None and not can_manage_all(role):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN)
        if not can_manage_all(role):
            owner_filter = current_user_id
        return list(
            await self.repo.list(
                organization_id=organization_id,
                page=page,
                page_size=page_size,
                statuses=statuses,
                min_amount=min_amount,
                max_amount=max_amount,
                stage=stage,
                owner_id=owner_filter,
                order_by=order_by,
                order=order,
            )
        )

    async def _validate_contact_org(self, contact: Contact, organization_id: int) -> None:
        if contact.organization_id != organization_id:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST)

    async def create_deal(
        self,
        organization_id: int,
        contact_id: int,
        owner_id: int,
        title: str,
        amount: Decimal,
        currency: str,
    ) -> Deal:
        contact = await self.contact_repo.get_by_id(contact_id, organization_id)
        if not contact:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
        await self._validate_contact_org(contact, organization_id)
        deal = await self.repo.create(
            organization_id=organization_id,
            contact_id=contact_id,
            owner_id=owner_id,
            title=title,
            amount=amount,
            currency=currency,
        )
        await self.session.commit()
        await self.session.refresh(deal)
        return deal

    async def update_deal(
        self,
        organization_id: int,
        deal_id: int,
        role: OrganizationRole,
        current_user_id: int,
        status_value: DealStatus | None,
        stage_value: DealStage | None,
        title: str | None = None,
        amount: Decimal | None = None,
    ) -> Deal:
        deal = await self.repo.get_by_id(deal_id, organization_id)
        if not deal:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
        if not can_manage_all(role) and deal.owner_id != current_user_id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN)

        prev_status = deal.status
        prev_stage = deal.stage

        if title is not None:
            deal.title = title
        if amount is not None:
            deal.amount = amount
        if status_value is not None:
            if status_value == DealStatus.won and deal.amount <= 0:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST)
            deal.status = status_value
        if stage_value is not None:
            if stage_value != deal.stage:
                current_index = stage_order.index(deal.stage)
                new_index = stage_order.index(stage_value)
                if new_index < current_index and not is_owner_or_admin(role):
                    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST)
                deal.stage = stage_value

        await self.session.flush()

        if deal.status != prev_status:
            await self.activity_repo.add(
                deal_id=deal.id,
                author_id=current_user_id,
                type_=ActivityType.status_changed,
                payload={"from": prev_status.value, "to": deal.status.value},
            )
        if deal.stage != prev_stage:
            await self.activity_repo.add(
                deal_id=deal.id,
                author_id=current_user_id,
                type_=ActivityType.stage_changed,
                payload={"from": prev_stage.value, "to": deal.stage.value},
            )

        await self.session.commit()
        await self.session.refresh(deal)
        return deal


