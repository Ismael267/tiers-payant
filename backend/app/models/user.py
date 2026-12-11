"""Utilisateurs de la clinique."""

from sqlalchemy import Boolean, Index, String, func
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base, TenantMixin, Timestamps, UUIDPk, str_enum
from .enums import UserRole


class User(UUIDPk, TenantMixin, Timestamps, Base):
    __tablename__ = "users"
    __table_args__ = (
        # Emails uniques sans tenir compte de la casse (créé par la migration 0003).
        Index("uq_users_email_lower", func.lower("email"), unique=True),
    )

    full_name: Mapped[str] = mapped_column(String(200))
    email: Mapped[str] = mapped_column(String(254), unique=True)
    phone: Mapped[str | None] = mapped_column(String(30))
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[UserRole] = mapped_column(str_enum(UserRole, "user_role"))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
