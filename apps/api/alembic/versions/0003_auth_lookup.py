"""auth lookup: recherche d'un utilisateur par email avant connexion

Avant la connexion, l'API ne connaît pas la clinique, donc la RLS lui
cache tous les utilisateurs. Cette fonction SECURITY DEFINER s'exécute avec
les droits du propriétaire des tables et ne renvoie que l'utilisateur
correspondant à un email précis : c'est la seule exception à l'isolation.

Le propriétaire des tables (rôle des migrations) doit être superutilisateur
ou avoir l'attribut BYPASSRLS, sinon la fonction ne trouve personne.

Revision ID: 0003
Revises: 0002
"""
from collections.abc import Sequence

from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

APP_ROLE = "tp_app"


def upgrade() -> None:
    op.execute(
        """
        CREATE FUNCTION auth_lookup_user(p_email text)
        RETURNS TABLE (
            id uuid,
            clinic_id uuid,
            full_name text,
            email text,
            password_hash text,
            role text,
            is_active boolean,
            clinic_name text
        )
        LANGUAGE sql
        STABLE
        SECURITY DEFINER
        SET search_path = public, pg_temp
        AS $$
            SELECT u.id, u.clinic_id, u.full_name::text, u.email::text,
                   u.password_hash::text, u.role::text, u.is_active, c.name::text
            FROM users u
            JOIN clinics c ON c.id = u.clinic_id
            WHERE lower(u.email) = lower(p_email)
            LIMIT 1
        $$;
        """
    )
    op.execute("REVOKE ALL ON FUNCTION auth_lookup_user(text) FROM PUBLIC")
    op.execute(
        f"""
        DO $$
        BEGIN
          IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{APP_ROLE}') THEN
            GRANT EXECUTE ON FUNCTION auth_lookup_user(text) TO {APP_ROLE};
          END IF;
        END $$;
        """
    )
    # Les emails sont comparés sans tenir compte de la casse.
    op.execute("CREATE UNIQUE INDEX uq_users_email_lower ON users (lower(email))")


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS uq_users_email_lower")
    op.execute("DROP FUNCTION IF EXISTS auth_lookup_user(text)")
