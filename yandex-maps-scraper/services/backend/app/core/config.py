from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = Field(default="Yandex Maps Scraper")
    app_env: str = Field(default="local")
    api_host: str = Field(default="0.0.0.0")
    api_port: int = Field(default=8000)
    frontend_port: int = Field(default=5173)
    sqlite_path: str = Field(default="./data/yandex_maps_scraper.db")
    log_level: str = Field(default="INFO")
    playwright_browser: str = Field(default="chromium")
    playwright_timeout_ms: int = Field(default=30000)
    ya_maps_base_url: str = Field(default="https://yandex.ru/maps/")

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def project_root(self) -> Path:
        return Path(__file__).resolve().parents[4]

    @property
    def database_url(self) -> str:
        db_path = (self.project_root / self.sqlite_path).resolve()
        db_path.parent.mkdir(parents=True, exist_ok=True)
        return f"sqlite:///{db_path.as_posix()}"

    @property
    def data_dir(self) -> Path:
        path = self.project_root / "data"
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def artifacts_dir(self) -> Path:
        path = self.data_dir / "artifacts"
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def exports_dir(self) -> Path:
        path = self.data_dir / "exports"
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def logs_dir(self) -> Path:
        path = self.data_dir / "logs"
        path.mkdir(parents=True, exist_ok=True)
        return path


@lru_cache
def get_settings() -> Settings:
    return Settings()

