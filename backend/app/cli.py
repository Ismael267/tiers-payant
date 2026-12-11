"""Commandes d'administration.

Créer une clinique et son premier gérant :

    python -m app.cli create-clinic --name "Clinique Test" \
        --manager-name "Awa Koné" --email gerant@exemple.ci

Le mot de passe est demandé au clavier (non affiché). Cette commande utilise
la connexion des migrations (MIGRATIONS_DATABASE_URL), car une nouvelle
clinique n'existe pas encore pour la RLS.
"""

import argparse
import getpass
import sys

from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import MIN_PASSWORD_LENGTH, hash_password
from app.models import Clinic, User
from app.models.enums import UserRole


def create_clinic(args: argparse.Namespace) -> int:
    password = args.password or getpass.getpass("Mot de passe du gérant : ")
    if len(password) < MIN_PASSWORD_LENGTH:
        print(f"Le mot de passe doit faire au moins {MIN_PASSWORD_LENGTH} caractères.")
        return 1

    engine = create_engine(settings.migrations_database_url)
    try:
        with Session(engine) as db, db.begin():
            clinic = Clinic(name=args.name, commune=args.commune)
            db.add(clinic)
            db.flush()
            clinic_id = clinic.id
            db.add(
                User(
                    clinic_id=clinic.id,
                    full_name=args.manager_name,
                    email=args.email.lower(),
                    role=UserRole.MANAGER,
                    password_hash=hash_password(password),
                )
            )
    except IntegrityError:
        print("Erreur : cet email est déjà utilisé.")
        return 1
    print(f"Clinique créée : {args.name} ({clinic_id})")
    print(f"Gérant : {args.email.lower()}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m app.cli")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("create-clinic", help="Créer une clinique et son gérant")
    p.add_argument("--name", required=True, help="Nom de la clinique")
    p.add_argument("--commune", help="Commune (ex. Cocody)")
    p.add_argument("--manager-name", required=True, help="Nom complet du gérant")
    p.add_argument("--email", required=True, help="Email de connexion du gérant")
    p.add_argument("--password", help="Mot de passe (sinon demandé au clavier)")
    p.set_defaults(func=create_clinic)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
