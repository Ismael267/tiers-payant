"""Modèle de données V1 : suivi du tiers payant pour les cliniques."""

import uuid
from datetime import date, datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, TenantMixin, Timestamps, UUIDPk, str_enum
from .enums import (
    BatchSource,
    BatchStatus,
    ClaimStatus,
    DisputeStatus,
    DisputeType,
    DocumentType,
    PayerChannel,
    PayerType,
    PaymentMethod,
    ReminderChannel,
    UserRole,
)


def fk(target: str, *, nullable: bool = False, ondelete: str = "RESTRICT"):
    return mapped_column(
        UUID(as_uuid=True),
        ForeignKey(target, ondelete=ondelete),
        index=True,
        nullable=nullable,
    )


# --------------------------------------------------------------------------
# Clinique et utilisateurs
# --------------------------------------------------------------------------


class Clinic(UUIDPk, Timestamps, Base):
    __tablename__ = "clinics"

    name: Mapped[str] = mapped_column(String(200))
    commune: Mapped[str | None] = mapped_column(String(100))
    phone: Mapped[str | None] = mapped_column(String(30))
    plan: Mapped[str] = mapped_column(String(30), default="pilot", server_default="pilot")


class User(UUIDPk, TenantMixin, Timestamps, Base):
    __tablename__ = "users"

    full_name: Mapped[str] = mapped_column(String(200))
    email: Mapped[str] = mapped_column(String(254), unique=True)
    phone: Mapped[str | None] = mapped_column(String(30))
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[UserRole] = mapped_column(str_enum(UserRole, "user_role"))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")


# --------------------------------------------------------------------------
# Payeurs et conventions
# --------------------------------------------------------------------------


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

    payer: Mapped[Payer] = relationship(back_populates="conventions")


# --------------------------------------------------------------------------
# Patients et couvertures
# --------------------------------------------------------------------------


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

    patient: Mapped[Patient] = relationship(back_populates="coverages")
    payer: Mapped[Payer] = relationship()


# --------------------------------------------------------------------------
# Bordereaux, dossiers, actes, documents
# --------------------------------------------------------------------------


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

    payer: Mapped[Payer] = relationship()
    claims: Mapped[list["Claim"]] = relationship(back_populates="batch")
    allocations: Mapped[list["Allocation"]] = relationship(back_populates="batch")


class Claim(UUIDPk, TenantMixin, Timestamps, Base):
    """Dossier de prise en charge : un patient, une couverture, un payeur."""

    __tablename__ = "claims"
    __table_args__ = (
        CheckConstraint("total_amount >= 0", name="total_positive"),
        CheckConstraint(
            "payer_amount >= 0 AND patient_amount >= 0", name="parts_positive"
        ),
        CheckConstraint(
            "payer_amount + patient_amount = total_amount", name="parts_sum_to_total"
        ),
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

    batch: Mapped[Batch | None] = relationship(back_populates="claims")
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
        CheckConstraint(
            "payer_amount >= 0 AND payer_amount <= amount", name="payer_amount_range"
        ),
    )

    claim_id: Mapped[uuid.UUID] = fk("claims.id", ondelete="CASCADE")
    act_code: Mapped[str | None] = mapped_column(String(30))  # nomenclature NGAMBCI
    label: Mapped[str] = mapped_column(String(255))
    quantity: Mapped[int] = mapped_column(Integer, default=1)
    unit_price: Mapped[int] = mapped_column(BigInteger)
    amount: Mapped[int] = mapped_column(BigInteger)
    payer_amount: Mapped[int] = mapped_column(BigInteger, default=0, server_default="0")

    claim: Mapped[Claim] = relationship(back_populates="lines")


class Document(UUIDPk, TenantMixin, Timestamps, Base):
    """Pièce justificative. Le fichier est en stockage S3 ; on garde la clé."""

    __tablename__ = "documents"
    __table_args__ = (
        CheckConstraint(
            "claim_id IS NOT NULL OR coverage_id IS NOT NULL", name="has_owner"
        ),
    )

    claim_id: Mapped[uuid.UUID | None] = fk("claims.id", nullable=True, ondelete="CASCADE")
    coverage_id: Mapped[uuid.UUID | None] = fk(
        "coverages.id", nullable=True, ondelete="CASCADE"
    )
    uploaded_by: Mapped[uuid.UUID | None] = fk("users.id", nullable=True, ondelete="SET NULL")
    doc_type: Mapped[DocumentType] = mapped_column(str_enum(DocumentType, "document_type"))
    storage_key: Mapped[str] = mapped_column(String(500))
    mime_type: Mapped[str | None] = mapped_column(String(100))
    size_bytes: Mapped[int | None] = mapped_column(BigInteger)

    claim: Mapped[Claim | None] = relationship(back_populates="documents")


# --------------------------------------------------------------------------
# Paiements, affectations, litiges, relances
# --------------------------------------------------------------------------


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

    payment: Mapped[Payment] = relationship(back_populates="allocations")
    batch: Mapped[Batch] = relationship(back_populates="allocations")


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

    claim: Mapped[Claim] = relationship(back_populates="disputes")


class Reminder(UUIDPk, TenantMixin, Timestamps, Base):
    __tablename__ = "reminders"

    batch_id: Mapped[uuid.UUID] = fk("batches.id", ondelete="CASCADE")
    sent_by: Mapped[uuid.UUID | None] = fk("users.id", nullable=True, ondelete="SET NULL")
    sent_at: Mapped[date] = mapped_column(Date)
    channel: Mapped[ReminderChannel] = mapped_column(
        str_enum(ReminderChannel, "reminder_channel")
    )
    note: Mapped[str | None] = mapped_column(Text)


class AuditLog(UUIDPk, TenantMixin, Base):
    """Journal des actions (qui a fait quoi, quand)."""

    __tablename__ = "audit_logs"
    __table_args__ = (Index("ix_audit_logs_entity", "entity", "entity_id"),)

    user_id: Mapped[uuid.UUID | None] = fk("users.id", nullable=True, ondelete="SET NULL")
    entity: Mapped[str] = mapped_column(String(50))
    entity_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    action: Mapped[str] = mapped_column(String(30))
    changes: Mapped[dict] = mapped_column(JSONB, default=dict, server_default="{}")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


# Tables isolées par Row-Level Security (toutes sauf `clinics`, traitée à part).
TENANT_TABLES = [
    "users",
    "payers",
    "conventions",
    "patients",
    "coverages",
    "batches",
    "claims",
    "claim_lines",
    "documents",
    "payments",
    "allocations",
    "disputes",
    "reminders",
    "audit_logs",
]
