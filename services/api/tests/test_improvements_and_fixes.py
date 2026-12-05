from __future__ import annotations

import io
import zipfile
from pathlib import Path

import numpy as np
import soundfile as sf
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app


def _wav_bytes(duration_sec: float = 2.0, sr: int = 16000) -> bytes:
    t = np.linspace(0, duration_sec, int(sr * duration_sec), endpoint=False, dtype=np.float32)
    wave = 0.25 * np.sin(2 * np.pi * 220.0 * t)
    buf = io.BytesIO()
    sf.write(buf, wave, sr, format="WAV", subtype="PCM_16")
    return buf.getvalue()


def test_project_patch_delete_and_default_voice_validation(tmp_path: Path) -> None:
    app = create_app(Settings(data_dir=str(tmp_path / "OVE-Data")))
    with TestClient(app) as client:
        bad = client.post(
            "/api/v1/projects",
            json={"title": "Invalid Voice Project", "default_voice_profile_id": "missing-id"},
        )
        assert bad.status_code == 404

        proj = client.post("/api/v1/projects", json={"title": "Proyek Uji"}).json()
        proj_id = proj["id"]
        assert Path(proj["storage_dir"]).exists()

        patched = client.patch(
            f"/api/v1/projects/{proj_id}",
            json={"title": "Proyek Uji Revisi", "status": "archived"},
        )
        assert patched.status_code == 200
        assert patched.json()["title"] == "Proyek Uji Revisi"
        assert patched.json()["status"] == "archived"

        deleted = client.delete(f"/api/v1/projects/{proj_id}")
        assert deleted.status_code == 204
        assert not Path(proj["storage_dir"]).exists()


def test_script_import_subtitles_consent_block_and_custom_rule_on_edit(tmp_path: Path) -> None:
    app = create_app(Settings(data_dir=str(tmp_path / "OVE-Data")))
    with TestClient(app) as client:
        wav = _wav_bytes()
        voice = client.post(
            "/api/v1/voices",
            files={"file": ("voice.wav", wav, "audio/wav")},
            data={"name": "Suara Uji", "consent_status": "authorized", "enhance": "true"},
        )
        assert voice.status_code == 201
        voice_id = voice.json()["id"]

        client.post(
            "/api/v1/pronunciation",
            json={"pattern": "GOTHAM", "replacement": "Go Tham", "language": "id-ID"},
        )

        proj = client.post("/api/v1/projects", json={"title": "Narasi Impor"}).json()
        imported = client.post(
            f"/api/v1/projects/{proj['id']}/scripts/import",
            json={
                "title": "Naskah Markdown",
                "source_format": "markdown",
                "content": "# Scene 1\nHalo dari GOTHAM.\n# Scene 2\nCuaca cerah hari ini.",
                "voice_profile_id": voice_id,
            },
        )
        assert imported.status_code == 201
        script = imported.json()
        assert len(script["segments"]) == 2
        assert "Go Tham" in script["segments"][0]["normalized_text"]

        seg_id = script["segments"][0]["id"]
        edited = client.patch(
            f"/api/v1/segments/{seg_id}",
            json={"text": "Peringatan resmi GOTHAM hari ini."},
        )
        assert edited.status_code == 200
        assert "Go Tham" in edited.json()["normalized_text"]

        srt = client.get(f"/api/v1/scripts/{script['id']}/subtitles?format=srt")
        assert srt.status_code == 200
        assert "00:00:00,000 -->" in srt.text

        vtt = client.get(f"/api/v1/scripts/{script['id']}/subtitles?format=vtt")
        assert vtt.status_code == 200
        assert vtt.text.startswith("WEBVTT")

        # Revoking consent must block script segment regeneration
        client.patch(f"/api/v1/voices/{voice_id}/consent", json={"consent_status": "revoked"})
        blocked = client.post(f"/api/v1/segments/{seg_id}/generate")
        assert blocked.status_code == 403
        assert blocked.json()["error"]["code"] == "CONSENT_REVOKED"


def test_pronunciation_import_export_risk_analyzer_backup_telemetry_and_ws(
    tmp_path: Path,
) -> None:
    app = create_app(Settings(data_dir=str(tmp_path / "OVE-Data")))
    with TestClient(app) as client:
        imp = client.post(
            "/api/v1/pronunciation/import",
            json=[
                {"pattern": "AI", "replacement": "Ei Ai", "language": "id-ID"},
                {"pattern": "GPU", "replacement": "Ji Pi Yu", "language": "id-ID"},
            ],
        )
        assert imp.status_code == 201
        assert imp.json()["imported"] == 2

        exp = client.get("/api/v1/pronunciation/export")
        assert exp.status_code == 200
        assert len(exp.json()) >= 2

        risks = client.post(
            "/api/v1/nlp/analyze-risks",
            json={"text": "Tim JLA melaporkan anggaran Rp50.000 dll.", "language": "id-ID"},
        )
        assert risks.status_code == 200
        assert risks.json()["risk_count"] >= 3

        telemetry = client.get("/api/v1/system/telemetry")
        assert telemetry.status_code == 200
        assert "hardware" in telemetry.json()

        backup = client.post("/api/v1/system/backup")
        assert backup.status_code == 201
        zip_path = Path(backup.json()["path"])
        assert zip_path.exists()
        with zipfile.ZipFile(zip_path, "r") as zf:
            assert "database/ove.db" in zf.namelist()

        backups_list = client.get("/api/v1/system/backups")
        assert backups_list.status_code == 200
        assert len(backups_list.json()) == 1

        # WebSocket job progress returns NOT_FOUND JSON cleanly for unknown ID
        with client.websocket_connect("/ws/jobs/nonexistent-job") as ws:
            msg = ws.receive_json()
            assert msg["error"] == "NOT_FOUND"

        # Missing voice_profile_id on /generations must return 404 NOT_FOUND
        missing_voice = client.post(
            "/api/v1/generations",
            json={"model_slug": "voxcpm-2", "text": "Halo", "voice_profile_id": "missing-id"},
        )
        assert missing_voice.status_code == 404

        # Verify Indonesian NLP fixes (percent, dr./Dr., standalone time, kuadriliun)
        nlp = client.post(
            "/api/v1/nlp/normalize",
            json={
                "text": (
                    "Kenaikan 12,5% untuk dr. Strange dan Dr. Fate "
                    "pukul 08.30 sebesar 1.000.000.000.000.000."
                ),
                "language": "id-ID",
            },
        )
        assert nlp.status_code == 200
        norm = nlp.json()["normalized_text"]
        assert "dua belas koma lima persen" in norm
        assert "dokter Strange" in norm
        assert "Doktor Fate" in norm
        assert "pukul delapan lewat tiga puluh menit" in norm
        assert "satu kuadriliun" in norm

        # Verify inline pause cue, storage telemetry, and cache clear
        pause_res = client.post(
            "/api/v1/nlp/normalize",
            json={"text": "Halo [jedah=400ms] selamat datang.", "language": "id-ID"},
        )
        assert pause_res.status_code == 200
        assert "inline_pause" in pause_res.json()["applied_rules"]

        storage = client.get("/api/v1/system/storage")
        assert storage.status_code == 200
        assert "database_bytes" in storage.json()

        cleared = client.delete("/api/v1/system/cache")
        assert cleared.status_code == 200
        assert "removed_files" in cleared.json()


def test_v015_units_roman_length_warning_jobs_and_mix_bgm(tmp_path: Path) -> None:
    app = create_app(Settings(data_dir=str(tmp_path / "OVE-Data")))
    with TestClient(app) as client:
        nlp_units = client.post(
            "/api/v1/nlp/normalize",
            json={
                "text": "Pada Bab IV Abad XXI, suhu 25°C dan kecepatan 150 km/jam di ruang 10 m².",
                "language": "id-ID",
            },
        )
        assert nlp_units.status_code == 200
        norm = nlp_units.json()["normalized_text"]
        assert "Bab empat" in norm
        assert "Abad dua puluh satu" in norm
        assert "dua puluh lima derajat celsius" in norm
        assert "seratus lima puluh kilometer per jam" in norm
        assert "sepuluh meter persegi" in norm

        long_text = "Ini adalah kalimat narasi yang sangat panjang. " * 10
        nlp_long = client.post(
            "/api/v1/nlp/normalize",
            json={"text": long_text, "language": "id-ID"},
        )
        assert nlp_long.status_code == 200
        assert any("350" in w for w in nlp_long.json()["warnings"])

        jobs = client.get("/api/v1/jobs")
        assert jobs.status_code == 200
        assert isinstance(jobs.json(), list)

        wav = _wav_bytes(duration_sec=1.5)
        missing_mix = client.post(
            "/api/v1/audio/nonexistent-id/mix-bgm",
            files={"bgm_file": ("bgm.wav", wav, "audio/wav")},
        )
        assert missing_mix.status_code == 404

        # Verify mix_narration_with_bgm engine directly on real WAV files
        import importlib.util

        editor_path = (
            Path(__file__).resolve().parents[3] / "engines" / "audio-composer" / "editor.py"
        )
        spec = importlib.util.spec_from_file_location("ove_audio_editor_test", editor_path)
        assert spec is not None and spec.loader is not None
        editor_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(editor_mod)

        narr_path = tmp_path / "narr.wav"
        bgm_path = tmp_path / "bgm.wav"
        out_path = tmp_path / "mixed.wav"
        narr_path.write_bytes(wav)
        bgm_path.write_bytes(_wav_bytes(duration_sec=0.5))
        meta = editor_mod.mix_narration_with_bgm(
            narration_path=narr_path,
            bgm_path=bgm_path,
            output_path=out_path,
        )
        assert out_path.exists()
        assert meta["audio_format"] == "wav"
        assert meta["sample_rate"] == 48000


def test_v016_ordinals_durations_ranges_diagnostics_and_audio_delete(tmp_path: Path) -> None:
    app = create_app(Settings(data_dir=str(tmp_path / "OVE-Data")))
    with TestClient(app) as client:
        nlp = client.post(
            "/api/v1/nlp/normalize",
            json={
                "text": "Episode ke-1 dan ke-2 berdurasi 1j 30m untuk halaman 10-20.",
                "language": "id-ID",
            },
        )
        assert nlp.status_code == 200
        norm = nlp.json()["normalized_text"]
        assert "kesatu" in norm
        assert "kedua" in norm
        assert "satu jam tiga puluh menit" in norm
        assert "sepuluh sampai dua puluh" in norm

        diag = client.get("/api/v1/system/diagnostics")
        assert diag.status_code == 200
        assert "hardware" in diag.json()
        assert "counts" in diag.json()

        missing_del = client.delete("/api/v1/audio/nonexistent-audio-id")
        assert missing_del.status_code == 404


def test_v017_fractions_and_basic_math_normalization(tmp_path: Path) -> None:
    app = create_app(Settings(data_dir=str(tmp_path / "OVE-Data")))
    with TestClient(app) as client:
        nlp = client.post(
            "/api/v1/nlp/normalize",
            json={
                "text": "Campuran 1/2 liter dan 3/4 kilogram, lalu 2 + 3 = 5.",
                "language": "id-ID",
            },
        )
        assert nlp.status_code == 200
        norm = nlp.json()["normalized_text"]
        assert "satu per dua liter" in norm
        assert "tiga per empat kilogram" in norm
        assert "dua tambah tiga sama dengan lima" in norm


def test_v018_rupiah_dash_and_multiply_divide_operators(tmp_path: Path) -> None:
    app = create_app(Settings(data_dir=str(tmp_path / "OVE-Data")))
    with TestClient(app) as client:
        nlp = client.post(
            "/api/v1/nlp/normalize",
            json={
                "text": "Biaya Rp150.000,- untuk 4 × 5 ÷ 2 unit.",
                "language": "id-ID",
            },
        )
        assert nlp.status_code == 200
        norm = nlp.json()["normalized_text"]
        assert "seratus lima puluh ribu rupiah" in norm
        assert ",-" not in norm
        assert "empat kali lima bagi dua" in norm


def test_v019_email_and_time_range_normalization(tmp_path: Path) -> None:
    app = create_app(Settings(data_dir=str(tmp_path / "OVE-Data")))
    with TestClient(app) as client:
        nlp = client.post(
            "/api/v1/nlp/normalize",
            json={
                "text": "Rapat pukul 08.00-10.00 WIB, kirim ke halo@overthinker.studio.",
                "language": "id-ID",
            },
        )
        assert nlp.status_code == 200
        norm = nlp.json()["normalized_text"]
        assert "pukul delapan sampai pukul sepuluh we i be" in norm
        assert "halo at overthinker dot studio" in norm
