"""Schémas Pydantic des payeurs et conventions."""

import uuid
from datetime import date

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.models.enums import DocumentType, PayerChannel, PayerType


class ConventionIn(BaseModel):
    coverage_rate: int = Field(ge=0, le=100, description="Taux de prise en charge en %")
    ceiling_per_claim: int | None = Field(
        default=None, gt=0, description="Plafond par dossier en FCFA"
    )
    payment_delay_days: int = Field(default=60, ge=0, le=365)
    required_documents: list[DocumentType] = Field(default_factory=list)
    batch_format: str | None = Field(default=None, max_length=50)
    valid_from: date
    valid_to: date | None = None

    @field_validator("required_documents")
    @classmethod
    def unique_documents(cls, value: list[DocumentType]) -> list[DocumentType]:
        return list(dict.fromkeys(value))  # sans doublons, ordre conservé


class ConventionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    coverage_rate: int
    ceiling_per_claim: int | None
    payment_delay_days: int
    required_documents: list[DocumentType]
    batch_format: str | None
    valid_from: date
    valid_to: date | None


class PayerIn(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    payer_type: PayerType
    channel: PayerChannel
    contact_email: EmailStr | None = None
    contact_phone: str | None = Field(default=None, max_length=30)
    # Convention de départ, facultative : on peut la saisir plus tard.
    convention: ConventionIn | None = None

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str) -> str:
        return " ".join(value.split())


class PayerUpdate(BaseModel):
    """Champs modifiables ; ceux qui sont absents ne changent pas."""

    name: str | None = Field(default=None, min_length=2, max_length=200)
    payer_type: PayerType | None = None
    channel: PayerChannel | None = None
    contact_email: EmailStr | None = None
    contact_phone: str | None = Field(default=None, max_length=30)
    is_active: bool | None = None


class PayerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    payer_type: PayerType
    channel: PayerChannel
    contact_email: str | None
    contact_phone: str | None
    is_active: bool
    current_convention: ConventionOut | None = None


class PayerDetailOut(PayerOut):
    conventions: list[ConventionOut] = Field(default_factory=list)
