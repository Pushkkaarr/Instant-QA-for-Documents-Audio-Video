from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


BACKEND_ROOT = Path(__file__).resolve().parents[2]
PROJECT_ROOT = BACKEND_ROOT.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "AI-Powered Document & Multimedia Q&A"
    api_prefix: str = "/api"
    database_url: str = "sqlite+aiosqlite:///./backend.db"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-1.5-flash"
    storage_dir: Path = Field(default_factory=lambda: BACKEND_ROOT / "storage")
    cors_origins: list[str] = Field(
        default_factory=lambda: [
            "http://localhost:4200",
            "http://127.0.0.1:4200",
            "http://localhost:3000",
            "*",
        ]
    )
    transcribe_model: str = "base"
    transcribe_device: str = "cpu"
    transcribe_compute_type: str = "int8"
    max_context_chunks: int = 5
    max_summary_chars: int = 8000

    @field_validator("storage_dir", mode="before")
    @classmethod
    def _resolve_storage_dir(cls, value: object) -> Path:
        path = Path(value) if value is not None else BACKEND_ROOT / "storage"
        return path if path.is_absolute() else BACKEND_ROOT / path


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
