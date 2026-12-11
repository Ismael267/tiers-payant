"""Configuration CORS.

L'interface passe par le proxy /api de Next.js (même domaine), donc le CORS
ne sert qu'aux appels directs (ex. outils de test, autre client).
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings


def setup_cors(app: FastAPI) -> None:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
