from datetime import date, timedelta
from decimal import Decimal

import pytest
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.app.models import DealStage, DealStatus, OrganizationRole
from app.app.services.deals import DealService
from app.app.services.tasks import TaskService
from app.app.repositories.contacts import ContactRepository
from app.app.repositories.deals import DealRepository


@pytest.mark.asyncio
async def test_cannot_close_won_with_zero_amount(db: AsyncSession):
    service = DealService(db)
    contact_repo = ContactRepository(db)

    contact = await contact_repo.create(
        organization_id=1,
        owner_id=1,
        name="John",
        email=None,
        phone=None,
    )

    deal = await service.create_deal(
        organization_id=1,
        contact_id=contact.id,
        owner_id=1,
        title="Test",
        amount=Decimal("0"),
        currency="USD",
    )

    with pytest.raises(HTTPException):
        await service.update_deal(
            organization_id=1,
            deal_id=deal.id,
            role=OrganizationRole.owner,
            current_user_id=1,
            status_value=DealStatus.won,
            stage_value=None,
        )


@pytest.mark.asyncio
async def test_stage_cannot_move_back_for_member(db: AsyncSession):
    service = DealService(db)
    contact_repo = ContactRepository(db)

    contact = await contact_repo.create(
        organization_id=1,
        owner_id=1,
        name="John",
        email=None,
        phone=None,
    )

    deal = await service.create_deal(
        organization_id=1,
        contact_id=contact.id,
        owner_id=1,
        title="Test",
        amount=Decimal("10"),
        currency="USD",
    )

    await service.update_deal(
        organization_id=1,
        deal_id=deal.id,
        role=OrganizationRole.owner,
        current_user_id=1,
        status_value=None,
        stage_value=DealStage.proposal,
    )

    with pytest.raises(HTTPException):
        await service.update_deal(
            organization_id=1,
            deal_id=deal.id,
            role=OrganizationRole.member,
            current_user_id=1,
            status_value=None,
            stage_value=DealStage.qualification,
        )


@pytest.mark.asyncio
async def test_task_due_date_cannot_be_in_past(db: AsyncSession):
    service = TaskService(db)
    contact_repo = ContactRepository(db)
    deal_repo = DealRepository(db)

    contact = await contact_repo.create(
        organization_id=1,
        owner_id=1,
        name="John",
        email=None,
        phone=None,
    )

    deal = await deal_repo.create(
        organization_id=1,
        contact_id=contact.id,
        owner_id=1,
        title="Test",
        amount=Decimal("100"),
        currency="USD",
    )

    yesterday = date.today() - timedelta(days=1)

    with pytest.raises(HTTPException):
        await service.create_task(
            organization_id=1,
            role=OrganizationRole.owner,
            current_user_id=1,
            deal_id=deal.id,
            title="Call",
            description=None,
            due_date=yesterday,
        )


