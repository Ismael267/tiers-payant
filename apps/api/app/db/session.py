"""Sessions de base de données avec isolation par clinique.

Chaque requête ouvre une transaction et positionne `app.clinic_id` ;
les politiques RLS de PostgreSQL ne laissent alors voir que les lignes
de cette clinique. Sans `app.clinic_id`, aucune ligne n'est visible.
"""

import uuid
from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings

engine = create_engine(settings.database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


def set_clinic(session: Session, clinic_id: uuid.UUID) -> None:
    # `true` = valable pour la transaction en cours uniquement (SET LOCAL).
    session.execute(
        text("SELECT set_config('app.clinic_id', :cid, true)"), {"cid": str(clinic_id)}
    )


@contextmanager
def clinic_session(clinic_id: uuid.UUID) -> Iterator[Session]:
    with SessionLocal() as session, session.begin():
        set_clinic(session, clinic_id)
        yield session
