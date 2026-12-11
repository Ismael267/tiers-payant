"""Modèles SQLAlchemy (schéma de la base).

Importer depuis `app.models` : tous les modèles doivent être chargés pour que
SQLAlchemy résolve les relations entre fichiers et qu'Alembic les voie.
"""

from .audit import AuditLog
from .base import Base
from .batch import Batch, Reminder
from .claim import Claim, ClaimLine, Document
from .clinic import Clinic
from .dispute import Dispute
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
from .patient import Coverage, Patient
from .payer import Convention, Payer
from .payment import Allocation, Payment
from .user import User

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

__all__ = [
    "TENANT_TABLES",
    "Allocation",
    "AuditLog",
    "Base",
    "Batch",
    "BatchSource",
    "BatchStatus",
    "Claim",
    "ClaimLine",
    "ClaimStatus",
    "Clinic",
    "Convention",
    "Coverage",
    "Dispute",
    "DisputeStatus",
    "DisputeType",
    "Document",
    "DocumentType",
    "Patient",
    "Payer",
    "PayerChannel",
    "PayerType",
    "Payment",
    "PaymentMethod",
    "Reminder",
    "ReminderChannel",
    "User",
    "UserRole",
]
