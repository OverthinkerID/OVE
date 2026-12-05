from __future__ import annotations

from pathlib import Path

from database.schemas.models import (
    AudioAsset,
    AudioClip,
    AudioTrack,
    ComposerProject,
    DirectionProfile,
    ExportJob,
    ProjectVersion,
)
from fastapi.testclient import TestClient
from sqlalchemy import inspect

from app.core.config import Settings
from app.main import create_app


def test_phase01_shared_project_contract_tables_and_versioning(tmp_path: Path) -> None:
    app = create_app(Settings(data_dir=str(tmp_path / "OVE-Data")))
    with TestClient(app) as client:
        # 1. Verify Alembic created all Shared Project Contract tables
        with app.state.inference_manager.session_factory() as session:
            inspector = inspect(session.get_bind())
            tables = set(inspector.get_table_names())
            expected_tables = {
                "projects",
                "voice_profiles",
                "direction_profiles",
                "script_segments",
                "generation_jobs",
                "audio_assets",
                "composer_projects",
                "audio_tracks",
                "audio_clips",
                "export_jobs",
                "project_versions",
            }
            assert expected_tables.issubset(tables)

        # 2. Verify Project creation includes schema_version and version snapshot/restore works
        created = client.post(
            "/api/v1/projects",
            json={"title": "Dokumenter Nusantara", "description": "Versi awal"},
        )
        assert created.status_code == 201
        project_id = created.json()["id"]
        assert created.json()["schema_version"] == "1.0.0"

        snap = client.post(
            f"/api/v1/projects/{project_id}/versions",
            json={"trigger_type": "manual", "summary": "Baseline v1"},
        )
        assert snap.status_code == 201
        ver_id = snap.json()["id"]
        assert snap.json()["version_number"] == 1

        # Mutate project title, then restore from snapshot
        upd = client.patch(
            f"/api/v1/projects/{project_id}",
            json={"title": "Judul Sementara"},
        )
        assert upd.status_code == 200
        assert upd.json()["title"] == "Judul Sementara"

        restored = client.post(f"/api/v1/projects/{project_id}/versions/{ver_id}/restore")
        assert restored.status_code == 200
        assert restored.json()["title"] == "Dokumenter Nusantara"

        versions = client.get(f"/api/v1/projects/{project_id}/versions")
        assert versions.status_code == 200
        assert len(versions.json()) == 1

        # 3. Verify Shared Project Contract ORM relationships (Basic <-> Advanced mode)
        with app.state.inference_manager.session_factory() as session:
            dp = DirectionProfile(
                project_id=project_id,
                name="Narasi Dokumenter",
                style="documentary",
                emotion="calm",
                speaking_rate=1.0,
                intensity=0.6,
                pause_ms=300,
                emphasis="moderate",
                timeline_cues=[{"at_ms": 0, "emotion": "calm"}],
            )
            cp = ComposerProject(
                project_id=project_id,
                title="Timeline Utama",
                mode="basic",
                master_sample_rate=48000,
            )
            asset = AudioAsset(
                project_id=project_id,
                asset_type="tts_generation",
                storage_path=str(tmp_path / "dummy.wav"),
                audio_format="wav",
                sample_rate=48000,
                channels=1,
                duration_seconds=2.5,
                size_bytes=240044,
            )
            session.add_all([dp, cp, asset])
            session.flush()

            track = AudioTrack(
                composer_project_id=cp.id,
                name="Narration 1",
                track_type="narration",
                order_index=0,
            )
            session.add(track)
            session.flush()

            clip = AudioClip(
                track_id=track.id,
                audio_asset_id=asset.id,
                start_ms=0,
                duration_ms=2500,
            )
            export_job = ExportJob(
                project_id=project_id,
                composer_project_id=cp.id,
                export_scope="full_mix",
                output_format="wav",
                status="completed",
                output_asset_ids=[asset.id],
            )
            session.add_all([clip, export_job])
            session.commit()

            # Upgrade Basic -> Advanced without data loss
            cp.mode = "advanced"
            session.commit()
            session.refresh(cp)
            assert cp.mode == "advanced"
            assert len(cp.tracks) == 1
            assert len(cp.tracks[0].clips) == 1
            assert session.get(ProjectVersion, ver_id) is not None


def test_phase01_model_capability_system_declaration(tmp_path: Path) -> None:
    app = create_app(Settings(data_dir=str(tmp_path / "OVE-Data")))
    with TestClient(app) as client:
        engines = client.get("/api/v1/engines")
        assert engines.status_code == 200
        vox = next(e for e in engines.json() if e["slug"] == "voxcpm-2")
        caps = vox["capabilities"]

        required_fields = {
            "supported_languages",
            "voice_cloning_support",
            "reference_audio_requirements",
            "emotion_control_support",
            "speaking_rate_support",
            "pitch_intensity_support",
            "pause_control_support",
            "sample_rates",
            "hardware_requirements",
            "model_version",
            "license",
            "known_limitations",
        }
        assert required_fields.issubset(set(caps.keys()))
        assert caps["voice_cloning_support"] is True
        assert caps["license"] == "Apache-2.0"
        assert 48000 in caps["sample_rates"]
        assert caps["emotion_control_support"]["native_tags"] is False
        assert caps["speaking_rate_support"]["mode"] == "dsp_post_processing"
