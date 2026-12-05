from __future__ import annotations

import numpy as np
import soundfile as sf
from database.schemas.models import AudioAsset, ProjectVersion
from fastapi.testclient import TestClient
from sqlalchemy import select


def _write_wav(path, freq_hz: float, duration_s: float = 0.5, sr: int = 48000) -> int:
    t = np.linspace(0, duration_s, int(duration_s * sr), endpoint=False, dtype=np.float32)
    wave = (0.3 * np.sin(2 * np.pi * freq_hz * t)).astype(np.float32)
    sf.write(str(path), wave, sr, format="WAV", subtype="PCM_16")
    return path.stat().st_size


def test_phase08_integrated_studio_end_to_end_workflow(client: TestClient) -> None:
    app = client.app  # type: ignore[attr-defined]
    exports_dir = app.state.storage_paths.exports
    exports_dir.mkdir(parents=True, exist_ok=True)

    # 1. Create Project
    proj = client.post(
        "/api/v1/projects",
        json={"title": "Dokumenter Nusantara Integrated", "language": "id-ID"},
    ).json()
    project_id = proj["id"]

    # 2. Create Voice Profile (authorized)
    ref_wav = exports_dir / "voice_ref_p8.wav"
    _write_wav(ref_wav, 180.0, 2.5, sr=24000)
    voice = client.post(
        "/api/v1/voices",
        files={"file": ("ref.wav", ref_wav.read_bytes(), "audio/wav")},
        data={
            "name": "Narator Utama",
            "language": "id-ID",
            "model_slug": "voxcpm-2",
            "consent_status": "authorized",
        },
    ).json()
    voice_id = voice["id"]

    # 3. Create Direction Profile
    dp = client.post(
        "/api/v1/direction/profiles",
        json={
            "project_id": project_id,
            "name": "Arah Dokumenter",
            "style": "documentary",
            "emotion": "authoritative",
        },
    )
    assert dp.status_code == 201

    # 4. Inspect Indonesian NLP
    nlp_res = client.post(
        "/api/v1/nlp/inspect",
        json={
            "text": "Pada tanggal 17 Agustus 1945 pukul 10.00 WIB, sejarah dimulai.",
            "profile_id": "documentary",
            "project_id": project_id,
        },
    )
    assert nlp_res.status_code == 200
    assert "tujuh belas Agustus" in nlp_res.json()["final_tts_text"]

    # 5. Create Script (splits into segments)
    script = client.post(
        f"/api/v1/projects/{project_id}/scripts",
        json={
            "title": "Naskah Bab 1",
            "raw_text": "Segmen satu dimulai pukul 08.00 WIB. Segmen dua berlanjut dengan tenang.",
            "voice_profile_id": voice_id,
            "max_chars_per_segment": 60,
        },
    ).json()
    script_id = script["id"]
    assert len(script["segments"]) >= 2

    # 6. Simulate completed segment audio assets & optional BGM/SFX
    bgm_wav = exports_dir / "bgm_p8.wav"
    sfx_wav = exports_dir / "sfx_p8.wav"
    sb = _write_wav(bgm_wav, 110.0, 1.5)
    ss = _write_wav(sfx_wav, 660.0, 0.3)

    with app.state.inference_manager.session_factory() as session:
        from database.schemas.models import GenerationJob

        for idx, seg in enumerate(script["segments"]):
            seg_wav = exports_dir / f"seg_p8_{idx}.wav"
            sz = _write_wav(seg_wav, 220.0 + idx * 30.0, 0.5)
            job = GenerationJob(
                project_id=project_id,
                segment_id=seg["id"],
                voice_profile_id=voice_id,
                model_slug="voxcpm-2",
                status="completed",
                progress_percent=100.0,
            )
            session.add(job)
            session.flush()
            session.add(
                AudioAsset(
                    project_id=project_id,
                    generation_job_id=job.id,
                    asset_type="segment_audio",
                    storage_path=str(seg_wav),
                    audio_format="wav",
                    sample_rate=48000,
                    channels=1,
                    duration_seconds=0.5,
                    size_bytes=sz,
                )
            )
        ab = AudioAsset(
            project_id=project_id,
            asset_type="music_bed",
            storage_path=str(bgm_wav),
            audio_format="wav",
            sample_rate=48000,
            channels=1,
            duration_seconds=1.5,
            size_bytes=sb,
        )
        asfx = AudioAsset(
            project_id=project_id,
            asset_type="sfx",
            storage_path=str(sfx_wav),
            audio_format="wav",
            sample_rate=48000,
            channels=1,
            duration_seconds=0.3,
            size_bytes=ss,
        )
        session.add_all([ab, asfx])
        session.commit()
        bgm_id, sfx_id = ab.id, asfx.id

    # 7. Integrated Compose (Narration + Music + SFX) -> Final Export
    composed = client.post(
        f"/api/v1/projects/{project_id}/integrated-compose",
        json={
            "script_id": script_id,
            "mode": "advanced",
            "silence_gap_ms": 150,
            "bgm_asset_id": bgm_id,
            "sfx_asset_id": sfx_id,
            "sfx_start_ms": 200,
        },
    )
    assert composed.status_code == 201, composed.text
    cp = composed.json()
    assert len(cp["tracks"]) == 3  # Narration + Music + SFX

    exported = client.post(
        f"/api/v1/composer/projects/{cp['id']}/export",
        json={"output_format": "wav", "normalize_loudness": True},
    )
    assert exported.status_code == 201
    assert exported.json()["status"] == "completed"

    # 8. Verify ProjectVersion autosave was recorded
    with app.state.inference_manager.session_factory() as session:
        vers = (
            session.execute(select(ProjectVersion).where(ProjectVersion.project_id == project_id))
            .scalars()
            .all()
        )
        assert len(vers) >= 1
        assert vers[0].trigger_type == "autosave"
