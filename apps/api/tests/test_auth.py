"""Connexion, rôles et isolation via l'API. Nécessite une base migrée."""

import uuid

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
        "manager_a": f"gerant-a-{tag}@test.ci",
        "reception_a": f"accueil-a-{tag}@test.ci",
        "manager_b": f"gerant-b-{tag}@test.ci",
        "inactive_a": f"inactif-a-{tag}@test.ci",
    }
    pw = hash_password(PASSWORD)
    with Session(admin) as s, s.begin():
        s.add_all([Clinic(id=a, name="Clinique A"), Clinic(id=b, name="Clinique B")])
        s.flush()
        s.add_all(
            [
                User(clinic_id=a, full_name="Gérant A", email=emails["manager_a"],
                     role=UserRole.MANAGER, password_hash=pw),
                User(clinic_id=a, full_name="Accueil A", email=emails["reception_a"],
                     role=UserRole.RECEPTION, password_hash=pw),
                User(clinic_id=b, full_name="Gérant B", email=emails["manager_b"],
                     role=UserRole.MANAGER, password_hash=pw),
                User(clinic_id=a, full_name="Ancien A", email=emails["inactive_a"],
                     role=UserRole.BILLING, password_hash=pw, is_active=False),
            ]
        )
    yield emails
    with Session(admin) as s, s.begin():
        s.execute(text("DELETE FROM clinics WHERE id IN (:a, :b)"), {"a": a, "b": b})


def login(email: str, password: str = PASSWORD) -> TestClient:
    client = TestClient(app)
    client.post("/auth/login", json={"email": email, "password": password})
    return client


def test_login_sets_cookie_and_me_works(accounts):
    client = TestClient(app)
    r = client.post(
        "/auth/login", json={"email": accounts["manager_a"].upper(), "password": PASSWORD}
    )
    assert r.status_code == 200
    assert r.json()["clinic_name"] == "Clinique A"
    assert settings.cookie_name in client.cookies
    me = client.get("/auth/me")
    assert me.status_code == 200
    assert me.json()["role"] == "manager"


def test_wrong_password(accounts):
    r = TestClient(app).post(
        "/auth/login", json={"email": accounts["manager_a"], "password": "mauvais-mdp"}
    )
    assert r.status_code == 401


def test_unknown_email(accounts):
    r = TestClient(app).post(
        "/auth/login", json={"email": "personne@test.ci", "password": PASSWORD}
    )
    assert r.status_code == 401


def test_inactive_user_cannot_login(accounts):
    r = TestClient(app).post(
        "/auth/login", json={"email": accounts["inactive_a"], "password": PASSWORD}
    )
    assert r.status_code == 401


def test_me_requires_auth():
    assert TestClient(app).get("/auth/me").status_code == 401


def test_forged_token_rejected():
    client = TestClient(app)
    client.cookies.set(settings.cookie_name, "faux.jeton.invalide")
    assert client.get("/auth/me").status_code == 401


def test_logout_clears_cookie(accounts):
    client = login(accounts["manager_a"])
    client.post("/auth/logout")
    assert client.get("/auth/me").status_code == 401


def test_reception_cannot_manage_users(accounts):
    client = login(accounts["reception_a"])
    assert client.get("/users").status_code == 403


def test_manager_sees_only_own_clinic_users(accounts):
    client = login(accounts["manager_a"])
    r = client.get("/users")
    assert r.status_code == 200
    emails = {u["email"] for u in r.json()}
    assert accounts["manager_a"] in emails
    assert accounts["manager_b"] not in emails


def test_manager_creates_user_in_own_clinic(accounts):
    client = login(accounts["manager_a"])
    new_email = f"facturier-{uuid.uuid4().hex[:8]}@test.ci"
    r = client.post(
        "/users",
        json={"full_name": "Facturier A", "email": new_email, "role": "billing",
              "password": PASSWORD},
    )
    assert r.status_code == 201
    # Le nouvel utilisateur peut se connecter et appartient à la clinique A.
    me = login(new_email).get("/auth/me").json()
    assert me["clinic_name"] == "Clinique A"
    # Le gérant de B ne le voit pas.
    others = {u["email"] for u in login(accounts["manager_b"]).get("/users").json()}
    assert new_email not in others


def test_duplicate_email_rejected(accounts):
    client = login(accounts["manager_a"])
    r = client.post(
        "/users",
        json={"full_name": "Doublon", "email": accounts["manager_b"], "role": "billing",
              "password": PASSWORD},
    )
    assert r.status_code == 409


def test_manager_cannot_create_admin(accounts):
    client = login(accounts["manager_a"])
    r = client.post(
        "/users",
        json={"full_name": "Pirate", "email": f"admin-{uuid.uuid4().hex[:6]}@test.ci",
              "role": "admin", "password": PASSWORD},
    )
    assert r.status_code == 403
