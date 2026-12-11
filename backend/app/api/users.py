"""Gestion des utilisateurs de la clinique (réservée au gérant)."""

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.api.deps import ManagerContext
from app.core.security import hash_password
from app.models import User
from app.models.enums import UserRole
from app.schemas.user import UserIn, UserOut

router = APIRouter(prefix="/users", tags=["users"])


@router.get("", response_model=list[UserOut])
def list_users(ctx: ManagerContext) -> list[User]:
    return list(ctx.db.scalars(select(User).order_by(User.full_name)))


@router.post("", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def create_user(body: UserIn, ctx: ManagerContext) -> User:
    if body.role == UserRole.ADMIN and ctx.user.role != UserRole.ADMIN:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN, "Seul un administrateur peut créer un administrateur"
        )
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
