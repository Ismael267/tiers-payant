-- Exécuté une seule fois à la création du conteneur Postgres.
-- Rôle utilisé par l'API : pas superutilisateur, donc soumis à la RLS.
-- Changez le mot de passe en production.
CREATE ROLE tp_app LOGIN PASSWORD 'tp_app' NOSUPERUSER NOBYPASSRLS;
