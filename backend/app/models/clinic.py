"""Clinique."""

from sqlalchemy import (
    String,
)
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base, Timestamps, UUIDPk


class Clinic(UUIDPk, Timestamps, Base):
    __tablename__ = "clinics"

    name: Mapped[str] = mapped_column(String(200))
    commune: Mapped[str | None] = mapped_column(String(100))
    phone: Mapped[str | None] = mapped_column(String(30))
    plan: Mapped[str] = mapped_column(String(30), default="pilot", server_default="pilot")
