from __future__ import annotations

import io

import numpy as np
import soundfile as sf
from database.schemas.models import AudioAsset
from fastapi.testclient import TestClient


def _write_wav(path, freq_hz: float, duration_s: float = 0.5, sr: int = 48000) -> int:
    t = np.linspace(0, duration_s, int(duration_s * sr), endpoint=False, dtype=np.float32)
    wave = (0.3 * np.sin(2 * np.pi * freq_hz * t)).astype(np.float32)
    sf.write(str(path), wave, sr, format="WAV", subtype="PCM_16")
    return path.stat().st_size


def test_phase06_basic_composer_stitch_mix_export_and_upgrade_to_advanced(
    client: TestClient,
) -> None:
    app = client.app  # type: ignore[attr-defined]
    exports_dir = app.state.storage_paths.exports
    exports_dir.mkdir(parents=True, exist_ok=True)

    wav1 = exports_dir / "seg1.wav"
    wav2 = exports_dir / "seg2.wav"
    bgm = exports_dir / "bgm.wav"
    s1 = _write_wav(wav1, 220.0, 0.4)
    s2 = _write_wav(wav2, 330.0, 0.4)
    sb = _write_wav(bgm, 110.0, 1.2)

    with app.state.inference_manager.session_factory() as session:
        a1 = AudioAsset(
            asset_type="tts_generation",
            storage_path=str(wav1),
            audio_format="wav",
            sample_rate=48000,
            channels=1,
            duration_seconds=0.4,
            size_bytes=s1,
        )
        a2 = AudioAsset(
            asset_type="tts_generation",
            storage_path=str(wav2),
            audio_format="wav",
            sample_rate=48000,
            channels=1,
            duration_seconds=0.4,
            size_bytes=s2,
        )
        ab = AudioAsset(
            asset_type="music_bed",
            storage_path=str(bgm),
            audio_format="wav",
            sample_rate=48000,
            channels=1,
            duration_seconds=1.2,
            size_bytes=sb,
        )
        session.add_all([a1, a2, ab])
        session.commit()
        a1_id, a2_id, ab_id = a1.id, a2.id, ab.id

    # 1. Create Basic Composer project
    cp_res = client.post(
        "/api/v1/composer/projects",
        json={"title": "Komposisi Basic", "mode": "basic"},
    )
    assert cp_res.status_code == 201, cp_res.text
    cp = cp_res.json()
    cp_id = cp["id"]
    nar_track_id = cp["tracks"][0]["id"]

    # Add 2 narration clips & stitch them in reverse order with 200ms silence gap
    c1 = client.post(
        f"/api/v1/composer/tracks/{nar_track_id}/clips",
        json={"audio_asset_id": a1_id, "fade_in_ms": 20, "gain_db": 1.0},
    ).json()
    c2 = client.post(
        f"/api/v1/composer/tracks/{nar_track_id}/clips",
        json={"audio_asset_id": a2_id, "fade_out_ms": 30},
    ).json()

    stitched = client.post(
        f"/api/v1/composer/projects/{cp_id}/stitch",
        json={"track_id": nar_track_id, "clip_ids": [c2["id"], c1["id"]], "silence_gap_ms": 200},
    )
    assert stitched.status_code == 200
    stitched_clips = stitched.json()["tracks"][0]["clips"]
    assert stitched_clips[0]["id"] == c2["id"]
    assert stitched_clips[0]["start_ms"] == 0
    assert stitched_clips[1]["id"] == c1["id"]
    assert stitched_clips[1]["start_ms"] == 600

    # Add basic Music track
    mus_track = client.post(
        f"/api/v1/composer/projects/{cp_id}/tracks",
        json={"name": "BGM", "track_type": "music", "volume_db": -12.0},
    ).json()
    client.post(
        f"/api/v1/composer/tracks/{mus_track['id']}/clips",
        json={"audio_asset_id": ab_id, "start_ms": 0},
    )

    # Export to WAV and MP3
    exp_wav = client.post(
        f"/api/v1/composer/projects/{cp_id}/export",
        json={"output_format": "wav", "leading_silence_ms": 100},
    )
    assert exp_wav.status_code == 201, exp_wav.text
    assert exp_wav.json()["status"] == "completed"
    out_wav_id = exp_wav.json()["output_asset_ids"][0]
    wav_bytes = client.get(f"/api/v1/audio/{out_wav_id}/file").content
    samples, sr = sf.read(io.BytesIO(wav_bytes), dtype="float32")
    assert sr == 48000
    assert len(samples) > 48000

    exp_mp3 = client.post(
        f"/api/v1/composer/projects/{cp_id}/export",
        json={"output_format": "mp3"},
    )
    assert exp_mp3.status_code == 201

    # Upgrade Basic -> Advanced without losing any tracks or clips
    upgraded = client.patch(
        f"/api/v1/composer/projects/{cp_id}",
        json={"mode": "advanced"},
    )
    assert upgraded.status_code == 200
    assert upgraded.json()["mode"] == "advanced"
    assert len(upgraded.json()["tracks"]) == 2
    assert len(upgraded.json()["tracks"][0]["clips"]) == 2
