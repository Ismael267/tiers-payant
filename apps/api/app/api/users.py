"""Gestion des utilisateurs de la clinique (réservée au gérant)."""

import uuid

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.api.deps import ManagerContext
from app.core.security import MIN_PASSWORD_LENGTH, hash_password
from app.models import User
from app.models.enums import UserRole

router = APIRouter(prefix="/users", tags=["users"])


class UserOut(BaseModel):
    id: uuid.UUID
    full_name: str
    email: str
    phone: str | None
    role: UserRole
    is_active: bool

    model_config = {"from_attributes": True}


class UserIn(BaseModel):
    full_name: str = Field(min_length=2, max_length=200)
    email: EmailStr
    phone: str | None = None
    role: UserRole
    password: str = Field(min_length=MIN_PASSWORD_LENGTH)


@router.get("", response_model=list[UserOut])
def list_users(ctx: ManagerContext) -> list[User]:
    return list(ctx.db.scalars(select(User).order_by(User.full_name)))


@router.post("", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def create_user(body: UserIn, ctx: ManagerContext) -> User:
    if body.role == UserRole.ADMIN and ctx.user.role != UserRole.ADMIN:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Seul un administrateur peut créer un administrateur")
    user = User(
        clinic_id=ctx.user.clinic_id,
        full_name=body.full_name,
        email=body.email.lower(),
        phone=body.phone,
        role=body.role,
        password_hash=hash_password(body.password),
    )
    ctx.db.add(user)
    try:
        ctx.db.flush()
    except IntegrityError:
        raise HTTPException(status.HTTP_409_CONFLICT, "Cet email est déjà utilisé") from None
    return user
