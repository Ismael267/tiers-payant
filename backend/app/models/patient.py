"""Patients et couvertures."""

import uuid
from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    Date,
    Index,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, TenantMixin, Timestamps, UUIDPk, fk

if TYPE_CHECKING:
    from .payer import Payer


class Patient(UUIDPk, TenantMixin, Timestamps, Base):
    __tablename__ = "patients"
    __table_args__ = (Index("ix_patients_clinic_cmu", "clinic_id", "cmu_number"),)

    full_name: Mapped[str] = mapped_column(String(200))
    cmu_number: Mapped[str | None] = mapped_column(String(50))
    phone: Mapped[str | None] = mapped_column(String(30))
    birth_date: Mapped[date | None] = mapped_column(Date)

    coverages: Mapped[list["Coverage"]] = relationship(back_populates="patient")


class Coverage(UUIDPk, TenantMixin, Timestamps, Base):
    """Une couverture = un patient chez un payeur (CMU, assurance, mutuelle...)."""

    __tablename__ = "coverages"

    patient_id: Mapped[uuid.UUID] = fk("patients.id", ondelete="CASCADE")
    payer_id: Mapped[uuid.UUID] = fk("payers.id")
    member_number: Mapped[str] = mapped_column(String(80))
    valid_until: Mapped[date | None] = mapped_column(Date)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")

    patient: Mapped["Patient"] = relationship(back_populates="coverages")
    payer: Mapped["Payer"] = relationship()
