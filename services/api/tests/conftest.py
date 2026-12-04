from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

REPO_ROOT = Path(__file__).resolve().parents[3]
API_ROOT = Path(__file__).resolve().parents[1]
for path in (str(REPO_ROOT), str(API_ROOT)):
    if path not in sys.path:
        sys.path.insert(0, path)

from app.core.config import Settings  # noqa: E402
from app.main import create_app  # noqa: E402


@pytest.fixture()
def temp_settings(tmp_path: Path) -> Settings:
    data_dir = tmp_path / "OVE-Data"
    db_path = data_dir / "database" / "ove.db"
    return Settings(
        env="test",
        data_dir=str(data_dir),
        database_url=f"sqlite:///{db_path}",
        log_level="WARNING",
    )


@pytest.fixture()
def client(temp_settings: Settings):
    app = create_app(temp_settings)
    with TestClient(app) as test_client:
        yield test_client
