"""Regroupe les routes de tous les modules.

Pour ajouter un module : créer `app/api/<module>.py` avec un `router`,
puis l'inclure ici.
"""

from fastapi import APIRouter

from app.api import auth, payers, system, users

api_router = APIRouter()
api_router.include_router(system.router)
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(payers.router)
