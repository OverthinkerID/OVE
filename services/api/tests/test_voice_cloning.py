from __future__ import annotations

import io
import time
from pathlib import Path

import numpy as np
import soundfile as sf
from fastapi.testclient import TestClient


def _encode_audio(
    fmt: str,
    duration_s: float = 2.5,
    sample_rate: int = 24000,
    amplitude: float = 0.3,
) -> bytes:
    t = np.linspace(0, duration_s, int(duration_s * sample_rate), endpoint=False, dtype=np.float32)
    # Add speech-like modulated tone + low noise floor
    wave = amplitude * np.sin(2 * np.pi * 240.0 * t) * (0.5 + 0.5 * np.sin(2 * np.pi * 3.0 * t))
    buf = io.BytesIO()
    sf.write(buf, wave, sample_rate, format=fmt)
    return buf.getvalue()


def test_analyze_valid_wav_flac_mp3_and_reject_invalid(client: TestClient) -> None:
    for ext, fmt in (("wav", "WAV"), ("flac", "FLAC"), ("mp3", "MP3")):
        payload = _encode_audio(fmt)
        res = client.post(
            "/api/v1/voices/analyze",
            files={"file": (f"sample.{ext}", payload, f"audio/{ext}")},
        )
        assert res.status_code == 200, res.text
        data = res.json()
        assert data["audio_format"] == ext
        assert data["sample_rate"] == 24000
        assert data["duration_seconds"] >= 2.4
        assert data["is_clipping"] is False

    # Reject unsupported extension
    bad_ext = client.post(
        "/api/v1/voices/analyze",
        files={"file": ("notes.txt", b"hello", "text/plain")},
    )
    assert bad_ext.status_code == 422
    assert bad_ext.json()["error"]["code"] == "INVALID_AUDIO"

    # Reject corrupt WAV bytes
    corrupt = client.post(
        "/api/v1/voices/analyze",
        files={"file": ("broken.wav", b"not-a-wav-file", "audio/wav")},
    )
    assert corrupt.status_code == 422
    assert corrupt.json()["error"]["code"] == "INVALID_AUDIO"

    # Reject too-short audio (< 1.5s)
    short_wav = _encode_audio("WAV", duration_s=0.5)
    too_short = client.post(
        "/api/v1/voices/analyze",
        files={"file": ("short.wav", short_wav, "audio/wav")},
    )
    assert too_short.status_code == 422
    assert too_short.json()["error"]["code"] == "INVALID_AUDIO"


def test_voice_cloning_lifecycle_preview_and_clean_deletion(client: TestClient) -> None:
    wav_bytes = _encode_audio("WAV", duration_s=3.0)

    # Unauthorized consent must be rejected
    denied = client.post(
        "/api/v1/voices",
        files={"file": ("ref.wav", wav_bytes, "audio/wav")},
        data={"name": "Unauthorized Voice", "consent_status": "unauthorized"},
    )
    assert denied.status_code == 403
    assert denied.json()["error"]["code"] == "CONSENT_REQUIRED"

    # Create authorized voice profile with transcript
    created = client.post(
        "/api/v1/voices",
        files={"file": ("ref.wav", wav_bytes, "audio/wav")},
        data={
            "name": "Suara Dokumenter",
            "category": "Documentary",
            "language": "id-ID",
            "model_slug": "voxcpm-2",
            "speaker_name": "Andi",
            "consent_status": "authorized",
            "transcript": "Selamat malam pemirsa.",
        },
    )
    assert created.status_code == 201, created.text
    profile = created.json()
    voice_id = profile["id"]
    assert profile["consent"]["consent_status"] == "authorized"
    assert len(profile["references"]) == 1
    assert profile["references"][0]["sample_rate"] == 16000

    # Verify files exist on disk in OVE-Data/voices/<voice_id>/
    storage_root = Path(client.app.state.storage_paths.voices)  # type: ignore[attr-defined]
    voice_dir = storage_root / voice_id
    assert (voice_dir / "reference.wav").exists()
    assert (voice_dir / "metadata.json").exists()

    # Load test double on VoxCPM2Adapter and verify preview conditioning uses reference + transcript
    captured_calls: list[dict] = []

    class _FakeCloningModel:
        class _TTSModel:
            sample_rate = 48000

        tts_model = _TTSModel()

        def generate(self, **kwargs):
            captured_calls.append(kwargs)
            t = np.linspace(0, 0.25, 12000, endpoint=False, dtype=np.float32)
            return 0.2 * np.sin(2 * np.pi * 330.0 * t)

    registry = client.app.state.model_registry  # type: ignore[attr-defined]
    adapter = registry.get_adapter("voxcpm-2")
    adapter._model = _FakeCloningModel()
    registry._states["voxcpm-2"].runtime_status = "loaded"
    registry._states["voxcpm-2"].active_device = "cpu"

    preview_res = client.post(
        f"/api/v1/voices/{voice_id}/preview",
        json={"text": "Ini adalah tes suara hasil kloning."},
    )
    assert preview_res.status_code == 202
    job_id = preview_res.json()["id"]

    final_job = None
    for _ in range(30):
        poll = client.get(f"/api/v1/jobs/{job_id}")
        final_job = poll.json()
        if final_job["status"] in ("completed", "failed"):
            break
        time.sleep(0.1)

    assert final_job is not None
    assert final_job["status"] == "completed"
    assert len(captured_calls) == 1
    assert captured_calls[0]["reference_wav_path"].endswith("reference.wav")
    assert captured_calls[0]["prompt_text"] == "Selamat malam pemirsa."

    # Delete profile and verify both DB row and dependent files are deleted
    del_res = client.delete(f"/api/v1/voices/{voice_id}")
    assert del_res.status_code == 204
    assert not voice_dir.exists()

    get_res = client.get(f"/api/v1/voices/{voice_id}")
    assert get_res.status_code == 404
