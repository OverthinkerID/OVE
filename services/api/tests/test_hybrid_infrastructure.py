from __future__ import annotations

import io
import time

import httpx
import numpy as np
import soundfile as sf
from fastapi.testclient import TestClient


def _sample_wav_bytes(duration_s: float = 0.25) -> bytes:
    t = np.linspace(0, duration_s, int(48000 * duration_s), endpoint=False, dtype=np.float32)
    wave = 0.2 * np.sin(2 * np.pi * 440.0 * t)
    buf = io.BytesIO()
    sf.write(buf, wave, 48000, format="WAV", subtype="PCM_16")
    return buf.getvalue()


def test_local_only_blocks_cloud_and_private_audio_requires_opt_in(client: TestClient) -> None:
    # 1. Default local-only mode rejects cloud execution
    res = client.post(
        "/api/v1/generations",
        json={"model_slug": "voxcpm-2", "text": "Halo.", "execution_route": "cloud"},
    )
    assert res.status_code == 403
    assert res.json()["error"]["code"] == "PRIVACY_POLICY_BLOCKED"

    # 2. Disable local-only and set cloud endpoint, but keep allow_cloud_upload=False
    cfg_res = client.put(
        "/api/v1/infrastructure/config",
        json={
            "local_only": False,
            "cloud_endpoint": "https://gpu.example.invalid",
            "allow_cloud_upload": False,
        },
    )
    assert cfg_res.status_code == 200
    assert cfg_res.json()["local_only"] is False

    # Create a voice profile with private reference audio
    voice_res = client.post(
        "/api/v1/voices",
        files={"file": ("private.wav", _sample_wav_bytes(2.0), "audio/wav")},
        data={"name": "Private Voice", "consent_status": "authorized"},
    )
    assert voice_res.status_code == 201
    voice_id = voice_res.json()["id"]

    # Attempting cloud route with private voice profile must be blocked!
    blocked = client.post(
        "/api/v1/generations",
        json={
            "model_slug": "voxcpm-2",
            "text": "Tes.",
            "voice_profile_id": voice_id,
            "execution_route": "cloud",
        },
    )
    assert blocked.status_code == 403
    assert blocked.json()["error"]["code"] == "PRIVACY_POLICY_BLOCKED"


def test_cloud_generation_via_test_endpoint_and_job_cancel_retry(client: TestClient) -> None:
    wav_payload = _sample_wav_bytes()

    def _handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/v1/cloud/synthesize":
            return httpx.Response(200, content=wav_payload, headers={"Content-Type": "audio/wav"})
        return httpx.Response(404)

    app = client.app  # type: ignore[attr-defined]
    app.state.inference_manager.cloud_transport = httpx.MockTransport(_handler)

    client.put(
        "/api/v1/infrastructure/config",
        json={
            "local_only": False,
            "cloud_endpoint": "https://cloud-gpu.test",
            "cloud_auth_token": "test-bearer-token",
            "allow_cloud_upload": False,
            "fallback_to_local": False,
        },
    )

    gen_res = client.post(
        "/api/v1/generations",
        json={
            "model_slug": "voxcpm-2",
            "text": "Uji coba cloud GPU.",
            "execution_route": "cloud",
        },
    )
    assert gen_res.status_code == 202
    job_id = gen_res.json()["id"]

    final_job = None
    for _ in range(40):
        poll = client.get(f"/api/v1/jobs/{job_id}").json()
        if poll["status"] in ("completed", "failed"):
            final_job = poll
            break
        time.sleep(0.05)

    assert final_job is not None
    assert final_job["status"] == "completed"
    assert final_job["execution_route"] == "cloud"
    assert final_job["audio_asset_id"] is not None

    # Test cancel & retry on a local job
    registry = app.state.model_registry
    adapter = registry.get_adapter("voxcpm-2")

    class _SlowFakeModel:
        class _TTSModel:
            sample_rate = 48000

        tts_model = _TTSModel()

        def generate(self, **_kwargs):
            time.sleep(0.2)
            t = np.linspace(0, 0.2, 9600, endpoint=False, dtype=np.float32)
            return 0.2 * np.sin(2 * np.pi * 440.0 * t)

    adapter._model = _SlowFakeModel()
    registry._states["voxcpm-2"].runtime_status = "loaded"
    registry._states["voxcpm-2"].active_device = "cpu"

    local_job_id = client.post(
        "/api/v1/generations",
        json={
            "model_slug": "voxcpm-2",
            "text": "Uji cancel dan retry.",
            "execution_route": "local",
        },
    ).json()["id"]

    cancel_res = client.post(f"/api/v1/jobs/{local_job_id}/cancel")
    assert cancel_res.status_code == 200
    assert cancel_res.json()["status"] == "cancelled"

    retry_res = client.post(f"/api/v1/jobs/{local_job_id}/retry")
    assert retry_res.status_code == 202
    assert retry_res.json()["status"] == "queued"

    retried = None
    for _ in range(40):
        poll = client.get(f"/api/v1/jobs/{local_job_id}").json()
        if poll["status"] in ("completed", "failed"):
            retried = poll
            break
        time.sleep(0.05)
    assert retried is not None
    assert retried["status"] == "completed"
