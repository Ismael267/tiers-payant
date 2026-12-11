# Onboarding développeur — backend

Ce guide permet de lancer le backend et de comprendre son organisation.

## 1. Lancer le projet

### Avec Docker (le plus simple)

Prérequis : Docker Desktop démarré. Depuis la racine du dépôt :

```bash
cp backend/.env.example backend/.env    # Windows : copy backend\.env.example backend\.env
docker compose up --build
```

Ordre de démarrage :

1. `db` : PostgreSQL 16. À la toute première création, `infra/postgres/init.sql`
   crée le rôle `tp_app`.
2. `api` : applique les migrations (`alembic upgrade head`) puis démarre FastAPI.
3. `web` : démarre Next.js.

Vérifications :

- http://localhost:8000/health renvoie `{"status":"ok"}`
- http://localhost:8000/docs affiche la documentation de l'API
- http://localhost:3000 affiche la page de connexion

> `init.sql` ne s'exécute qu'à la première création de la base. Pour repartir de
> zéro : `docker compose down -v` (efface les données).

### En développement (rechargement automatique)

```bash
docker compose up db -d                 # seulement PostgreSQL

cd backend
python -m venv .venv
source .venv/bin/activate               # Windows : .venv\Scripts\activate
pip install -r requirements-dev.txt
alembic upgrade head
uvicorn app.main:app --reload
```

Sans fichier `.env`, les valeurs par défaut de `app/core/config.py` pointent
vers `localhost`, ce qui suffit en local.

### Créer une clinique pour se connecter

```bash
python -m app.cli create-clinic --name "Clinique Démo" \
  --manager-name "Awa Koné" --email gerant@exemple.ci
# Avec Docker : docker compose exec api python -m app.cli create-clinic ...
```

## 2. Organisation du code

| Dossier | Contenu | Règle |
|---|---|---|
| `app/api/` | Routes HTTP, un fichier par module, regroupées dans `router.py` | Pas de calcul métier ici : appeler `services/` |
| `app/api/deps.py` | Utilisateur connecté, session isolée, rôles | Toute route protégée utilise `CurrentContext` ou `ManagerContext` |
| `app/core/` | Configuration, base de données, sécurité (JWT, mots de passe), CORS | Rien de spécifique à un module métier |
| `app/models/` | Modèles SQLAlchemy, un fichier par domaine | Toute table métier hérite de `TenantMixin` |
| `app/schemas/` | Schémas Pydantic, un fichier par module | `XxxIn` en entrée, `XxxOut` en sortie |
| `app/services/` | Règles métier pures (calculs, contrôles, créances) | Testées, sans base de données ni HTTP |
| `app/integrations/` | Services externes (WhatsApp, Santé Connect…) | Un fichier par service, remplaçable dans les tests |
| `app/utils/` | Utilitaires (email, S3, CinetPay, PDF…) | Fonctions génériques réutilisables |
| `alembic/versions/` | Migrations | Toujours relire une migration générée |
| `tests/` | Tests unitaires et d'intégration | Lancer `pytest` avant chaque push |

## 3. Trois mécanismes à connaître

**Deux connexions à la base.** `MIGRATIONS_DATABASE_URL` (propriétaire des tables)
sert uniquement aux migrations et au CLI. `DATABASE_URL` (rôle `tp_app`, non
superutilisateur) sert à l'API et reste toujours soumis à l'isolation.

**Isolation entre cliniques.** `clinic_session(clinic_id)` (`app/core/database.py`)
indique à PostgreSQL la clinique courante ; les politiques RLS (migration 0002)
filtrent alors toutes les requêtes. Sans clinique, aucune ligne n'est visible.

**Montants en entiers.** Les FCFA n'ont pas de centimes : tous les montants
sont des `int`, jamais des `float`.

## 4. Ajouter un module (exemple : payeurs)

1. Modèle : `app/models/payer.py` (existe déjà), exporté dans `app/models/__init__.py`.
2. Schémas : `app/schemas/payer.py` avec `PayerIn` et `PayerOut`.
3. Règles métier éventuelles : `app/services/…` + tests.
4. Routes : `app/api/payers.py` avec un `router`, puis l'ajouter dans `app/api/router.py`.
5. Tests : `tests/test_payers.py` (droits, isolation entre cliniques, cas d'erreur).

## 5. Modifier une table

```bash
# 1. Modifier le modèle dans app/models/
alembic revision --autogenerate -m "description courte"
# 2. Relire le fichier généré dans alembic/versions/
alembic upgrade head
```

Pour une **nouvelle table métier** : hériter de `TenantMixin` et ajouter sa
politique d'isolation dans la migration (voir `0002_row_level_security.py`).

## 6. Tests

```bash
pytest            # tout
pytest -k auth    # seulement les tests dont le nom contient "auth"
```

Les tests d'isolation et d'authentification ont besoin de la base lancée et
migrée ; sinon ils sont ignorés au lieu d'échouer.
