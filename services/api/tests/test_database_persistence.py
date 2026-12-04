from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app


def test_projects_and_voices_persist_across_app_restart(tmp_path: Path) -> None:
    data_dir = tmp_path / "OVE-Data"
    db_path = data_dir / "database" / "ove.db"
    settings = Settings(
        env="test",
        data_dir=str(data_dir),
        database_url=f"sqlite:///{db_path}",
        log_level="WARNING",
    )

    # First boot: create project, voice profile, and pronunciation rule
    app_one = create_app(settings)
    with TestClient(app_one) as client_one:
        project_res = client_one.post(
            "/api/v1/projects",
            json={"title": "Dokumenter Nusantara", "language": "id-ID"},
        )
        assert project_res.status_code == 201
        project_id = project_res.json()["id"]

        voice_res = client_one.post(
            "/api/v1/voices",
            json={"name": "Narator Utama", "language": "id-ID", "model_slug": "voxcpm-2"},
        )
        assert voice_res.status_code == 201
        voice_id = voice_res.json()["id"]

        rule_res = client_one.post(
            "/api/v1/pronunciation",
            json={"pattern": "DPR", "replacement": "de pe er", "rule_type": "acronym"},
        )
        assert rule_res.status_code == 201

    # Second boot (simulated restart): verify data survived in SQLite
    app_two = create_app(settings)
    with TestClient(app_two) as client_two:
        projects = client_two.get("/api/v1/projects").json()
        assert any(p["id"] == project_id and p["title"] == "Dokumenter Nusantara" for p in projects)

        voices = client_two.get("/api/v1/voices").json()
        assert any(v["id"] == voice_id and v["name"] == "Narator Utama" for v in voices)

        rules = client_two.get("/api/v1/pronunciation").json()
        assert any(r["pattern"] == "DPR" and r["replacement"] == "de pe er" for r in rules)
