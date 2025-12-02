from datetime import datetime
from decimal import Decimal
from enum import Enum

from sqlalchemy import DateTime, Enum as PgEnum, ForeignKey, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..db.base import Base


class DealStatus(str, Enum):
    new = "new"
    in_progress = "in_progress"
    won = "won"
    lost = "lost"


class DealStage(str, Enum):
    qualification = "qualification"
    proposal = "proposal"
    negotiation = "negotiation"
    closed = "closed"


class Deal(Base):
    __tablename__ = "deals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    organization_id: Mapped[int] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    contact_id: Mapped[int] = mapped_column(
        ForeignKey("contacts.id", ondelete="RESTRICT"),
        nullable=False,
    )
    owner_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False, default=0)
    currency: Mapped[str] = mapped_column(String(8), nullable=False)
    status: Mapped[DealStatus] = mapped_column(
        PgEnum(DealStatus, name="deal_status"), nullable=False, default=DealStatus.new
    )
    stage: Mapped[DealStage] = mapped_column(
        PgEnum(DealStage, name="deal_stage"), nullable=False, default=DealStage.qualification
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    organization: Mapped["Organization"] = relationship("Organization", back_populates="deals")
    contact: Mapped["Contact"] = relationship("Contact", back_populates="deals")
    owner: Mapped["User | None"] = relationship("User", back_populates="owned_deals")
    tasks: Mapped[list["Task"]] = relationship("Task", back_populates="deal")
    activities: Mapped[list["Activity"]] = relationship("Activity", back_populates="deal")


