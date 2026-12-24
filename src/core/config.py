from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Конфигурация приложения. Читается из переменных окружения с префиксом VK20_."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="VK20_",
        extra="ignore",
    )

    app_name: str = "VK 2.0 API"
    environment: str = "development"
    debug: bool = False

    database_url: str = "postgresql+psycopg://vk20:vk20@localhost:5432/vk20"
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:3000"])

    session_ttl_days: int = Field(default=30, ge=1, le=365)

    # Куда складывать загруженные фото профилей и откуда их раздавать (URL /media/...).
    media_dir: Path = Path(".data/media")
    # Демо-наполнение (пользователи, лента, чаты). Включается в start.bat / Docker Compose.
    seed_demo: bool = False


@lru_cache
def get_settings() -> Settings:
    return Settings()
