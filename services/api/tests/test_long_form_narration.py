from __future__ import annotations

import io
import time

import numpy as np
import soundfile as sf
from fastapi.testclient import TestClient


def _wait_for_jobs(client: TestClient, job_ids: list[str]) -> list[dict]:
    results: list[dict] = []
    for job_id in job_ids:
        final_job = None
        for _ in range(50):
            poll = client.get(f"/api/v1/jobs/{job_id}").json()
            if poll["status"] in ("completed", "failed"):
                final_job = poll
                break
            time.sleep(0.05)
        assert final_job is not None
        results.append(final_job)
    return results


def test_long_form_segmentation_single_regeneration_recovery_and_merge(
    client: TestClient,
) -> None:
    app = client.app  # type: ignore[attr-defined]
    registry = app.state.model_registry
    adapter = registry.get_adapter("voxcpm-2")

    fail_on_substring = {"value": "GAGAL_SIMULASI"}

    class _FakeLongFormModel:
        class _TTSModel:
            sample_rate = 48000

        tts_model = _TTSModel()

        def generate(self, text: str, **_kwargs):
            if fail_on_substring["value"] and fail_on_substring["value"] in text:
                raise RuntimeError("Simulated GPU OOM on segment")
            t = np.linspace(0, 0.2, 9600, endpoint=False, dtype=np.float32)
            return 0.25 * np.sin(2 * np.pi * 260.0 * t)

    adapter._model = _FakeLongFormModel()
    registry._states["voxcpm-2"].runtime_status = "loaded"
    registry._states["voxcpm-2"].active_device = "cpu"

    proj = client.post(
        "/api/v1/projects",
        json={"title": "Dokumenter Sejarah", "language": "id-ID"},
    ).json()

    script_res = client.post(
        f"/api/v1/projects/{proj['id']}/scripts",
        json={
            "title": "Bab 1",
            "raw_text": (
                "Kalimat pertama pada adegan satu. Kalimat kedua juga di adegan satu.\n\n"
                "GAGAL_SIMULASI pada adegan dua."
            ),
            "max_chars_per_segment": 60,
        },
    )
    assert script_res.status_code == 201
    script = script_res.json()
    assert len(script["segments"]) == 3
    seg0, seg1, seg2 = script["segments"]
    assert seg0["scene_index"] == 0 and seg0["segment_index"] == 0
    assert seg1["scene_index"] == 0 and seg1["segment_index"] == 1
    assert seg2["scene_index"] == 1 and seg2["segment_index"] == 0

    # Generate all pending segments (seg2 will fail due to simulated error)
    jobs = client.post(f"/api/v1/scripts/{script['id']}/generate").json()
    assert len(jobs) == 3
    completed_jobs = _wait_for_jobs(client, [j["id"] for j in jobs])
    assert completed_jobs[0]["status"] == "completed"
    assert completed_jobs[1]["status"] == "completed"
    assert completed_jobs[2]["status"] == "failed"

    script_after_gen = client.get(f"/api/v1/scripts/{script['id']}").json()
    orig_seg0_asset = script_after_gen["segments"][0]["audio_asset_id"]
    orig_seg1_asset = script_after_gen["segments"][1]["audio_asset_id"]
    assert orig_seg0_asset is not None
    assert orig_seg1_asset is not None
    assert script_after_gen["segments"][2]["status"] == "failed"

    # Edit ONLY seg1 and regenerate ONLY seg1 (seg0 must remain untouched)
    client.patch(
        f"/api/v1/segments/{seg1['id']}",
        json={"text": "Kalimat kedua yang sudah diperbaiki."},
    )
    regen_job = client.post(f"/api/v1/segments/{seg1['id']}/generate").json()
    _wait_for_jobs(client, [regen_job["id"]])

    script_after_regen = client.get(f"/api/v1/scripts/{script['id']}").json()
    assert script_after_regen["segments"][0]["audio_asset_id"] == orig_seg0_asset
    assert script_after_regen["segments"][1]["audio_asset_id"] != orig_seg1_asset
    new_seg1_asset = script_after_regen["segments"][1]["audio_asset_id"]

    # Recover failed seg2 (clear simulated failure; seg0 and seg1 must NOT re-render)
    fail_on_substring["value"] = ""
    recover_jobs = client.post(f"/api/v1/scripts/{script['id']}/recover").json()
    assert len(recover_jobs) == 1
    _wait_for_jobs(client, [recover_jobs[0]["id"]])

    script_recovered = client.get(f"/api/v1/scripts/{script['id']}").json()
    assert script_recovered["segments"][0]["audio_asset_id"] == orig_seg0_asset
    assert script_recovered["segments"][1]["audio_asset_id"] == new_seg1_asset
    assert script_recovered["segments"][2]["status"] == "completed"

    # Merge all 3 segments in order
    merge_res = client.post(
        f"/api/v1/scripts/{script['id']}/merge",
        json={"pause_ms": 100},
    )
    assert merge_res.status_code == 200
    merged = merge_res.json()
    assert merged["segment_count"] == 3
    assert merged["duration_seconds"] >= 0.75

    wav_res = client.get(merged["audio_url"])
    assert wav_res.status_code == 200
    samples, sr = sf.read(io.BytesIO(wav_res.content), dtype="float32")
    assert sr == 48000
    assert len(samples) > 30000
