from __future__ import annotations

import importlib.util
import io
import sys
import time
from pathlib import Path

import httpx
import numpy as np
import pytest
import soundfile as sf
from fastapi.testclient import TestClient


def _sample_wav_bytes(duration_s: float = 3.2, freq: float = 220.0) -> bytes:
    n_total = int(48000 * duration_s)
    wave = np.zeros(n_total, dtype=np.float32)
    start = int(48000 * 0.35)
    end = int(48000 * (duration_s - 0.35))
    t = np.linspace(0, (end - start) / 48000.0, end - start, endpoint=False, dtype=np.float32)
    wave[start:end] = 0.25 * np.sin(2 * np.pi * freq * t)
    buf = io.BytesIO()
    sf.write(buf, wave, 48000, format="WAV", subtype="PCM_16")
    return buf.getvalue()


def test_quality_evaluation_engine_and_system_endpoint(client: TestClient, tmp_path: Path) -> None:
    repo_root = Path(__file__).resolve().parents[3]
    eval_path = repo_root / "engines" / "quality-evaluation" / "evaluator.py"
    spec = importlib.util.spec_from_file_location("ove_quality_evaluator_test", eval_path)
    assert spec is not None and spec.loader is not None
    evaluator = importlib.util.module_from_spec(spec)
    sys.modules["ove_quality_evaluator_test"] = evaluator
    spec.loader.exec_module(evaluator)

    ref_wav = tmp_path / "ref.wav"
    gen_wav = tmp_path / "gen.wav"
    ref_wav.write_bytes(_sample_wav_bytes(3.2, 210.0))
    gen_wav.write_bytes(_sample_wav_bytes(3.2, 212.0))

    direct = evaluator.evaluate_system_quality(
        audio_path=gen_wav,
        reference_path=ref_wav,
        include_nlp_eval=True,
        runtime_metrics={"local_only": True},
    )
    assert direct["overall_status"] == "pass"
    assert direct["audio_evaluation"]["sample_rate"] == 48000
    assert direct["audio_evaluation"]["speaker_identity"]["similarity_score"] >= 0.7
    assert direct["nlp_evaluation"]["total"] == 500
    assert direct["nlp_evaluation"]["pass_rate"] == 1.0

    # Create voice profile + synthesized asset via API, then evaluate via /system/evaluate-quality
    voice_res = client.post(
        "/api/v1/voices",
        files={"file": ("ref.wav", _sample_wav_bytes(3.2, 210.0), "audio/wav")},
        data={"name": "Eval Voice", "consent_status": "authorized"},
    )
    assert voice_res.status_code == 201
    voice_id = voice_res.json()["id"]

    app = client.app  # type: ignore[attr-defined]
    registry = app.state.model_registry
    adapter = registry.get_adapter("voxcpm-2")

    class _FakeModel:
        class _TTSModel:
            sample_rate = 48000

        tts_model = _TTSModel()

        def generate(self, **_kwargs):
            n_total = 48000 * 3
            arr = np.zeros(n_total, dtype=np.float32)
            t = np.linspace(0, 2.2, int(48000 * 2.2), endpoint=False, dtype=np.float32)
            arr[int(48000 * 0.4) : int(48000 * 2.6)] = 0.25 * np.sin(2 * np.pi * 212.0 * t)
            return arr

    adapter._model = _FakeModel()
    registry._states["voxcpm-2"].runtime_status = "loaded"
    registry._states["voxcpm-2"].active_device = "cpu"

    gen_res = client.post(
        "/api/v1/generations",
        json={
            "model_slug": "voxcpm-2",
            "text": "Evaluasi kualitas suara narasi Indonesia.",
            "voice_profile_id": voice_id,
            "execution_route": "local",
        },
    )
    assert gen_res.status_code == 202
    job_id = gen_res.json()["id"]

    asset_id = None
    for _ in range(40):
        poll = client.get(f"/api/v1/jobs/{job_id}").json()
        if poll["status"] == "completed":
            asset_id = poll["audio_asset_id"]
            break
        time.sleep(0.05)
    assert asset_id is not None

    eval_res = client.post(
        "/api/v1/system/evaluate-quality",
        json={
            "audio_asset_id": asset_id,
            "reference_voice_id": voice_id,
            "include_nlp_eval": True,
        },
    )
    assert eval_res.status_code == 200
    body = eval_res.json()
    assert body["overall_status"] == "pass"
    assert body["audio_evaluation"]["speaker_identity"]["verdict"] in (
        "high_similarity",
        "moderate_similarity",
    )
    assert body["nlp_evaluation"]["passed"] == 500
    assert body["runtime_metrics"]["completed_jobs"] >= 1


def test_hybrid_runtime_status_cloud_test_and_fallback(client: TestClient) -> None:
    app = client.app  # type: ignore[attr-defined]

    def _cloud_handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/health":
            assert request.headers.get("Authorization") == "Bearer secret-cloud-token"
            return httpx.Response(200, json={"status": "ok"})
        if request.url.path == "/api/v1/cloud/synthesize":
            return httpx.Response(503, json={"error": "GPU busy"})
        return httpx.Response(404)

    app.state.inference_manager.cloud_transport = httpx.MockTransport(_cloud_handler)

    cfg_res = client.put(
        "/api/v1/infrastructure/config",
        json={
            "local_only": False,
            "cloud_endpoint": "https://gpu-cluster.test",
            "cloud_auth_token": "secret-cloud-token",
            "allow_cloud_upload": False,
            "fallback_to_local": True,
            "max_retries": 0,
        },
    )
    assert cfg_res.status_code == 200

    test_res = client.post("/api/v1/infrastructure/cloud/test")
    assert test_res.status_code == 200
    assert test_res.json()["reachable"] is True
    assert test_res.json()["status_code"] == 200

    # Ensure local model is loaded so cloud 503 triggers local_fallback
    registry = app.state.model_registry
    adapter = registry.get_adapter("voxcpm-2")

    class _FallbackFakeModel:
        class _TTSModel:
            sample_rate = 48000

        tts_model = _TTSModel()

        def generate(self, **_kwargs):
            t = np.linspace(0, 0.5, 24000, endpoint=False, dtype=np.float32)
            return 0.2 * np.sin(2 * np.pi * 440.0 * t)

    adapter._model = _FallbackFakeModel()
    registry._states["voxcpm-2"].runtime_status = "loaded"
    registry._states["voxcpm-2"].active_device = "cpu"

    gen_res = client.post(
        "/api/v1/generations",
        json={
            "model_slug": "voxcpm-2",
            "text": "Uji fallback cloud ke lokal.",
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
    assert final_job["execution_route"] == "local_fallback"

    logs = client.get("/api/v1/system/audit-logs?limit=20").json()
    assert any(
        log["action"] == "inference.fallback_to_local" and log["resource_id"] == job_id
        for log in logs
    )

    rt = client.get("/api/v1/infrastructure/runtime-status")
    assert rt.status_code == 200
    rt_body = rt.json()
    assert rt_body["mode"] == "hybrid"
    assert rt_body["privacy_posture"] == "cloud_no_voice_upload"
    assert rt_body["job_route_counts"].get("local_fallback", 0) >= 1


def test_router_rejects_non_https_cloud_endpoint() -> None:
    from runtime.registry import ModelRegistry
    from scheduler.router import HybridConfig, select_execution_route

    registry = ModelRegistry(models_root=Path("/tmp"))
    cfg = HybridConfig(
        local_only=False,
        cloud_endpoint="http://insecure.example.com",
        allow_cloud_upload=False,
    )
    with pytest.raises(PermissionError, match="HTTPS"):
        select_execution_route(
            requested_route="cloud",
            model_slug="voxcpm-2",
            has_private_audio=False,
            config=cfg,
            registry=registry,
        )
