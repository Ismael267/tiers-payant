"""Dépendances FastAPI : utilisateur connecté, session isolée, rôles."""

from collections.abc import Callable, Iterator
from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import clinic_session
from app.core.security import TokenData, decode_access_token
from app.models import User
from app.models.enums import UserRole

UNAUTHORIZED = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED, detail="Non authentifié"
)


def _read_token(request: Request) -> str | None:
    token = request.cookies.get(settings.cookie_name)
    if token:
        return token
    header = request.headers.get("Authorization", "")
    if header.lower().startswith("bearer "):
        return header[7:]
    return None


def get_token_data(request: Request) -> TokenData:
    token = _read_token(request)
    data = decode_access_token(token) if token else None
    if data is None:
        raise UNAUTHORIZED
    return data


@dataclass
class Context:
    """Ce dont une route a besoin : la session (déjà limitée à la clinique)
    et l'utilisateur connecté."""

    db: Session
    user: User


def get_context(token: Annotated[TokenData, Depends(get_token_data)]) -> Iterator[Context]:
    with clinic_session(token.clinic_id) as db:
        user = db.get(User, token.user_id)
        if user is None or not user.is_active:
            raise UNAUTHORIZED
        yield Context(db=db, user=user)


CurrentContext = Annotated[Context, Depends(get_context)]


def require_roles(*roles: UserRole) -> Callable[[Context], Context]:
    """Exemple : `ctx: Annotated[Context, Depends(require_roles(UserRole.MANAGER))]`.
    L'administrateur a toujours accès."""
    allowed = {*roles, UserRole.ADMIN}

    def checker(ctx: CurrentContext) -> Context:
        if ctx.user.role not in allowed:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Accès refusé")
        return ctx

    return checker


ManagerContext = Annotated[Context, Depends(require_roles(UserRole.MANAGER))]
# Gérant ou facturier : paramétrage des payeurs, facturation.
BillingContext = Annotated[
    Context, Depends(require_roles(UserRole.MANAGER, UserRole.BILLING))
]
