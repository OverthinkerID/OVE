from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app


def test_phase7_nlp_profiles_inspect_and_extended_dictionary(tmp_path: Path) -> None:
    app = create_app(Settings(data_dir=str(tmp_path / "OVE-Data")))
    with TestClient(app) as client:
        profiles = client.get("/api/v1/nlp/profiles")
        assert profiles.status_code == 200
        assert len(profiles.json()) == 9

        created = client.post(
            "/api/v1/pronunciation",
            json={
                "pattern": "Wayne",
                "replacement": "Wein",
                "category": "nama_orang",
                "source": "human_verified",
                "verification_status": "verified",
                "variants": ["Wein", "Weyn"],
                "language": "id-ID",
            },
        )
        assert created.status_code == 201
        assert created.json()["category"] == "nama_orang"
        assert created.json()["variants"] == ["Wein", "Weyn"]

        inspect_res = client.post(
            "/api/v1/nlp/inspect",
            json={
                "text": "Bruce Wayne mengikuti upacara apel pagi di Gotham pukul 08.30 WIB.",
                "profile_id": "movie_recap",
                "model_slug": "voxcpm-2",
            },
        )
        assert inspect_res.status_code == 200
        data = inspect_res.json()
        assert data["profile_id"] == "movie_recap"
        assert "Wein" in data["final_tts_text"]
        assert "pukul delapan lewat tiga puluh menit we i be" in data["final_tts_text"]
        assert data["g2p_ipa"]
        assert data["g2p_syllables"]
        assert len(data["ambiguous_resolutions"]) == 1
        assert data["ambiguous_resolutions"][0]["selected_sense"] == "apel_upacara"
        assert len(data["adapted_segments"]) == 1
