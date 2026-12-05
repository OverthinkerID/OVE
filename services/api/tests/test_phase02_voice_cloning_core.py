from __future__ import annotations

import importlib.util
import io
import sys
import time
from pathlib import Path

import numpy as np
import soundfile as sf
from fastapi.testclient import TestClient

REPO_ROOT = Path(__file__).resolve().parents[3]


def _load_cloning_modules():
    analyzer_path = REPO_ROOT / "engines" / "voice-cloning" / "analyzer.py"
    identity_path = REPO_ROOT / "engines" / "voice-cloning" / "identity.py"
    for name, path in (
        ("ove_vc_analyzer_p2", analyzer_path),
        ("ove_vc_identity_p2", identity_path),
    ):
        if name not in sys.modules:
            spec = importlib.util.spec_from_file_location(name, path)
            assert spec is not None and spec.loader is not None
            mod = importlib.util.module_from_spec(spec)
            sys.modules[name] = mod
            spec.loader.exec_module(mod)
    return sys.modules["ove_vc_analyzer_p2"], sys.modules["ove_vc_identity_p2"]


def _encode_wav(freq_hz: float, duration_s: float = 2.5, dc_offset: float = 0.0) -> bytes:
    sr = 24000
    t = np.linspace(0, duration_s, int(duration_s * sr), endpoint=False, dtype=np.float32)
    envelope = np.where((t % 1.0) < 0.72, 1.0, 0.01).astype(np.float32)
    wave = (
        envelope
        * (0.35 * np.sin(2 * np.pi * freq_hz * t) + 0.12 * np.sin(2 * np.pi * (freq_hz * 2.0) * t))
        + dc_offset
    ).astype(np.float32)
    buf = io.BytesIO()
    sf.write(buf, wave, sr, format="WAV")
    return buf.getvalue()


def test_phase02_quality_score_dc_offset_and_identity_scoring(tmp_path: Path) -> None:
    analyzer_mod, identity_mod = _load_cloning_modules()

    raw_a = tmp_path / "speaker_a.wav"
    raw_a_same = tmp_path / "speaker_a_clone.wav"
    raw_b_diff = tmp_path / "speaker_b_diff.wav"
    prep_a = tmp_path / "prep_a.wav"

    raw_a.write_bytes(_encode_wav(150.0, duration_s=5.5, dc_offset=0.15))
    raw_a_same.write_bytes(_encode_wav(152.0, duration_s=2.5))
    raw_b_diff.write_bytes(_encode_wav(320.0, duration_s=2.5))

    analysis_raw = analyzer_mod.analyze_audio_file(raw_a)
    assert 0.0 <= analysis_raw.quality_score <= 100.0

    analyzer_mod.prepare_reference_audio(raw_a, prep_a, target_sample_rate=16000)
    prep_samples, prep_sr = sf.read(str(prep_a), dtype="float32")
    assert prep_sr == 16000
    assert abs(float(np.mean(prep_samples))) < 0.01

    analysis_prep = analyzer_mod.analyze_audio_file(prep_a)
    assert analysis_prep.quality_score >= 85.0
    assert analysis_prep.quality_score > analysis_raw.quality_score
    assert analysis_prep.readiness == "excellent"

    same_res = identity_mod.evaluate_speaker_identity(prep_a, raw_a_same)
    diff_res = identity_mod.evaluate_speaker_identity(prep_a, raw_b_diff)
    assert same_res.similarity_score > diff_res.similarity_score
    assert same_res.similarity_score >= 0.80
    assert same_res.verdict == "high_similarity"


def test_phase02_evaluate_identity_endpoint_end_to_end(client: TestClient) -> None:
    wav_bytes = _encode_wav(180.0, duration_s=3.0)

    analyze_res = client.post(
        "/api/v1/voices/analyze",
        files={"file": ("ref.wav", wav_bytes, "audio/wav")},
    )
    assert analyze_res.status_code == 200
    assert analyze_res.json()["quality_score"] > 0.0
    assert analyze_res.json()["readiness"] in {"excellent", "good", "acceptable", "poor"}

    created = client.post(
        "/api/v1/voices",
        files={"file": ("ref.wav", wav_bytes, "audio/wav")},
        data={
            "name": "Identitas Narator",
            "language": "id-ID",
            "model_slug": "voxcpm-2",
            "speaker_name": "Budi",
            "consent_status": "authorized",
        },
    )
    assert created.status_code == 201
    voice_id = created.json()["id"]

    class _FakeCloningModel:
        class _TTSModel:
            sample_rate = 48000

        tts_model = _TTSModel()

        def generate(self, **_kwargs):
            t = np.linspace(0, 0.5, 24000, endpoint=False, dtype=np.float32)
            return (
                0.35 * np.sin(2 * np.pi * 182.0 * t) + 0.12 * np.sin(2 * np.pi * 364.0 * t)
            ).astype(np.float32)

    registry = client.app.state.model_registry  # type: ignore[attr-defined]
    adapter = registry.get_adapter("voxcpm-2")
    adapter._model = _FakeCloningModel()
    registry._states["voxcpm-2"].runtime_status = "loaded"
    registry._states["voxcpm-2"].active_device = "cpu"

    preview_res = client.post(
        f"/api/v1/voices/{voice_id}/preview",
        json={"text": "Halo, ini pengujian kemiripan identitas suara."},
    )
    assert preview_res.status_code == 202
    job_id = preview_res.json()["id"]

    final_job = None
    for _ in range(30):
        poll = client.get(f"/api/v1/jobs/{job_id}").json()
        if poll["status"] in ("completed", "failed"):
            final_job = poll
            break
        time.sleep(0.05)

    assert final_job is not None
    assert final_job["status"] == "completed"

    eval_res = client.post(
        f"/api/v1/voices/{voice_id}/evaluate-identity",
        json={"audio_asset_id": final_job["audio_asset_id"]},
    )
    assert eval_res.status_code == 200, eval_res.text
    ev = eval_res.json()
    assert ev["voice_profile_id"] == voice_id
    assert ev["audio_asset_id"] == final_job["audio_asset_id"]
    assert ev["similarity_score"] >= 0.75
    assert ev["verdict"] in {"high_similarity", "moderate_similarity"}
