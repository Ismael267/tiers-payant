"""Payeurs et conventions.

Lecture : tous les rôles (l'accueil doit voir les taux).
Écriture : gérant et facturier.
"""

import uuid
from datetime import date

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.api.deps import BillingContext, CurrentContext
from app.models import Convention, Payer
from app.schemas.payer import (
    ConventionIn,
    ConventionOut,
    PayerDetailOut,
    PayerIn,
    PayerOut,
    PayerUpdate,
)
from app.services.conventions import ConventionConflict, active_on, plan_new_period

router = APIRouter(prefix="/payers", tags=["payers"])

NAME_TAKEN = HTTPException(status.HTTP_409_CONFLICT, "Un payeur porte déjà ce nom")


def _get_payer(db: Session, payer_id: uuid.UUID) -> Payer:
    # La RLS garantit qu'un payeur d'une autre clinique est introuvable (404).
    payer = db.scalar(
        select(Payer).where(Payer.id == payer_id).options(selectinload(Payer.conventions))
    )
    if payer is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Payeur introuvable")
    return payer


def _to_out(payer: Payer, today: date, *, detail: bool = False) -> PayerOut:
    current = active_on(payer.conventions, today)
    data = PayerOut.model_validate(payer).model_dump()
    data["current_convention"] = ConventionOut.model_validate(current) if current else None
    if not detail:
        return PayerOut(**data)
    history = sorted(payer.conventions, key=lambda c: c.valid_from, reverse=True)
    return PayerDetailOut(**data, conventions=[ConventionOut.model_validate(c) for c in history])


def _add_convention(db: Session, payer: Payer, body: ConventionIn) -> Convention:
    try:
        closing = plan_new_period(payer.conventions, body.valid_from, body.valid_to)
    except ConventionConflict as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from None
    if closing is not None:
        payer.conventions[closing.index].valid_to = closing.valid_to

    convention = Convention(
        clinic_id=payer.clinic_id,
        coverage_rate=body.coverage_rate,
        ceiling_per_claim=body.ceiling_per_claim,
        payment_delay_days=body.payment_delay_days,
        required_documents=[d.value for d in body.required_documents],
        batch_format=body.batch_format,
        valid_from=body.valid_from,
        valid_to=body.valid_to,
    )
    payer.conventions.append(convention)
    db.flush()
    return convention


@router.get("", response_model=list[PayerOut])
def list_payers(ctx: CurrentContext, include_inactive: bool = False) -> list[PayerOut]:
    query = select(Payer).options(selectinload(Payer.conventions)).order_by(Payer.name)
    if not include_inactive:
        query = query.where(Payer.is_active.is_(True))
    today = date.today()
    return [_to_out(p, today) for p in ctx.db.scalars(query)]


@router.post("", response_model=PayerDetailOut, status_code=status.HTTP_201_CREATED)
def create_payer(body: PayerIn, ctx: BillingContext) -> PayerOut:
    payer = Payer(
        clinic_id=ctx.user.clinic_id,
        name=body.name,
        payer_type=body.payer_type,
        channel=body.channel,
        contact_email=body.contact_email,
        contact_phone=body.contact_phone,
        conventions=[],
    )
    ctx.db.add(payer)
    try:
        ctx.db.flush()
    except IntegrityError:
        raise NAME_TAKEN from None
    if body.convention is not None:
        _add_convention(ctx.db, payer, body.convention)
    return _to_out(payer, date.today(), detail=True)


@router.get("/{payer_id}", response_model=PayerDetailOut)
def get_payer(payer_id: uuid.UUID, ctx: CurrentContext) -> PayerOut:
    return _to_out(_get_payer(ctx.db, payer_id), date.today(), detail=True)


@router.patch("/{payer_id}", response_model=PayerDetailOut)
def update_payer(payer_id: uuid.UUID, body: PayerUpdate, ctx: BillingContext) -> PayerOut:
    payer = _get_payer(ctx.db, payer_id)
    changes = body.model_dump(exclude_unset=True)
    if "name" in changes and changes["name"] is not None:
        changes["name"] = " ".join(changes["name"].split())
    for field, value in changes.items():
        if field in {"name", "payer_type", "channel", "is_active"} and value is None:
            continue  # champs obligatoires : on ignore un null explicite
        setattr(payer, field, value)
    try:
        ctx.db.flush()
    except IntegrityError:
        raise NAME_TAKEN from None
    return _to_out(payer, date.today(), detail=True)


@router.post(
    "/{payer_id}/conventions",
    response_model=ConventionOut,
    status_code=status.HTTP_201_CREATED,
)
def add_convention(payer_id: uuid.UUID, body: ConventionIn, ctx: BillingContext) -> Convention:
    """Ajoute une nouvelle version de la convention. La précédente est close
    la veille de `valid_from`."""
    payer = _get_payer(ctx.db, payer_id)
    return _add_convention(ctx.db, payer, body)
