"""Mots de passe (Argon2) et jetons d'accès (JWT signé)."""

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import jwt
from pwdlib import PasswordHash

from app.core.config import settings
from app.models.enums import UserRole

_hasher = PasswordHash.recommended()  # Argon2id
# Sert à garder un temps de réponse constant quand l'email n'existe pas.
_DUMMY_HASH = _hasher.hash("mot-de-passe-factice")

ALGORITHM = "HS256"
MIN_PASSWORD_LENGTH = 10


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password: str, password_hash: str | None) -> bool:
    if password_hash is None:
        _hasher.verify(password, _DUMMY_HASH)
        return False
    return _hasher.verify(password, password_hash)


@dataclass(frozen=True)
class TokenData:
    user_id: uuid.UUID
    clinic_id: uuid.UUID
    role: UserRole


def create_access_token(data: TokenData) -> str:
    now = datetime.now(UTC)
    payload = {
        "sub": str(data.user_id),
        "cid": str(data.clinic_id),
        "role": data.role.value,
        "iat": now,
        "exp": now + timedelta(minutes=settings.jwt_expire_minutes),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=ALGORITHM)


def decode_access_token(token: str) -> TokenData | None:
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[ALGORITHM])
        return TokenData(
            user_id=uuid.UUID(payload["sub"]),
            clinic_id=uuid.UUID(payload["cid"]),
            role=UserRole(payload["role"]),
        )
    except (jwt.PyJWTError, KeyError, ValueError):
        return None
