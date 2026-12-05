from __future__ import annotations

import io
import time

import numpy as np
import soundfile as sf
from fastapi.testclient import TestClient


def test_non_destructive_edit_merge_and_export_all_formats(client: TestClient) -> None:
    app = client.app  # type: ignore[attr-defined]
    registry = app.state.model_registry
    adapter = registry.get_adapter("voxcpm-2")

    class _FakeAudioModel:
        class _TTSModel:
            sample_rate = 48000

        tts_model = _TTSModel()

        def generate(self, **_kwargs):
            t = np.linspace(0, 0.8, 38400, endpoint=False, dtype=np.float32)
            return 0.3 * np.sin(2 * np.pi * 220.0 * t)

    adapter._model = _FakeAudioModel()
    registry._states["voxcpm-2"].runtime_status = "loaded"
    registry._states["voxcpm-2"].active_device = "cpu"

    proj = client.post("/api/v1/projects", json={"title": "Studio Edit Project"}).json()

    # Generate 2 source assets
    source_ids: list[str] = []
    for _ in range(2):
        job_id = client.post(
            "/api/v1/generations",
            json={"model_slug": "voxcpm-2", "project_id": proj["id"], "text": "Tes audio."},
        ).json()["id"]
        for _ in range(40):
            poll = client.get(f"/api/v1/jobs/{job_id}").json()
            if poll["status"] == "completed":
                source_ids.append(poll["audio_asset_id"])
                break
            time.sleep(0.05)

    assert len(source_ids) == 2
    orig_meta = client.get(f"/api/v1/audio/{source_ids[0]}").json()

    # Non-destructive edit: trim + fade + silence + loudness normalize + export in WAV, FLAC, MP3
    for fmt in ("wav", "flac", "mp3"):
        edit_res = client.post(
            f"/api/v1/audio/{source_ids[0]}/edit",
            json={
                "output_format": fmt,
                "trim_start_ms": 100,
                "trim_end_ms": 600,
                "gain_db": 2.0,
                "fade_in_ms": 50,
                "fade_out_ms": 50,
                "leading_silence_ms": 100,
                "trailing_silence_ms": 100,
                "normalize_loudness": True,
            },
        )
        assert edit_res.status_code == 201, edit_res.text
        edited = edit_res.json()
        assert edited["id"] != source_ids[0]
        assert edited["audio_format"] == fmt
        assert edited["sample_rate"] == 48000
        assert 0.65 <= edited["duration_seconds"] <= 0.75

        dl = client.get(edited["file_url"])
        assert dl.status_code == 200
        info = sf.info(io.BytesIO(dl.content))
        assert info.samplerate == 48000

    # Verify original source asset was NOT mutated
    after_meta = client.get(f"/api/v1/audio/{source_ids[0]}").json()
    assert after_meta["duration_seconds"] == orig_meta["duration_seconds"]
    assert after_meta["size_bytes"] == orig_meta["size_bytes"]

    # Merge both source assets into FLAC
    merge_res = client.post(
        "/api/v1/audio/merge",
        json={
            "project_id": proj["id"],
            "asset_ids": source_ids,
            "pause_ms": 150,
            "output_format": "flac",
        },
    )
    assert merge_res.status_code == 201
    merged = merge_res.json()
    assert merged["audio_format"] == "flac"
    assert merged["duration_seconds"] >= 1.7

    # Reopen project: list all assets and verify source + edited + merged versions persist
    project_assets = client.get("/api/v1/audio", params={"project_id": proj["id"]}).json()
    assert len(project_assets) == 6
