import uuid

from fastapi import APIRouter, HTTPException, Response, status
from pydantic import BaseModel, EmailStr
from sqlalchemy import text

from app.api.deps import CurrentContext
from app.core.config import settings
from app.core.security import TokenData, create_access_token, verify_password
from app.db.session import SessionLocal
from app.models import Clinic
from app.models.enums import UserRole

router = APIRouter(prefix="/auth", tags=["auth"])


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


BAD_CREDENTIALS = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED, detail="Email ou mot de passe incorrect"
)


@router.post("/login", response_model=MeOut)
def login(body: LoginIn, response: Response) -> MeOut:
    # Avant la connexion on ne connaît pas la clinique : la recherche passe par
    # la fonction auth_lookup_user (migration 0003), seule exception à la RLS.
    with SessionLocal() as db:
        row = (
            db.execute(
                text("SELECT * FROM auth_lookup_user(:email)"), {"email": body.email}
            )
            .mappings()
            .first()
        )
        db.rollback()

    if not verify_password(body.password, row["password_hash"] if row else None):
        raise BAD_CREDENTIALS
    if not row["is_active"]:
        raise BAD_CREDENTIALS

    token = create_access_token(
        TokenData(user_id=row["id"], clinic_id=row["clinic_id"], role=UserRole(row["role"]))
    )
    response.set_cookie(
        settings.cookie_name,
        token,
        max_age=settings.jwt_expire_minutes * 60,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
        path="/",
    )
    return MeOut(
        id=row["id"],
        full_name=row["full_name"],
        email=row["email"],
        role=UserRole(row["role"]),
        clinic_id=row["clinic_id"],
        clinic_name=row["clinic_name"],
    )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(response: Response) -> None:
    response.delete_cookie(settings.cookie_name, path="/")


@router.get("/me", response_model=MeOut)
def me(ctx: CurrentContext) -> MeOut:
    clinic = ctx.db.get(Clinic, ctx.user.clinic_id)
    return MeOut(
        id=ctx.user.id,
        full_name=ctx.user.full_name,
        email=ctx.user.email,
        role=ctx.user.role,
        clinic_id=ctx.user.clinic_id,
        clinic_name=clinic.name if clinic else "",
    )
