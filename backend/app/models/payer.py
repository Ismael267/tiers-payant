"""Payeurs (assureurs, gestionnaires, mutuelles, CMU) et conventions."""

import uuid
from datetime import date

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, TenantMixin, Timestamps, UUIDPk, fk, str_enum
from .enums import (
    PayerChannel,
    PayerType,
)


class Payer(UUIDPk, TenantMixin, Timestamps, Base):
    __tablename__ = "payers"
    __table_args__ = (UniqueConstraint("clinic_id", "name", name="uq_payers_clinic_name"),)

    name: Mapped[str] = mapped_column(String(200))
    payer_type: Mapped[PayerType] = mapped_column(str_enum(PayerType, "payer_type"))
    channel: Mapped[PayerChannel] = mapped_column(str_enum(PayerChannel, "payer_channel"))
    contact_email: Mapped[str | None] = mapped_column(String(254))
    contact_phone: Mapped[str | None] = mapped_column(String(30))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")

    conventions: Mapped[list["Convention"]] = relationship(back_populates="payer")


class Convention(UUIDPk, TenantMixin, Timestamps, Base):
    """Règles d'un payeur pour la clinique, versionnées par dates de validité."""

    __tablename__ = "conventions"
    __table_args__ = (
        CheckConstraint("coverage_rate BETWEEN 0 AND 100", name="coverage_rate_range"),
        CheckConstraint("payment_delay_days >= 0", name="payment_delay_positive"),
        CheckConstraint(
            "ceiling_per_claim IS NULL OR ceiling_per_claim > 0", name="ceiling_positive"
        ),
        CheckConstraint("valid_to IS NULL OR valid_to >= valid_from", name="valid_period"),
    )

    payer_id: Mapped[uuid.UUID] = fk("payers.id", ondelete="CASCADE")
    coverage_rate: Mapped[int] = mapped_column(Integer)  # en %, ex. 80
    ceiling_per_claim: Mapped[int | None] = mapped_column(BigInteger)  # FCFA
    payment_delay_days: Mapped[int] = mapped_column(Integer, default=60, server_default="60")
    required_documents: Mapped[list[str]] = mapped_column(
        JSONB, default=list, server_default="[]"
    )  # liste de DocumentType
    batch_format: Mapped[str | None] = mapped_column(String(50))
    valid_from: Mapped[date] = mapped_column(Date)
    valid_to: Mapped[date | None] = mapped_column(Date)

    payer: Mapped["Payer"] = relationship(back_populates="conventions")
