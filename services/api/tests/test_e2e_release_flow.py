from __future__ import annotations

import io
import time
from pathlib import Path

import numpy as np
import soundfile as sf
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app


def _make_wav(duration_sec: float = 2.0, sr: int = 16000) -> bytes:
    t = np.linspace(0, duration_sec, int(sr * duration_sec), endpoint=False, dtype=np.float32)
    wave = 0.25 * np.sin(2 * np.pi * 220.0 * t)
    buf = io.BytesIO()
    sf.write(buf, wave, sr, format="WAV", subtype="PCM_16")
    return buf.getvalue()


class _DeterministicReleaseModel:
    class _TTSModel:
        sample_rate = 48000

    tts_model = _TTSModel()

    def generate(self, text: str, **_kwargs) -> np.ndarray:
        t = np.linspace(0, 0.3, int(48000 * 0.3), endpoint=False, dtype=np.float32)
        return np.asarray(0.25 * np.sin(2 * np.pi * 260.0 * t), dtype=np.float32)


def _wait_for_jobs(client: TestClient, job_ids: list[str]) -> list[dict]:
    results: list[dict] = []
    for job_id in job_ids:
        final_job = None
        for _ in range(60):
            poll = client.get(f"/api/v1/jobs/{job_id}").json()
            if poll["status"] in ("completed", "failed"):
                final_job = poll
                break
            time.sleep(0.05)
        assert final_job is not None
        results.append(final_job)
    return results


def test_end_to_end_studio_workflow_and_restart_persistence(tmp_path: Path) -> None:
    data_dir = tmp_path / "OVE-Data"
    app = create_app(Settings(data_dir=str(data_dir)))

    with TestClient(app) as client:
        # 1. System health & status
        health = client.get("/health")
        assert health.status_code == 200
        assert health.json()["status"] == "ok"

        status = client.get("/api/v1/system/status")
        assert status.status_code == 200
        assert status.json()["database_connected"] is True
        assert status.json()["local_only"] is True
        assert "Phase 12" in status.json()["phase"]

        # 2. Voice analysis + cloning
        wav = _make_wav()
        analysis = client.post(
            "/api/v1/voices/analyze",
            files={"file": ("narator.wav", wav, "audio/wav")},
        )
        assert analysis.status_code == 200
        assert analysis.json()["duration_seconds"] >= 1.9

        voice = client.post(
            "/api/v1/voices",
            files={"file": ("narator.wav", wav, "audio/wav")},
            data={
                "name": "Narator Rilis",
                "language": "id-ID",
                "category": "Documentary",
                "consent_status": "authorized",
                "speaker_name": "Authorized Speaker",
            },
        )
        assert voice.status_code == 201
        voice_id = voice.json()["id"]

        # 3. Indonesian NLP & custom dictionary
        rule = client.post(
            "/api/v1/pronunciation",
            json={"pattern": "OVE", "replacement": "Overthinker Voice Engine", "language": "id-ID"},
        )
        assert rule.status_code == 201

        norm = client.post(
            "/api/v1/nlp/normalize",
            json={"text": "OVE mendukung Rp50.000 pada pukul 08.30 WIB.", "language": "id-ID"},
        )
        assert norm.status_code == 200
        assert "Overthinker Voice Engine" in norm.json()["normalized_text"]
        assert "lima puluh ribu rupiah" in norm.json()["normalized_text"]

        # 4. Voice direction plan validation
        direction = client.post(
            "/api/v1/direction/validate",
            json={
                "model_slug": "voxcpm-2",
                "settings": {"style": "documentary", "pace": 1.0, "pause_ms": 200},
            },
        )
        assert direction.status_code == 200

        # 5. Project + Long-Form Script + Merge + Multi-format Export
        project = client.post(
            "/api/v1/projects",
            json={"title": "Dokumenter Nusantara", "language": "id-ID"},
        )
        assert project.status_code == 201
        project_id = project.json()["id"]

        script = client.post(
            f"/api/v1/projects/{project_id}/scripts",
            json={
                "title": "Episode 1",
                "raw_text": (
                    "Selamat datang di Overthinker Voice Engine untuk produksi audio.\n\n"
                    "Ini adalah uji integrasi akhir untuk memastikan seluruh alur berjalan."
                ),
                "voice_profile_id": voice_id,
                "max_chars_per_segment": 60,
            },
        )
        assert script.status_code == 201
        script_id = script.json()["id"]
        assert len(script.json()["segments"]) >= 2

        # Attach deterministic model stub for synthesis
        registry = app.state.model_registry
        adapter = registry.get_adapter("voxcpm-2")
        adapter._model = _DeterministicReleaseModel()
        registry._states["voxcpm-2"].runtime_status = "loaded"
        registry._states["voxcpm-2"].active_device = "cpu"

        gen_all = client.post(f"/api/v1/scripts/{script_id}/generate")
        assert gen_all.status_code == 202
        jobs = gen_all.json()
        completed = _wait_for_jobs(client, [j["id"] for j in jobs])
        assert all(j["status"] == "completed" for j in completed)

        merged = client.post(f"/api/v1/scripts/{script_id}/merge", json={"pause_ms": 150})
        assert merged.status_code == 200
        merged_id = merged.json()["audio_asset_id"]

        exported_flac = client.post(
            f"/api/v1/audio/{merged_id}/edit",
            json={"output_format": "flac", "normalize_loudness": True},
        )
        assert exported_flac.status_code == 201
        assert exported_flac.json()["audio_format"] == "flac"
        exported_id = exported_flac.json()["id"]

        # 6. Audit logs
        logs = client.get("/api/v1/system/audit-logs?limit=20")
        assert logs.status_code == 200
        assert any(entry["action"] == "voice_profile.created" for entry in logs.json())

    # 7. Restart persistence verification
    restarted_app = create_app(Settings(data_dir=str(data_dir)))
    with TestClient(restarted_app) as client2:
        voices_after = client2.get("/api/v1/voices")
        assert voices_after.status_code == 200
        assert any(v["id"] == voice_id for v in voices_after.json())

        projects_after = client2.get("/api/v1/projects")
        assert projects_after.status_code == 200
        assert any(p["id"] == project_id for p in projects_after.json())

        audio_after = client2.get(f"/api/v1/audio/{exported_id}/file")
        assert audio_after.status_code == 200
