from __future__ import annotations

import time

import numpy as np
from fastapi.testclient import TestClient


def test_direction_capability_distinguishes_native_dsp_and_unsupported(client: TestClient) -> None:
    # Supported style on voxcpm-2
    ok_res = client.post(
        "/api/v1/direction/validate",
        json={
            "model_slug": "voxcpm-2",
            "settings": {
                "style": "documentary",
                "pace": 1.1,
                "intensity": 0.7,
                "pause_ms": 350,
                "emphasis": "strong",
            },
        },
    )
    assert ok_res.status_code == 200
    plan = ok_res.json()
    assert "style:documentary" in plan["native_applied"]
    assert any(p.startswith("time_stretch:") for p in plan["post_processing_applied"])
    assert any(p.startswith("trailing_pause:") for p in plan["post_processing_applied"])
    assert plan["unsupported_controls"] == []

    # Unsupported style ('whispering' on voxcpm-2) must be clearly reported
    unsup_res = client.post(
        "/api/v1/direction/validate",
        json={
            "model_slug": "voxcpm-2",
            "settings": {"style": "whispering", "pace": 1.0, "intensity": 0.5, "pause_ms": 0},
        },
    )
    assert unsup_res.status_code == 200
    unsup_plan = unsup_res.json()
    assert len(unsup_plan["unsupported_controls"]) == 1
    assert "whispering" in unsup_plan["unsupported_controls"][0]


def test_presets_seeded_and_custom_presets_persist(client: TestClient) -> None:
    initial = client.get("/api/v1/presets").json()
    assert len(initial) >= 5
    assert any(p["name"] == "Documentary Default" and p["is_system"] is True for p in initial)

    created = client.post(
        "/api/v1/presets",
        json={
            "name": "Podcast Santai",
            "style": "conversational",
            "parameters": {
                "style": "conversational",
                "pace": 1.05,
                "intensity": 0.6,
                "pause_ms": 200,
            },
        },
    )
    assert created.status_code == 201
    preset_id = created.json()["id"]

    listed = client.get("/api/v1/presets").json()
    assert any(p["id"] == preset_id and p["name"] == "Podcast Santai" for p in listed)

    del_res = client.delete(f"/api/v1/presets/{preset_id}")
    assert del_res.status_code == 204


def test_generation_with_direction_dsp_produces_playable_undistorted_wav(
    client: TestClient,
) -> None:
    app = client.app  # type: ignore[attr-defined]
    registry = app.state.model_registry
    adapter = registry.get_adapter("voxcpm-2")

    class _FakeDirectedModel:
        class _TTSModel:
            sample_rate = 48000

        tts_model = _TTSModel()

        def generate(self, **_kwargs):
            t = np.linspace(0, 0.5, 24000, endpoint=False, dtype=np.float32)
            return 0.85 * np.sin(2 * np.pi * 220.0 * t)

    adapter._model = _FakeDirectedModel()
    registry._states["voxcpm-2"].runtime_status = "loaded"
    registry._states["voxcpm-2"].active_device = "cpu"

    res = client.post(
        "/api/v1/generations",
        json={
            "model_slug": "voxcpm-2",
            "text": "Selamat datang di studio.",
            "direction_settings": {
                "style": "cinematic",
                "pace": 1.15,
                "intensity": 0.8,
                "pause_ms": 250,
                "emphasis": "strong",
            },
        },
    )
    assert res.status_code == 202
    job_id = res.json()["id"]

    final_job = None
    for _ in range(30):
        poll = client.get(f"/api/v1/jobs/{job_id}").json()
        if poll["status"] in ("completed", "failed"):
            final_job = poll
            break
        time.sleep(0.1)

    assert final_job is not None
    assert final_job["status"] == "completed"
    file_res = client.get(f"/api/v1/audio/{final_job['audio_asset_id']}/file")
    assert file_res.status_code == 200
    assert file_res.content[:4] == b"RIFF"

    # Verify peak limiter prevented clipping
    import io

    import soundfile as sf

    samples, sr = sf.read(io.BytesIO(file_res.content), dtype="float32")
    assert sr == 48000
    assert float(np.max(np.abs(samples))) <= 0.96
