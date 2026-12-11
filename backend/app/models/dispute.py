"""Litiges : rejets, abattements, pièces manquantes."""

import uuid
from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Date,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, TenantMixin, Timestamps, UUIDPk, fk, str_enum
from .enums import (
    DisputeStatus,
    DisputeType,
)

if TYPE_CHECKING:
    from .claim import Claim


class Dispute(UUIDPk, TenantMixin, Timestamps, Base):
    """Écart sur un dossier : rejet, abattement, pièce manquante."""

    __tablename__ = "disputes"
    __table_args__ = (CheckConstraint("amount >= 0", name="amount_positive"),)

    claim_id: Mapped[uuid.UUID] = fk("claims.id", ondelete="CASCADE")
    dispute_type: Mapped[DisputeType] = mapped_column(str_enum(DisputeType, "dispute_type"))
    amount: Mapped[int] = mapped_column(BigInteger)
    reason: Mapped[str | None] = mapped_column(Text)
    status: Mapped[DisputeStatus] = mapped_column(
        str_enum(DisputeStatus, "dispute_status"), default=DisputeStatus.OPEN
    )
    resolved_at: Mapped[date | None] = mapped_column(Date)

    claim: Mapped["Claim"] = relationship(back_populates="disputes")
