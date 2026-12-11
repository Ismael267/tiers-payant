"""Versionnement des conventions d'un payeur.

Une convention s'applique du `valid_from` au `valid_to` inclus (`None` =
sans fin). Les périodes d'un même payeur ne se chevauchent jamais : une
nouvelle convention clôt automatiquement la précédente la veille de son
entrée en vigueur. Les anciennes conventions sont conservées pour que les
dossiers déjà saisis gardent leurs règles.
"""

from dataclasses import dataclass
from datetime import date, timedelta
from typing import Protocol


class Period(Protocol):
    valid_from: date
    valid_to: date | None


def is_active_on(period: Period, day: date) -> bool:
    return period.valid_from <= day and (period.valid_to is None or day <= period.valid_to)


def active_on[P: Period](periods: list[P], day: date) -> P | None:
    """Convention en vigueur à une date donnée (la plus récente si plusieurs)."""
    matching = [p for p in periods if is_active_on(p, day)]
    return max(matching, key=lambda p: p.valid_from, default=None)


class ConventionConflict(ValueError):
    """La nouvelle convention ne peut pas s'insérer dans l'historique."""


@dataclass(frozen=True)
class Closing:
    """Convention existante à clore à la date `valid_to`."""

    index: int
    valid_to: date


def plan_new_period(
    existing: list[Period], valid_from: date, valid_to: date | None
) -> Closing | None:
    """Vérifie qu'une nouvelle période peut être ajoutée après les existantes,
    et indique s'il faut clore la dernière.

    Règle : on n'ajoute une convention qu'après la plus récente (pas de
    réécriture du passé). Si la plus récente court encore à `valid_from`,
    elle est close la veille.
    """
    if valid_to is not None and valid_to < valid_from:
        raise ConventionConflict("La date de fin précède la date de début.")
    if not existing:
        return None

    latest_index, latest = max(enumerate(existing), key=lambda item: item[1].valid_from)
    if valid_from <= latest.valid_from:
        raise ConventionConflict(
            "La nouvelle convention doit commencer après le "
            f"{latest.valid_from.strftime('%d/%m/%Y')}, début de la convention la plus récente."
        )
    if latest.valid_to is None or latest.valid_to >= valid_from:
        return Closing(index=latest_index, valid_to=valid_from - timedelta(days=1))
    return None
