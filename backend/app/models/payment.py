"""Paiements reçus et affectations aux bordereaux."""

import uuid
from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Date,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, TenantMixin, Timestamps, UUIDPk, fk, str_enum
from .enums import (
    PaymentMethod,
)

if TYPE_CHECKING:
    from .batch import Batch


class Payment(UUIDPk, TenantMixin, Timestamps, Base):
    __tablename__ = "payments"
    __table_args__ = (CheckConstraint("amount > 0", name="amount_positive"),)

    payer_id: Mapped[uuid.UUID] = fk("payers.id")
    received_at: Mapped[date] = mapped_column(Date)
    amount: Mapped[int] = mapped_column(BigInteger)
    method: Mapped[PaymentMethod] = mapped_column(str_enum(PaymentMethod, "payment_method"))
    reference: Mapped[str | None] = mapped_column(String(120))
    note: Mapped[str | None] = mapped_column(Text)

    allocations: Mapped[list["Allocation"]] = relationship(
        back_populates="payment", cascade="all, delete-orphan"
    )


class Allocation(UUIDPk, TenantMixin, Timestamps, Base):
    """Part d'un paiement affectée à un bordereau (paiements partiels ou groupés)."""

    __tablename__ = "allocations"
    __table_args__ = (CheckConstraint("amount > 0", name="amount_positive"),)

    payment_id: Mapped[uuid.UUID] = fk("payments.id", ondelete="CASCADE")
    batch_id: Mapped[uuid.UUID] = fk("batches.id")
    amount: Mapped[int] = mapped_column(BigInteger)

    payment: Mapped["Payment"] = relationship(back_populates="allocations")
    batch: Mapped["Batch"] = relationship(back_populates="allocations")
