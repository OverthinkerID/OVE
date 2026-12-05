from __future__ import annotations

import numpy as np
import soundfile as sf
from database.schemas.models import AudioAsset
from fastapi.testclient import TestClient


def _write_wav(path, freq_hz: float, duration_s: float = 0.8, sr: int = 48000) -> int:
    t = np.linspace(0, duration_s, int(duration_s * sr), endpoint=False, dtype=np.float32)
    wave = (0.35 * np.sin(2 * np.pi * freq_hz * t)).astype(np.float32)
    sf.write(str(path), wave, sr, format="WAV", subtype="PCM_16")
    return path.stat().st_size


def test_phase07_advanced_composer_split_fx_automation_ducking_meter_and_per_track_export(
    client: TestClient,
) -> None:
    app = client.app  # type: ignore[attr-defined]
    exports_dir = app.state.storage_paths.exports
    exports_dir.mkdir(parents=True, exist_ok=True)

    nar_wav = exports_dir / "nar_adv.wav"
    mus_wav = exports_dir / "mus_adv.wav"
    sfx_wav = exports_dir / "sfx_adv.wav"
    sn = _write_wav(nar_wav, 220.0, 1.0)
    sm = _write_wav(mus_wav, 110.0, 1.2)
    ss = _write_wav(sfx_wav, 880.0, 0.3)

    with app.state.inference_manager.session_factory() as session:
        an = AudioAsset(
            asset_type="tts_generation",
            storage_path=str(nar_wav),
            audio_format="wav",
            sample_rate=48000,
            channels=1,
            duration_seconds=1.0,
            size_bytes=sn,
        )
        am = AudioAsset(
            asset_type="music_bed",
            storage_path=str(mus_wav),
            audio_format="wav",
            sample_rate=48000,
            channels=1,
            duration_seconds=1.2,
            size_bytes=sm,
        )
        asfx = AudioAsset(
            asset_type="sfx",
            storage_path=str(sfx_wav),
            audio_format="wav",
            sample_rate=48000,
            channels=1,
            duration_seconds=0.3,
            size_bytes=ss,
        )
        session.add_all([an, am, asfx])
        session.commit()
        an_id, am_id, asfx_id = an.id, am.id, asfx.id

    cp = client.post(
        "/api/v1/composer/projects",
        json={"title": "Komposisi Advanced", "mode": "advanced"},
    ).json()
    cp_id = cp["id"]
    nar_track_id = cp["tracks"][0]["id"]

    # Add narration clip & split it at 400ms, then move second half to create crossfade overlap
    clip = client.post(
        f"/api/v1/composer/tracks/{nar_track_id}/clips",
        json={"audio_asset_id": an_id, "start_ms": 0},
    ).json()
    split_res = client.post(
        f"/api/v1/composer/clips/{clip['id']}/split",
        json={"split_offset_ms": 400},
    )
    assert split_res.status_code == 201, split_res.text
    parts = split_res.json()
    assert len(parts) == 2
    assert parts[0]["duration_ms"] == 400
    assert parts[1]["duration_ms"] == 600
    # Overlap by 50ms for automatic crossfade
    client.patch(f"/api/v1/composer/clips/{parts[1]['id']}", json={"start_ms": 350})

    # Configure Narration FX chain (NR, EQ, De-esser, Compressor, Limiter) + automation
    fx_res = client.patch(
        f"/api/v1/composer/tracks/{nar_track_id}",
        json={
            "fx_chain": {
                "noise_reduction": {"enabled": True, "threshold_db": -45.0, "reduction_db": -12.0},
                "eq": {"highpass_hz": 85.0, "low_gain_db": -1.5, "high_gain_db": 2.0},
                "deesser": {"enabled": True, "freq_hz": 6500.0, "threshold_db": -18.0},
                "compressor": {"enabled": True, "threshold_db": -18.0, "ratio": 3.0},
                "limiter": {"enabled": True, "ceiling_db": -1.0},
            },
            "automation": [
                {"time_ms": 0, "volume_db": 0.0},
                {"time_ms": 500, "volume_db": 1.5},
            ],
        },
    )
    assert fx_res.status_code == 200

    # Add Music track with auto-ducking & SFX track positioned at 500ms
    mus_track = client.post(
        f"/api/v1/composer/projects/{cp_id}/tracks",
        json={"name": "BGM", "track_type": "music", "volume_db": -10.0},
    ).json()
    client.patch(
        f"/api/v1/composer/tracks/{mus_track['id']}",
        json={"fx_chain": {"ducking": {"enabled": True, "ducking_db": -8.0}}},
    )
    client.post(
        f"/api/v1/composer/tracks/{mus_track['id']}/clips",
        json={"audio_asset_id": am_id, "start_ms": 0},
    )

    sfx_track = client.post(
        f"/api/v1/composer/projects/{cp_id}/tracks",
        json={"name": "SFX", "track_type": "sfx", "volume_db": -4.0},
    ).json()
    client.post(
        f"/api/v1/composer/tracks/{sfx_track['id']}/clips",
        json={"audio_asset_id": asfx_id, "start_ms": 500},
    )

    # Loudness metering preview
    meter_res = client.post(f"/api/v1/composer/projects/{cp_id}/meter")
    assert meter_res.status_code == 200, meter_res.text
    meter = meter_res.json()
    assert "peak_dbfs" in meter
    assert "estimated_lufs" in meter
    assert "dynamic_range_db" in meter

    # Per-track + full-mix export
    exp_res = client.post(
        f"/api/v1/composer/projects/{cp_id}/export",
        json={
            "export_scope": "per_track",
            "output_format": "wav",
            "normalize_loudness": True,
        },
    )
    assert exp_res.status_code == 201, exp_res.text
    exp = exp_res.json()
    assert exp["export_scope"] == "per_track"
    assert exp["status"] == "completed"
    # 1 full mix + 3 individual tracks = 4 output assets
    assert len(exp["output_asset_ids"]) == 4
