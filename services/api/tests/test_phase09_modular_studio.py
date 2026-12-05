from __future__ import annotations

import io

import numpy as np
import soundfile as sf
from fastapi.testclient import TestClient


def _wav_bytes(freq_hz: float = 200.0, duration_s: float = 2.0) -> bytes:
    sr = 24000
    t = np.linspace(0, duration_s, int(duration_s * sr), endpoint=False, dtype=np.float32)
    env = np.where((t % 1.0) < 0.7, 1.0, 0.01).astype(np.float32)
    wave = (env * 0.3 * np.sin(2 * np.pi * freq_hz * t)).astype(np.float32)
    buf = io.BytesIO()
    sf.write(buf, wave, sr, format="WAV")
    return buf.getvalue()


def test_phase09_all_modular_studios_operate_independently_without_project(
    client: TestClient,
) -> None:
    # 1. Voice Cloning Studio standalone
    analyze = client.post(
        "/api/v1/voices/analyze",
        files={"file": ("standalone.wav", _wav_bytes(), "audio/wav")},
    )
    assert analyze.status_code == 200
    assert analyze.json()["quality_score"] > 0

    # 2. Voice Direction Studio standalone (capabilities + preset + timeline)
    caps = client.get("/api/v1/direction/capabilities")
    assert caps.status_code == 200
    val_tl = client.post(
        "/api/v1/direction/timeline/validate",
        json={
            "model_slug": "voxcpm-2",
            "base_settings": {"style": "documentary", "emotion": "calm"},
            "timeline_cues": [{"at_ms": 0, "emotion": "authoritative"}],
        },
    )
    assert val_tl.status_code == 200

    # 3. Audio Composer Studio standalone (without project_id)
    cp = client.post(
        "/api/v1/composer/projects",
        json={"title": "Standalone Composer", "mode": "basic"},
    )
    assert cp.status_code == 201
    assert cp.json()["project_id"] is None

    # 4. Indonesian NLP Studio standalone
    nlp = client.post(
        "/api/v1/nlp/inspect",
        json={"text": "Harga Rp50.000 hari ini.", "profile_id": "news_journalism"},
    )
    assert nlp.status_code == 200
    assert "lima puluh ribu rupiah" in nlp.json()["final_tts_text"]

    # 5. Model Studio standalone
    engines = client.get("/api/v1/engines")
    assert engines.status_code == 200
    assert any(e["slug"] == "voxcpm-2" for e in engines.json())
