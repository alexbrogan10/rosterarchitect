"""Application configuration loaded from environment variables."""
import os

from pydantic_settings import BaseSettings, SettingsConfigDict

# backend/app/config.py -> repo root is two directories up.
_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
_DEFAULT_MODELS_DIR = os.path.join(_REPO_ROOT, "models")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = (
        "postgresql+psycopg2://postgres:rosteriq_dev@localhost:5432/rosteriq"
    )
    cors_origins: str = "http://localhost:5173,http://localhost:3000"
    current_season: int = 2026
    models_dir: str = _DEFAULT_MODELS_DIR
    app_env: str = "development"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()
