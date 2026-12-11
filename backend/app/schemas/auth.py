"""Schémas Pydantic de l'authentification."""

import uuid

from pydantic import BaseModel, EmailStr

from app.models.enums import UserRole


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class MeOut(BaseModel):
    id: uuid.UUID
    full_name: str
    email: str
    role: UserRole
    clinic_id: uuid.UUID
    clinic_name: str
