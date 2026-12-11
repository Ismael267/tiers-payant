"""Créances : reste dû et ancienneté. Calculés, jamais stockés."""

from datetime import date
from enum import StrEnum


class AgingBucket(StrEnum):
    NOT_DUE = "not_due"
    D0_30 = "0_30"
    D31_60 = "31_60"
    D61_90 = "61_90"
    D90_PLUS = "90_plus"


def remaining_due(total_amount: int, allocated: int, accepted_losses: int = 0) -> int:
    """Reste dû = total - paiements affectés - pertes acceptées (jamais négatif)."""
    return max(total_amount - allocated - accepted_losses, 0)


def aging_bucket(due_date: date | None, today: date) -> AgingBucket:
    """Ancienneté du retard par rapport à l'échéance."""
    if due_date is None or today <= due_date:
        return AgingBucket.NOT_DUE
    late = (today - due_date).days
    if late <= 30:
        return AgingBucket.D0_30
    if late <= 60:
        return AgingBucket.D31_60
    if late <= 90:
        return AgingBucket.D61_90
    return AgingBucket.D90_PLUS


def is_overdue(remaining: int, due_date: date | None, today: date) -> bool:
    return remaining > 0 and due_date is not None and today > due_date
