from __future__ import annotations

from app.core.config import get_settings


def test_jdbc_postgres_url_is_normalized(monkeypatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "jdbc:postgresql://localhost:5432/pushkar")
    monkeypatch.setenv("GEMINI_API_KEY", "")
    get_settings.cache_clear()

    settings = get_settings()

    assert settings.database_url == "postgresql+asyncpg://localhost:5432/pushkar"

    get_settings.cache_clear()