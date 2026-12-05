from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


def _default_repo_root() -> Path:
    return Path(__file__).resolve().parents[4]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="OVE_",
        extra="ignore",
    )

    env: str = Field(default="development")
    app_name: str = Field(default="Overthinker Voice Engine")
    app_version: str = Field(default="0.1.4")
    log_level: str = Field(default="INFO")

    api_host: str = Field(default="127.0.0.1")
    api_port: int = Field(default=8765)
    cors_origins: str = Field(default="tauri://localhost")
    max_upload_bytes: int = Field(default=100 * 1024 * 1024, ge=1024)

    data_dir: str = Field(default="")
    database_url: str = Field(default="")

    local_only: bool = Field(default=True)
    cloud_endpoint: str = Field(default="")

    @property
    def resolved_data_dir(self) -> Path:
        if self.data_dir.strip():
            return Path(self.data_dir).expanduser().resolve()
        return (_default_repo_root() / "OVE-Data").resolve()

    @property
    def resolved_database_url(self) -> str:
        if self.database_url.strip():
            return self.database_url.strip()
        db_path = self.resolved_data_dir / "database" / "ove.db"
        return f"sqlite:///{db_path}"

    @property
    def cors_origin_list(self) -> list[str]:
        if self.cors_origins.strip() == "*":
            return ["*"]
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
