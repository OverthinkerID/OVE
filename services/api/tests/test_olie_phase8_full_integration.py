from __future__ import annotations

import time

import numpy as np
from fastapi.testclient import TestClient


def test_olie_phase8_full_stack_script_worker_and_integrated_studio(client: TestClient) -> None:
    proj = client.post(
        "/api/v1/projects",
        json={"title": "OLIE Phase 8 Full Integration", "language": "id-ID"},
    )
    assert proj.status_code == 201
    project_id = proj.json()["id"]

    raw_text = "Pada tahun 2026, tim riset mencatat kenaikan 15% di Jakarta."
    script_res = client.post(
        f"/api/v1/projects/{project_id}/scripts",
        json={"title": "Integrasi Penuh OLIE", "raw_text": raw_text},
    )
    assert script_res.status_code == 201
    script_data = script_res.json()
    assert script_data["raw_text"] == raw_text
    seg = script_data["segments"][0]
    assert seg["text"] == raw_text
    assert "dua ribu dua puluh enam" in seg["normalized_text"]
    assert "lima belas persen" in seg["normalized_text"]

    # Inspect OLIE directly
    insp = client.post(
        "/api/v1/olie/inspect",
        json={"text": raw_text, "language": "id-ID", "project_id": project_id},
    )
    assert insp.status_code == 200
    assert insp.json()["schema_version"] == "1.0"
    assert insp.json()["original_text"] == raw_text

    # Consistency check on script
    cons = client.post(f"/api/v1/olie/scripts/{script_data['id']}/consistency")
    assert cons.status_code == 200
    assert cons.json()["is_consistent"] is True

    # Load model & run TTS generation through InferenceManager -> OLIE pipeline
    app = client.app  # type: ignore[attr-defined]
    registry = app.state.model_registry
    adapter = registry.get_adapter("voxcpm-2")

    class _FakeModel:
        class _TTSModel:
            sample_rate = 48000

        tts_model = _TTSModel()

        def generate(self, **_kwargs):
            t = np.linspace(0, 0.4, 19200, endpoint=False, dtype=np.float32)
            return 0.2 * np.sin(2 * np.pi * 440.0 * t)

    adapter._model = _FakeModel()
    registry._states["voxcpm-2"].runtime_status = "loaded"
    registry._states["voxcpm-2"].active_device = "cpu"

    gen = client.post(
        "/api/v1/generations",
        json={
            "project_id": project_id,
            "model_slug": "voxcpm-2",
            "text": raw_text,
            "normalize_indonesian": True,
        },
    )
    assert gen.status_code == 202
    job_id = gen.json()["id"]

    final = None
    for _ in range(40):
        poll = client.get(f"/api/v1/jobs/{job_id}").json()
        if poll["status"] in ("completed", "failed"):
            final = poll
            break
        time.sleep(0.05)

    assert final is not None
    assert final["status"] == "completed"
    assert final["audio_asset_id"] is not None
