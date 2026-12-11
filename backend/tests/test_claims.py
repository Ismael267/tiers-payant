from datetime import date

import pytest

from app.services.claims import ConventionRules, LineInput, check_claim, compute_split


def test_split_simple():
    split = compute_split([LineInput("Consultation", 1, 20_000)], ConventionRules(80))
    assert (split.total_amount, split.payer_amount, split.patient_amount) == (
        20_000,
        16_000,
        4_000,
    )


def test_split_rounds_payer_part_down():
    split = compute_split([LineInput("Acte", 1, 10_001)], ConventionRules(80))
    assert split.payer_amount == 8_000  # 8 000,8 arrondi à l'inférieur
    assert split.payer_amount + split.patient_amount == split.total_amount


def test_split_ceiling():
    rules = ConventionRules(80, ceiling_per_claim=50_000)
    split = compute_split([LineInput("Hospitalisation", 2, 100_000)], rules)
    assert split.payer_amount == 50_000
    assert split.patient_amount == 150_000


def test_split_rejects_invalid_rate():
    with pytest.raises(ValueError):
        compute_split([], ConventionRules(120))


def _check(**overrides):
    params = dict(
        service_date=date(2027, 1, 15),
        lines=[LineInput("Consultation", 1, 20_000)],
        rules=ConventionRules(80, required_documents=frozenset({"authorization"})),
        attached_documents={"authorization"},
        cmu_number="CMU123",
        coverage_valid_until=date(2027, 12, 31),
    )
    params.update(overrides)
    return {e.code for e in check_claim(**params)}


def test_check_ready():
    assert _check() == set()


def test_check_missing_cmu_and_document():
    assert _check(cmu_number=None, attached_documents=set()) == {
        "missing_cmu",
        "missing_document",
    }


def test_check_expired_coverage():
    assert "coverage_expired" in _check(coverage_valid_until=date(2026, 12, 31))


def test_check_no_lines():
    assert "no_lines" in _check(lines=[])
