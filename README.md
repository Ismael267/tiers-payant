# Tiers Payant

Outil de suivi des remboursements d'assurance pour les cliniques et cabinets
en Côte d'Ivoire : dossiers de prise en charge, bordereaux par payeur,
créances, relances et paiements.

> Nom de travail. Le projet pourra être renommé.

## Structure

```
backend/             FastAPI + SQLAlchemy 2 + Alembic (toute la logique métier)
├── app/
│   ├── api/          routes par module (auth, users…) + dépendances
│   ├── core/         config, base de données, sécurité, CORS
│   ├── integrations/ services externes (WhatsApp, Santé Connect…)
│   ├── models/       modèles SQLAlchemy (un fichier par domaine)
│   ├── schemas/      schémas Pydantic (entrées / sorties)
│   ├── services/     règles métier pures (calculs, contrôles, créances)
│   ├── utils/        utilitaires (email, S3, CinetPay, PDF…)
│   ├── cli.py        commandes d'administration
│   └── main.py       point d'entrée
├── alembic/          migrations
├── tests/
├── docs/             documentation (onboarding développeur)
├── .env.example      modèle de configuration (copier en .env)
└── requirements.txt
apps/web/            Next.js (interface uniquement)
infra/postgres/      rôle applicatif tp_app (soumis à la RLS)
docker-compose.yml
```

Le guide détaillé pour démarrer est dans [`backend/docs/onboarding.md`](backend/docs/onboarding.md).

## Démarrage rapide

```bash
cp backend/.env.example backend/.env
docker compose up --build
```

- API : http://localhost:8000 (documentation : http://localhost:8000/docs)
- Web : http://localhost:3000

## Créer une clinique et se connecter

Une clinique et son premier gérant se créent en ligne de commande (le mot de
passe est demandé au clavier, 10 caractères minimum) :

```bash
# Avec Docker
docker compose exec api python -m app.cli create-clinic \
  --name "Clinique Démo" --commune Cocody \
  --manager-name "Awa Koné" --email gerant@exemple.ci

# Sans Docker (depuis backend/)
python -m app.cli create-clinic --name "Clinique Démo" \
  --manager-name "Awa Koné" --email gerant@exemple.ci
```

Connectez-vous ensuite sur http://localhost:3000. Le gérant peut créer les
comptes de son équipe avec `POST /users` (accueil, facturation, gérant).

### Comment marche l'authentification

- `POST /auth/login` vérifie le mot de passe (Argon2) et pose un cookie
  `access_token` (JWT, `HttpOnly`, `SameSite=Lax`, 8 h).
- Le navigateur appelle l'API via `/api/*` sur le domaine de l'interface
  (redirection Next.js) : pas de CORS, cookie « first-party ».
- Chaque route protégée utilise `CurrentContext` ou `ManagerContext`
  (`app/api/deps.py`) : la session SQL est automatiquement limitée à la
  clinique de l'utilisateur connecté.
- Avant la connexion, la clinique est inconnue : la recherche de l'utilisateur
  par email passe par la fonction SQL `auth_lookup_user` (migration 0003), seule
  exception à l'isolation.
- En production : définir `JWT_SECRET` (valeur longue et aléatoire) et
  `COOKIE_SECURE=true`.

## Développement sans Docker

```bash
# Base de données
docker compose up db -d

# API
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows : .venv\Scripts\activate
pip install -r requirements-dev.txt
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
- **Logique métier dans l'API uniquement** (`app/services/`), couverte par des tests.
- **Isolation des cliniques par Row-Level Security PostgreSQL.** Chaque
  transaction positionne `app.clinic_id` (voir `app/core/database.py`) ; sans lui,
  aucune ligne n'est visible. L'API se connecte avec le rôle `tp_app`, qui
  n'est pas superutilisateur. Les migrations utilisent le propriétaire des tables.
- **Retards et reste dû calculés, jamais stockés** (`app/services/receivables.py`).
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

1. ~~Authentification (JWT en cookie httpOnly) et rôles~~ ✅
2. ~~Payeurs et conventions (versionnées)~~ ✅
3. Saisie des dossiers avec `compute_split` et `check_claim`
4. Génération des bordereaux (PDF avec WeasyPrint, Excel)
5. Import Excel des impayés existants
6. Tableau de bord des créances
