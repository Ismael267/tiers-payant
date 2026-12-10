from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Connexion de l'application : rôle NON superutilisateur, soumis à la RLS.
    database_url: str = "postgresql+psycopg://tp_app:tp_app@localhost:5432/tierspayant"
    # Connexion des migrations : propriétaire des tables.
    migrations_database_url: str = (
        "postgresql+psycopg://postgres:postgres@localhost:5432/tierspayant"
    )
    cors_origins: list[str] = ["http://localhost:3000"]
    environment: str = "development"


settings = Settings()
