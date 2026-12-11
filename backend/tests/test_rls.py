"""Vérifie qu'une clinique ne voit jamais les données d'une autre.

Nécessite une base migrée (alembic upgrade head) et le rôle tp_app.
Ignoré si la base n'est pas joignable.
"""

import uuid
from datetime import date

import pytest
from sqlalchemy import create_engine, select, text
from sqlalchemy.exc import DBAPIError, OperationalError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import clinic_session
from app.models import Claim, Clinic, Coverage, Patient, Payer, PayerChannel, PayerType


@pytest.fixture(scope="module")
def two_clinics():
    try:
        admin = create_engine(settings.migrations_database_url)
        admin.connect().close()
    except OperationalError:
        pytest.skip("Base de données non disponible")

    a, b = uuid.uuid4(), uuid.uuid4()
    with Session(admin) as s, s.begin():
        s.add_all([Clinic(id=a, name="Clinique A"), Clinic(id=b, name="Clinique B")])
        s.flush()
        s.add_all(
            [
                Patient(clinic_id=a, full_name="Patient A", cmu_number="A1"),
                Patient(clinic_id=b, full_name="Patient B", cmu_number="B1"),
            ]
        )
    yield a, b
    with Session(admin) as s, s.begin():
        s.execute(text("DELETE FROM clinics WHERE id IN (:a, :b)"), {"a": a, "b": b})


def test_clinic_sees_only_its_patients(two_clinics):
    a, _ = two_clinics
    with clinic_session(a) as s:
        names = s.scalars(select(Patient.full_name)).all()
    assert names == ["Patient A"]


def test_clinic_sees_only_itself(two_clinics):
    _, b = two_clinics
    with clinic_session(b) as s:
        assert s.scalars(select(Clinic.name)).all() == ["Clinique B"]


def test_cannot_write_into_another_clinic(two_clinics):
    a, b = two_clinics
    with pytest.raises(DBAPIError):
        with clinic_session(a) as s:
            s.add(
                Payer(
                    clinic_id=b,
                    name="Intrus",
                    payer_type=PayerType.INSURER,
                    channel=PayerChannel.EMAIL,
                )
            )
            s.flush()


def test_no_clinic_set_means_no_rows(two_clinics):
    app_engine = create_engine(settings.database_url)
    with Session(app_engine) as s:
        assert s.scalars(select(Patient)).all() == []


def test_claim_parts_must_sum_to_total(two_clinics):
    """La base refuse un dossier dont part payeur + part patient != total."""
    a, _ = two_clinics
    with clinic_session(a) as s:
        payer = Payer(
            clinic_id=a, name="Assureur test", payer_type=PayerType.INSURER,
            channel=PayerChannel.SANTE_CONNECT,
        )
        s.add(payer)
        s.flush()
        patient_id = s.scalars(select(Patient.id)).one()
        coverage = Coverage(
            clinic_id=a, patient_id=patient_id, payer_id=payer.id, member_number="M1"
        )
        s.add(coverage)
        s.flush()
        ids = (payer.id, patient_id, coverage.id)

    with pytest.raises(DBAPIError):
        with clinic_session(a) as s:
            s.add(
                Claim(
                    clinic_id=a, payer_id=ids[0], patient_id=ids[1], coverage_id=ids[2],
                    service_date=date(2027, 1, 15),
                    total_amount=20_000, payer_amount=16_000, patient_amount=5_000,
                )
            )
            s.flush()
