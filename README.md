# Tiers Payant

Outil de suivi des remboursements d'assurance pour les cliniques et cabinets
en Côte d'Ivoire : dossiers de prise en charge, bordereaux par payeur,
créances, relances et paiements.

> Nom de travail. Le projet pourra être renommé.

## Structure

```
apps/
  api/   FastAPI + SQLAlchemy 2 + Alembic (toute la logique métier)
  web/   Next.js (interface uniquement)
infra/
  postgres/init.sql   rôle applicatif tp_app (soumis à la RLS)
docker-compose.yml
.github/workflows/ci.yml
```

## Démarrage rapide

```bash
cp .env.example .env
docker compose up --build
```

- API : http://localhost:8000 (documentation : http://localhost:8000/docs)
- Web : http://localhost:3000

## Développement sans Docker

```bash
# Base de données
docker compose up db -d

# API
cd apps/api
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
alembic upgrade head
uvicorn app.main:app --reload
pytest

# Web
cd apps/web
npm install
npm run dev
```

## Principes

- **Montants en entiers (FCFA).** Jamais de nombres décimaux pour l'argent.
- **Logique métier dans l'API uniquement** (`app/domain/`), couverte par des tests.
- **Isolation des cliniques par Row-Level Security PostgreSQL.** Chaque
  transaction positionne `app.clinic_id` (voir `app/db/session.py`) ; sans lui,
  aucune ligne n'est visible. L'API se connecte avec le rôle `tp_app`, qui
  n'est pas superutilisateur. Les migrations utilisent le propriétaire des tables.
- **Retards et reste dû calculés, jamais stockés** (`app/domain/receivables.py`).
- **Données de santé minimales :** pas de diagnostic ni de dossier médical.

## Modèle de données (V1)

| Table | Rôle |
|---|---|
| `clinics`, `users` | Clinique et utilisateurs (accueil, facturier, gérant) |
| `payers`, `conventions` | Payeurs et leurs règles (taux, plafond, délai, pièces exigées) |
| `patients`, `coverages` | Patients et leurs couvertures (CMU, assurance, mutuelle) |
| `claims`, `claim_lines`, `documents` | Dossiers de prise en charge, actes, pièces |
| `batches` | Bordereaux mensuels par payeur |
| `payments`, `allocations` | Paiements reçus et leur affectation aux bordereaux |
| `disputes`, `reminders` | Litiges (rejets, abattements) et relances |
| `audit_logs` | Journal des actions |

### Statuts

- Dossier : `draft` → `to_fix` ⇄ `ready` → `batched` → `paid` / `partially_paid` / `disputed`
- Bordereau : `draft` → `sent` → `partially_paid` → `paid`
- Litige : `open` → `resent` / `accepted_loss` / `resolved`

## Prochaines étapes

1. Authentification (JWT en cookie httpOnly) et rôles
2. CRUD payeurs et conventions
3. Saisie des dossiers avec `compute_split` et `check_claim`
4. Génération des bordereaux (PDF avec WeasyPrint, Excel)
5. Import Excel des impayés existants
6. Tableau de bord des créances
