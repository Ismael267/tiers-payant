"""Payeurs et conventions via l'API. Nécessite une base migrée."""

import uuid
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import hash_password
from app.main import app
from app.models import Clinic, User
from app.models.enums import UserRole

PASSWORD = "motdepasse-solide"
TODAY = date.today()


@pytest.fixture(scope="module")
def accounts():
    try:
        admin = create_engine(settings.migrations_database_url)
        admin.connect().close()
    except OperationalError:
        pytest.skip("Base de données non disponible")

    tag = uuid.uuid4().hex[:8]
    a, b = uuid.uuid4(), uuid.uuid4()
    emails = {
        "billing_a": f"factu-a-{tag}@test.ci",
        "reception_a": f"accueil-a-{tag}@test.ci",
        "manager_b": f"gerant-b-{tag}@test.ci",
    }
    pw = hash_password(PASSWORD)
    with Session(admin) as s, s.begin():
        s.add_all([Clinic(id=a, name="Clinique A"), Clinic(id=b, name="Clinique B")])
        s.flush()
        s.add_all(
            [
                User(clinic_id=a, full_name="Facturier A", email=emails["billing_a"],
                     role=UserRole.BILLING, password_hash=pw),
                User(clinic_id=a, full_name="Accueil A", email=emails["reception_a"],
                     role=UserRole.RECEPTION, password_hash=pw),
                User(clinic_id=b, full_name="Gérant B", email=emails["manager_b"],
                     role=UserRole.MANAGER, password_hash=pw),
            ]
        )
    yield emails
    with Session(admin) as s, s.begin():
        s.execute(text("DELETE FROM clinics WHERE id IN (:a, :b)"), {"a": a, "b": b})


def login(email: str) -> TestClient:
    client = TestClient(app)
    assert client.post("/auth/login", json={"email": email, "password": PASSWORD}).is_success
    return client


def new_payer(client: TestClient, name: str | None = None, **convention) -> dict:
    body = {
        "name": name or f"Assureur {uuid.uuid4().hex[:6]}",
        "payer_type": "insurer",
        "channel": "sante_connect",
        "contact_email": "prestataires@assureur.ci",
    }
    if convention is not None:
        body["convention"] = {
            "coverage_rate": 80,
            "payment_delay_days": 45,
            "required_documents": ["authorization", "invoice"],
            "valid_from": (TODAY - timedelta(days=30)).isoformat(),
            **convention,
        }
    r = client.post("/payers", json=body)
    assert r.status_code == 201, r.text
    return r.json()


def test_create_payer_with_convention(accounts):
    payer = new_payer(login(accounts["billing_a"]))
    assert payer["current_convention"]["coverage_rate"] == 80
    assert payer["current_convention"]["required_documents"] == ["authorization", "invoice"]
    assert len(payer["conventions"]) == 1


def test_create_payer_without_convention(accounts):
    client = login(accounts["billing_a"])
    r = client.post(
        "/payers", json={"name": "Mutuelle sans convention", "payer_type": "mutual",
                         "channel": "paper"},
    )
    assert r.status_code == 201
    assert r.json()["current_convention"] is None


def test_name_is_normalized_and_unique(accounts):
    client = login(accounts["billing_a"])
    name = f"Assur {uuid.uuid4().hex[:6]}"
    new_payer(client, name=f"  {name}  ")
    r = client.post("/payers", json={"name": name, "payer_type": "insurer", "channel": "email"})
    assert r.status_code == 409


def test_reception_can_read_but_not_write(accounts):
    payer = new_payer(login(accounts["billing_a"]))
    reception = login(accounts["reception_a"])
    assert reception.get(f"/payers/{payer['id']}").status_code == 200
    r = reception.post("/payers", json={"name": "Interdit", "payer_type": "insurer",
                                        "channel": "email"})
    assert r.status_code == 403
    assert reception.patch(f"/payers/{payer['id']}", json={"is_active": False}).status_code == 403


def test_other_clinic_cannot_see_payer(accounts):
    payer = new_payer(login(accounts["billing_a"]))
    other = login(accounts["manager_b"])
    assert other.get(f"/payers/{payer['id']}").status_code == 404
    assert payer["id"] not in {p["id"] for p in other.get("/payers").json()}
    r = other.post(f"/payers/{payer['id']}/conventions",
                   json={"coverage_rate": 50, "valid_from": TODAY.isoformat()})
    assert r.status_code == 404


def test_new_convention_closes_previous(accounts):
    client = login(accounts["billing_a"])
    payer = new_payer(client)
    start = TODAY + timedelta(days=10)
    r = client.post(f"/payers/{payer['id']}/conventions",
                    json={"coverage_rate": 70, "valid_from": start.isoformat()})
    assert r.status_code == 201

    detail = client.get(f"/payers/{payer['id']}").json()
    newest, previous = detail["conventions"]
    assert newest["coverage_rate"] == 70
    assert previous["valid_to"] == (start - timedelta(days=1)).isoformat()
    # Aujourd'hui, c'est encore l'ancienne convention qui s'applique.
    assert detail["current_convention"]["coverage_rate"] == 80


def test_convention_cannot_rewrite_past(accounts):
    client = login(accounts["billing_a"])
    payer = new_payer(client)
    r = client.post(f"/payers/{payer['id']}/conventions",
                    json={"coverage_rate": 70,
                          "valid_from": (TODAY - timedelta(days=60)).isoformat()})
    assert r.status_code == 409


@pytest.mark.parametrize(
    "convention",
    [
        {"coverage_rate": 120},
        {"coverage_rate": 80, "ceiling_per_claim": 0},
        {"coverage_rate": 80, "required_documents": ["passeport"]},
    ],
)
def test_invalid_convention_rejected(accounts, convention):
    client = login(accounts["billing_a"])
    r = client.post("/payers", json={
        "name": f"Invalide {uuid.uuid4().hex[:6]}", "payer_type": "insurer", "channel": "email",
        "convention": {"valid_from": TODAY.isoformat(), **convention},
    })
    assert r.status_code == 422


def test_deactivate_hides_from_default_list(accounts):
    client = login(accounts["billing_a"])
    payer = new_payer(client)
    r = client.patch(f"/payers/{payer['id']}", json={"is_active": False})
    assert r.status_code == 200 and r.json()["is_active"] is False
    assert payer["id"] not in {p["id"] for p in client.get("/payers").json()}
    all_ids = {p["id"] for p in client.get("/payers?include_inactive=true").json()}
    assert payer["id"] in all_ids


def test_update_payer_fields(accounts):
    client = login(accounts["billing_a"])
    payer = new_payer(client)
    r = client.patch(f"/payers/{payer['id']}",
                     json={"channel": "portal", "contact_phone": "+225 07 00 00 00 00"})
    assert r.status_code == 200
    assert r.json()["channel"] == "portal"
    assert r.json()["contact_phone"] == "+225 07 00 00 00 00"
