from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(str(PROJECT_ROOT / ".env"), ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_MODE: Literal["demo", "production"] = "demo"
    APP_NAME: str = "Watts AI Copilot (Demo)"
    APP_VERSION: str = "1.0.0"
    API_V1_PREFIX: str = "/api/v1"

    JWT_SECRET_KEY: str = "CHANGE_ME_GENERATE_RANDOM_64_HEX_SECRET_BEFORE_RUN"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    DATABASE_URL: str = "postgresql+psycopg://watts_demo_app:watts_demo_pass@localhost:5432/watts_demo"
    DATABASE_RO_URL: str = "postgresql+psycopg://watts_demo_ro:watts_ro_demo_pass@localhost:5432/watts_demo"

    FORBIDDEN_PROD_PATTERNS: str = "watts-prod,prod-db,production.watts,internal.watts,watts_real,prod_watts"
    ALLOWED_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000"

    RATE_LIMIT_AUTH: str = "10/minute"
    RATE_LIMIT_AI: str = "30/minute"
    RATE_LIMIT_DEFAULT: str = "120/minute"

    LLM_PROVIDER: Literal["auto", "gemini", "ollama", "local_demo"] = "auto"
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.5-flash"
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama3.2"

    DEMO_SEED: int = 42
    ML_THRESHOLD: float = Field(default=0.50, ge=0.05, le=0.95)
    ML_MODEL_DIR: str = str(PROJECT_ROOT / "ai_engine" / "ml" / "artifacts")
    RAG_DOCS_DIR: str = str(PROJECT_ROOT / "demo" / "docs_rag")
    REPORTS_DIR: str = str(PROJECT_ROOT / "generated_reports")

    SQL_MAX_ROWS: int = Field(default=100, ge=1, le=500)
    SQL_TIMEOUT_SECONDS: int = Field(default=5, ge=1, le=30)
    RAG_TOP_K: int = Field(default=4, ge=1, le=10)
    RAG_SIMILARITY_THRESHOLD: float = Field(default=0.15, ge=0.0, le=1.0)

    DEMO_USER_EMAIL: str = "professeur@watts-demo.local"
    DEMO_USER_PASSWORD: str = "WattsDemo2026!"
    DEMO_ADMIN_EMAIL: str = "admin@watts-demo.local"
    DEMO_ADMIN_PASSWORD: str = "WattsAdmin2026!"

    @model_validator(mode="after")
    def _resolve_relative_project_paths(self) -> "Settings":
        for attr in ("ML_MODEL_DIR", "RAG_DOCS_DIR", "REPORTS_DIR"):
            raw = getattr(self, attr)
            p = Path(raw)
            if not p.is_absolute():
                setattr(self, attr, str((PROJECT_ROOT / p).resolve()))
        for db_attr in ("DATABASE_URL", "DATABASE_RO_URL"):
            raw_url = getattr(self, db_attr)
            if raw_url.startswith("sqlite:///./"):
                rest = raw_url[len("sqlite:///./") :]
                if "?" in rest:
                    rel_path, qs = rest.split("?", 1)
                    abs_path = (PROJECT_ROOT / rel_path).resolve().as_posix()
                    setattr(self, db_attr, f"sqlite:///{abs_path}?{qs}")
                else:
                    abs_path = (PROJECT_ROOT / rest).resolve().as_posix()
                    setattr(self, db_attr, f"sqlite:///{abs_path}")
        return self

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.ALLOWED_ORIGINS.split(",") if o.strip()]

    @property
    def forbidden_patterns_list(self) -> list[str]:
        return [p.strip().lower() for p in self.FORBIDDEN_PROD_PATTERNS.split(",") if p.strip()]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
