"""Règles de calcul et de contrôle d'un dossier (sans IA, règles fixes).

Toutes les valeurs sont des entiers en FCFA.
"""

from dataclasses import dataclass, field
from datetime import date


@dataclass(frozen=True)
class LineInput:
    label: str
    quantity: int
    unit_price: int

    @property
    def amount(self) -> int:
        return self.quantity * self.unit_price


@dataclass(frozen=True)
class ConventionRules:
    coverage_rate: int  # en %
    ceiling_per_claim: int | None = None
    required_documents: frozenset[str] = field(default_factory=frozenset)
    valid_from: date | None = None
    valid_to: date | None = None


@dataclass(frozen=True)
class Split:
    total_amount: int
    payer_amount: int
    patient_amount: int


def compute_split(lines: list[LineInput], rules: ConventionRules) -> Split:
    """Part payeur = total x taux, arrondie à l'inférieur, plafonnée.

    L'arrondi à l'inférieur évite de facturer au payeur 1 FCFA de trop,
    ce qui provoque des rejets.
    """
    if not 0 <= rules.coverage_rate <= 100:
        raise ValueError("coverage_rate doit être entre 0 et 100")
    total = sum(line.amount for line in lines)
    payer = total * rules.coverage_rate // 100
    if rules.ceiling_per_claim is not None:
        payer = min(payer, rules.ceiling_per_claim)
    return Split(total_amount=total, payer_amount=payer, patient_amount=total - payer)


@dataclass(frozen=True)
class CheckError:
    code: str
    message: str


def check_claim(
    *,
    service_date: date,
    lines: list[LineInput],
    rules: ConventionRules,
    attached_documents: set[str],
    cmu_number: str | None,
    coverage_valid_until: date | None,
) -> list[CheckError]:
    """Contrôles avant envoi. Liste vide = dossier prêt."""
    errors: list[CheckError] = []

    if not lines:
        errors.append(CheckError("no_lines", "Aucun acte saisi."))
    for line in lines:
        if line.quantity <= 0 or line.unit_price < 0:
            errors.append(CheckError("invalid_line", f"Acte invalide : {line.label}"))

    if not cmu_number:
        # Obligatoire pour la prise en charge via ASACI Santé Connect depuis 2027.
        errors.append(CheckError("missing_cmu", "Numéro CMU manquant."))

    missing = sorted(rules.required_documents - attached_documents)
    for doc in missing:
        errors.append(CheckError("missing_document", f"Pièce manquante : {doc}"))

    if coverage_valid_until and service_date > coverage_valid_until:
        errors.append(
            CheckError("coverage_expired", "Couverture expirée à la date des soins.")
        )
    if rules.valid_from and service_date < rules.valid_from:
        errors.append(CheckError("convention_inactive", "Convention pas encore en vigueur."))
    if rules.valid_to and service_date > rules.valid_to:
        errors.append(CheckError("convention_inactive", "Convention expirée."))

    if rules.ceiling_per_claim is not None and lines:
        total = sum(line.amount for line in lines)
        if total * rules.coverage_rate // 100 > rules.ceiling_per_claim:
            errors.append(
                CheckError(
                    "ceiling_reached",
                    "Plafond atteint : la part patient a été augmentée.",
                )
            )
    return errors
