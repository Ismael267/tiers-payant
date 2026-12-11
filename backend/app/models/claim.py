"""Dossiers de prise en charge, actes et pièces justificatives."""

import uuid
from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Date,
    Index,
    Integer,
    String,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, TenantMixin, Timestamps, UUIDPk, fk, str_enum
from .enums import (
    ClaimStatus,
    DocumentType,
)

if TYPE_CHECKING:
    from .batch import Batch
    from .dispute import Dispute


class Claim(UUIDPk, TenantMixin, Timestamps, Base):
    """Dossier de prise en charge : un patient, une couverture, un payeur."""

    __tablename__ = "claims"
    __table_args__ = (
        CheckConstraint("total_amount >= 0", name="total_positive"),
        CheckConstraint("payer_amount >= 0 AND patient_amount >= 0", name="parts_positive"),
        CheckConstraint("payer_amount + patient_amount = total_amount", name="parts_sum_to_total"),
        Index("ix_claims_clinic_status", "clinic_id", "status"),
    )

    patient_id: Mapped[uuid.UUID] = fk("patients.id")
    coverage_id: Mapped[uuid.UUID] = fk("coverages.id")
    payer_id: Mapped[uuid.UUID] = fk("payers.id")
    convention_id: Mapped[uuid.UUID | None] = fk("conventions.id", nullable=True)
    batch_id: Mapped[uuid.UUID | None] = fk("batches.id", nullable=True, ondelete="SET NULL")
    # Acte partagé CMU + complémentaire : deux dossiers liés.
    parent_claim_id: Mapped[uuid.UUID | None] = fk("claims.id", nullable=True)
    created_by: Mapped[uuid.UUID | None] = fk("users.id", nullable=True, ondelete="SET NULL")

    service_date: Mapped[date] = mapped_column(Date)
    authorization_number: Mapped[str | None] = mapped_column(String(80))
    status: Mapped[ClaimStatus] = mapped_column(
        str_enum(ClaimStatus, "claim_status"), default=ClaimStatus.DRAFT
    )
    # Montants figés au moment de la saisie (FCFA).
    total_amount: Mapped[int] = mapped_column(BigInteger, default=0, server_default="0")
    payer_amount: Mapped[int] = mapped_column(BigInteger, default=0, server_default="0")
    patient_amount: Mapped[int] = mapped_column(BigInteger, default=0, server_default="0")
    check_errors: Mapped[list[dict]] = mapped_column(JSONB, default=list, server_default="[]")

    batch: Mapped["Batch | None"] = relationship(back_populates="claims")
    lines: Mapped[list["ClaimLine"]] = relationship(
        back_populates="claim", cascade="all, delete-orphan"
    )
    documents: Mapped[list["Document"]] = relationship(back_populates="claim")
    disputes: Mapped[list["Dispute"]] = relationship(back_populates="claim")


class ClaimLine(UUIDPk, TenantMixin, Timestamps, Base):
    __tablename__ = "claim_lines"
    __table_args__ = (
        CheckConstraint("quantity > 0", name="quantity_positive"),
        CheckConstraint("unit_price >= 0", name="unit_price_positive"),
        CheckConstraint("amount = quantity * unit_price", name="amount_matches"),
        CheckConstraint("payer_amount >= 0 AND payer_amount <= amount", name="payer_amount_range"),
    )

    claim_id: Mapped[uuid.UUID] = fk("claims.id", ondelete="CASCADE")
    act_code: Mapped[str | None] = mapped_column(String(30))  # nomenclature NGAMBCI
    label: Mapped[str] = mapped_column(String(255))
    quantity: Mapped[int] = mapped_column(Integer, default=1)
    unit_price: Mapped[int] = mapped_column(BigInteger)
    amount: Mapped[int] = mapped_column(BigInteger)
    payer_amount: Mapped[int] = mapped_column(BigInteger, default=0, server_default="0")

    claim: Mapped["Claim"] = relationship(back_populates="lines")


class Document(UUIDPk, TenantMixin, Timestamps, Base):
    """Pièce justificative. Le fichier est en stockage S3 ; on garde la clé."""

    __tablename__ = "documents"
    __table_args__ = (
        CheckConstraint("claim_id IS NOT NULL OR coverage_id IS NOT NULL", name="has_owner"),
    )

    claim_id: Mapped[uuid.UUID | None] = fk("claims.id", nullable=True, ondelete="CASCADE")
    coverage_id: Mapped[uuid.UUID | None] = fk("coverages.id", nullable=True, ondelete="CASCADE")
    uploaded_by: Mapped[uuid.UUID | None] = fk("users.id", nullable=True, ondelete="SET NULL")
    doc_type: Mapped[DocumentType] = mapped_column(str_enum(DocumentType, "document_type"))
    storage_key: Mapped[str] = mapped_column(String(500))
    mime_type: Mapped[str | None] = mapped_column(String(100))
    size_bytes: Mapped[int | None] = mapped_column(BigInteger)

    claim: Mapped["Claim | None"] = relationship(back_populates="documents")
