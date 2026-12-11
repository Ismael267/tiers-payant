"""Bordereaux et relances."""

import uuid
from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Date,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, TenantMixin, Timestamps, UUIDPk, fk, str_enum
from .enums import (
    BatchSource,
    BatchStatus,
    ReminderChannel,
)

if TYPE_CHECKING:
    from .claim import Claim
    from .payer import Payer
    from .payment import Allocation


class Batch(UUIDPk, TenantMixin, Timestamps, Base):
    """Bordereau : regroupement mensuel des dossiers envoyés à un payeur."""

    __tablename__ = "batches"
    __table_args__ = (
        UniqueConstraint("clinic_id", "reference", name="uq_batches_clinic_reference"),
        CheckConstraint("total_amount >= 0", name="total_positive"),
        CheckConstraint("period_month ~ '^[0-9]{4}-[0-9]{2}$'", name="period_format"),
    )

    payer_id: Mapped[uuid.UUID] = fk("payers.id")
    reference: Mapped[str] = mapped_column(String(80))
    period_month: Mapped[str] = mapped_column(String(7))  # "YYYY-MM"
    status: Mapped[BatchStatus] = mapped_column(
        str_enum(BatchStatus, "batch_status"), default=BatchStatus.DRAFT
    )
    source: Mapped[BatchSource] = mapped_column(
        str_enum(BatchSource, "batch_source"), default=BatchSource.APP
    )
    total_amount: Mapped[int] = mapped_column(BigInteger, default=0, server_default="0")
    sent_at: Mapped[date | None] = mapped_column(Date)
    due_date: Mapped[date | None] = mapped_column(Date)
    file_key: Mapped[str | None] = mapped_column(String(500))

    payer: Mapped["Payer"] = relationship()
    claims: Mapped[list["Claim"]] = relationship(back_populates="batch")
    allocations: Mapped[list["Allocation"]] = relationship(back_populates="batch")


class Reminder(UUIDPk, TenantMixin, Timestamps, Base):
    __tablename__ = "reminders"

    batch_id: Mapped[uuid.UUID] = fk("batches.id", ondelete="CASCADE")
    sent_by: Mapped[uuid.UUID | None] = fk("users.id", nullable=True, ondelete="SET NULL")
    sent_at: Mapped[date] = mapped_column(Date)
    channel: Mapped[ReminderChannel] = mapped_column(str_enum(ReminderChannel, "reminder_channel"))
    note: Mapped[str | None] = mapped_column(Text)
