from __future__ import annotations

import importlib.util
import time
from pathlib import Path

import numpy as np
from fastapi.testclient import TestClient

from adapters.voxcpm2 import VoxCPM2Adapter
from runtime.downloader import ModelDownloader


def test_voxcpm2_metadata_and_compatibility_warnings() -> None:
    adapter = VoxCPM2Adapter()
    meta = adapter.get_metadata()
    assert meta.license_name == "Apache-2.0"
    assert 48000 in meta.supported_sample_rates
    assert "id-ID" in meta.supported_languages

    compat = adapter.check_compatibility(device="cpu", total_ram_bytes=8 * 1024**3)
    if importlib.util.find_spec("torch") is not None:
        assert compat["compatible"] is True
        assert compat["recommended_device"] == "cpu"
        assert any("12 GB" in w for w in compat["warnings"])
        assert any("CPU fallback" in w for w in compat["warnings"])
    else:
        assert compat["compatible"] is False
        assert any("PyTorch is not installed" in w for w in compat["warnings"])


def test_model_downloader_verification_detects_missing_and_incomplete(tmp_path: Path) -> None:
    downloader = ModelDownloader(tmp_path / "models")
    missing = downloader.verify_installation("voxcpm-2")
    assert missing.valid is False

    model_dir = downloader.get_model_dir("voxcpm-2")
    model_dir.mkdir(parents=True, exist_ok=True)
    (model_dir / "config.json").write_text("{}", encoding="utf-8")
    incomplete = downloader.verify_installation("voxcpm-2")
    assert incomplete.valid is False

    (model_dir / "model.safetensors").write_bytes(b"weights-placeholder")
    complete = downloader.verify_installation("voxcpm-2")
    assert complete.valid is True
    assert complete.manifest_sha256 is not None


def test_missing_model_load_and_unloaded_generation_return_clear_errors(
    client: TestClient,
) -> None:
    load_res = client.post("/api/v1/engines/voxcpm-2/load", json={"device": "auto"})
    assert load_res.status_code == 409
    assert load_res.json()["error"]["code"] == "CONFLICT"

    gen_res = client.post(
        "/api/v1/generations",
        json={"model_slug": "voxcpm-2", "text": "Halo Indonesia"},
    )
    assert gen_res.status_code == 409
    assert "not loaded" in gen_res.json()["error"]["message"]


def test_generation_job_writes_real_wav_and_streams_audio(client: TestClient) -> None:
    app = client.app  # type: ignore[attr-defined]
    registry = app.state.model_registry
    adapter = registry.get_adapter("voxcpm-2")

    # Configure isolated test double on adapter to verify full worker + WAV + SQLite + HTTP stream
    class _FakeLoadedVoxCPM:
        class _TTSModel:
            sample_rate = 48000

        tts_model = _TTSModel()

        def generate(self, **_kwargs):
            t = np.linspace(0, 0.25, 12000, endpoint=False, dtype=np.float32)
            return 0.2 * np.sin(2 * np.pi * 440.0 * t)

    adapter._model = _FakeLoadedVoxCPM()
    registry._states["voxcpm-2"].runtime_status = "loaded"
    registry._states["voxcpm-2"].active_device = "cpu"

    gen_res = client.post(
        "/api/v1/generations",
        json={"model_slug": "voxcpm-2", "text": "Uji coba sintesis suara Indonesia."},
    )
    assert gen_res.status_code == 202
    job_id = gen_res.json()["id"]

    final_job = None
    for _ in range(30):
        poll = client.get(f"/api/v1/jobs/{job_id}")
        assert poll.status_code == 200
        final_job = poll.json()
        if final_job["status"] in ("completed", "failed"):
            break
        time.sleep(0.1)

    assert final_job is not None
    assert final_job["status"] == "completed"
    assert final_job["audio_asset_id"] is not None

    audio_id = final_job["audio_asset_id"]
    meta_res = client.get(f"/api/v1/audio/{audio_id}")
    assert meta_res.status_code == 200
    assert meta_res.json()["sample_rate"] == 48000

    file_res = client.get(f"/api/v1/audio/{audio_id}/file")
    assert file_res.status_code == 200
    assert file_res.content[:4] == b"RIFF"

    unload_res = client.post("/api/v1/engines/voxcpm-2/unload")
    assert unload_res.status_code == 200
    assert unload_res.json()["runtime_status"] == "unloaded"
