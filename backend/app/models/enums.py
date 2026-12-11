from enum import StrEnum


class UserRole(StrEnum):
    RECEPTION = "reception"  # accueil / secrétariat
    BILLING = "billing"  # facturier / comptable
    MANAGER = "manager"  # gérant / directeur
    ADMIN = "admin"


class PayerType(StrEnum):
    INSURER = "insurer"  # compagnie d'assurance
    TPA = "tpa"  # gestionnaire de tiers payant
    MUTUAL = "mutual"  # mutuelle (ex. MUGEF-CI)
    CMU = "cmu"  # CNAM / CMU
    COMPANY = "company"  # entreprise auto-assurée
    OTHER = "other"


class PayerChannel(StrEnum):
    SANTE_CONNECT = "sante_connect"
    PORTAL = "portal"
    EMAIL = "email"
    PAPER = "paper"
    OTHER = "other"


class ClaimStatus(StrEnum):
    DRAFT = "draft"
    TO_FIX = "to_fix"
    READY = "ready"
    BATCHED = "batched"
    PAID = "paid"
    PARTIALLY_PAID = "partially_paid"
    DISPUTED = "disputed"


class BatchStatus(StrEnum):
    DRAFT = "draft"
    SENT = "sent"
    PARTIALLY_PAID = "partially_paid"
    PAID = "paid"


class BatchSource(StrEnum):
    APP = "app"
    IMPORT = "import"  # impayés importés depuis Excel


class DocumentType(StrEnum):
    CARD = "card"
    AUTHORIZATION = "authorization"  # bon de prise en charge
    PRESCRIPTION = "prescription"
    INVOICE = "invoice"
    OTHER = "other"


class PaymentMethod(StrEnum):
    TRANSFER = "transfer"
    CHEQUE = "cheque"
    MOBILE_MONEY = "mobile_money"
    CASH = "cash"
    OTHER = "other"


class DisputeType(StrEnum):
    REJECTION = "rejection"
    REDUCTION = "reduction"  # abattement
    MISSING_DOCUMENT = "missing_document"
    OTHER = "other"


class DisputeStatus(StrEnum):
    OPEN = "open"
    RESENT = "resent"
    ACCEPTED_LOSS = "accepted_loss"
    RESOLVED = "resolved"


class ReminderChannel(StrEnum):
    EMAIL = "email"
    WHATSAPP = "whatsapp"
    PHONE = "phone"
    LETTER = "letter"
    OTHER = "other"
