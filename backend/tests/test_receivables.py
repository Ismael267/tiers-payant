from datetime import date

from app.services.receivables import AgingBucket, aging_bucket, is_overdue, remaining_due

TODAY = date(2027, 3, 1)


def test_remaining_due():
    assert remaining_due(1_000_000, 400_000) == 600_000
    assert remaining_due(1_000_000, 900_000, accepted_losses=100_000) == 0
    assert remaining_due(1_000_000, 1_200_000) == 0  # trop-perçu : jamais négatif


def test_aging_buckets():
    assert aging_bucket(None, TODAY) == AgingBucket.NOT_DUE
    assert aging_bucket(date(2027, 3, 1), TODAY) == AgingBucket.NOT_DUE
    assert aging_bucket(date(2027, 2, 20), TODAY) == AgingBucket.D0_30
    assert aging_bucket(date(2027, 1, 15), TODAY) == AgingBucket.D31_60
    assert aging_bucket(date(2026, 12, 15), TODAY) == AgingBucket.D61_90
    assert aging_bucket(date(2026, 10, 1), TODAY) == AgingBucket.D90_PLUS


def test_is_overdue():
    assert is_overdue(10, date(2027, 2, 1), TODAY)
    assert not is_overdue(0, date(2027, 2, 1), TODAY)
    assert not is_overdue(10, date(2027, 4, 1), TODAY)
