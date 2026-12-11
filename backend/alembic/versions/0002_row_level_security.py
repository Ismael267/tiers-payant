"""row level security: isolation des données par clinique

Chaque table métier n'est visible que si `app.clinic_id` (positionné par
l'API au début de chaque transaction) correspond à sa colonne clinic_id.
Sans `app.clinic_id`, aucune ligne n'est visible ni modifiable.

L'API doit se connecter avec un rôle NON superutilisateur (`tp_app`) :
les superutilisateurs ignorent la RLS.

Revision ID: 0002
Revises: 0001
"""
from collections.abc import Sequence

from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TENANT_TABLES = [
    "users",
    "payers",
    "conventions",
    "patients",
    "coverages",
    "batches",
    "claims",
    "claim_lines",
    "documents",
    "payments",
    "allocations",
    "disputes",
    "reminders",
    "audit_logs",
]

CURRENT_CLINIC = "NULLIF(current_setting('app.clinic_id', true), '')::uuid"
APP_ROLE = "tp_app"


def upgrade() -> None:
    for table in TENANT_TABLES:
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
        op.execute(
            f"CREATE POLICY tenant_isolation ON {table} "
            f"USING (clinic_id = {CURRENT_CLINIC}) "
            f"WITH CHECK (clinic_id = {CURRENT_CLINIC})"
        )

    # La table clinics : une clinique ne voit qu'elle-même. La création de
    # nouvelles cliniques passe par la connexion d'administration.
    op.execute("ALTER TABLE clinics ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE clinics FORCE ROW LEVEL SECURITY")
    op.execute(
        f"CREATE POLICY tenant_isolation ON clinics "
        f"USING (id = {CURRENT_CLINIC}) WITH CHECK (id = {CURRENT_CLINIC})"
    )

    # Droits du rôle applicatif, s'il existe (créé par infra/postgres/init.sql).
    op.execute(
        f"""
        DO $$
        BEGIN
          IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{APP_ROLE}') THEN
            GRANT USAGE ON SCHEMA public TO {APP_ROLE};
            GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO {APP_ROLE};
            REVOKE ALL ON alembic_version FROM {APP_ROLE};
          END IF;
        END $$;
        """
    )


def downgrade() -> None:
    for table in [*TENANT_TABLES, "clinics"]:
        op.execute(f"DROP POLICY IF EXISTS tenant_isolation ON {table}")
        op.execute(f"ALTER TABLE {table} NO FORCE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY")
