from __future__ import annotations

import io
from pathlib import Path

import numpy as np
import soundfile as sf
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app


def _make_wav_bytes(duration_s: float = 2.0, sample_rate: int = 24000) -> bytes:
    t = np.linspace(0, duration_s, int(duration_s * sample_rate), endpoint=False, dtype=np.float32)
    wave = 0.25 * np.sin(2 * np.pi * 220.0 * t)
    buf = io.BytesIO()
    sf.write(buf, wave, sample_rate, format="WAV", subtype="PCM_16")
    return buf.getvalue()


def test_projects_and_voices_persist_across_app_restart(tmp_path: Path) -> None:
    data_dir = tmp_path / "OVE-Data"
    db_path = data_dir / "database" / "ove.db"
    settings = Settings(
        env="test",
        data_dir=str(data_dir),
        database_url=f"sqlite:///{db_path}",
        log_level="WARNING",
    )

    wav_bytes = _make_wav_bytes()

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
            files={"file": ("narator.wav", wav_bytes, "audio/wav")},
            data={
                "name": "Narator Utama",
                "language": "id-ID",
                "model_slug": "voxcpm-2",
                "speaker_name": "Budi",
                "consent_status": "authorized",
            },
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

        ref_res = client_two.get(f"/api/v1/voices/{voice_id}/reference")
        assert ref_res.status_code == 200
        assert ref_res.content[:4] == b"RIFF"

        rules = client_two.get("/api/v1/pronunciation").json()
        assert any(r["pattern"] == "DPR" and r["replacement"] == "de pe er" for r in rules)
