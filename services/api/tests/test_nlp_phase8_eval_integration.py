from __future__ import annotations

import importlib.util
import sys
import time
from pathlib import Path

import numpy as np
from database.schemas.models import GenerationJob
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.config import Settings
from app.main import create_app

REPO_ROOT = Path(__file__).resolve().parents[3]


def _load_eval_module():
    eval_path = REPO_ROOT / "engines" / "indonesian-nlp" / "evaluation.py"
    spec = importlib.util.spec_from_file_location("ove_id_eval_phase8", eval_path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules["ove_id_eval_phase8"] = mod
    spec.loader.exec_module(mod)
    return mod


def test_phase8_500_sentence_evaluation_baseline() -> None:
    eval_mod = _load_eval_module()
    dataset_path = REPO_ROOT / "tests" / "fixtures" / "indonesian_nlp_eval_500.json"
    assert dataset_path.exists()

    report = eval_mod.run_nlp_evaluation(dataset_path)
    assert report.total_cases >= 500
    for cat in (
        "numbers_symbols",
        "homographs_context",
        "abbreviations_acronyms",
        "foreign_proper_names",
        "long_form_mixed",
    ):
        assert cat in report.category_breakdown
        assert report.category_breakdown[cat]["total"] >= 100

    assert report.text_normalization_accuracy >= 0.98
    assert report.number_reading_accuracy >= 0.98
    assert report.homograph_resolution_accuracy >= 0.95
    assert report.pronunciation_accuracy >= 0.95
    assert report.segmentation_accuracy >= 0.95
    assert report.average_latency_ms < 50.0


def test_phase8_tts_generation_pipeline_integration(tmp_path: Path) -> None:
    app = create_app(Settings(data_dir=str(tmp_path / "OVE-Data")))
    with TestClient(app) as client:
        registry = app.state.model_registry
        adapter = registry.get_adapter("voxcpm-2")

        class _FakeTTSModel:
            class _Inner:
                sample_rate = 48000

            tts_model = _Inner()

            def generate(self, **_kwargs):
                t = np.linspace(0, 0.25, 12000, endpoint=False, dtype=np.float32)
                return 0.5 * np.sin(2 * np.pi * 220.0 * t)

        adapter._model = _FakeTTSModel()
        registry._states["voxcpm-2"].runtime_status = "loaded"
        registry._states["voxcpm-2"].active_device = "cpu"

        raw_text = "Pasukan mengikuti apel pagi pukul 08.30 WIB sebelum download dimulai."
        resp = client.post(
            "/api/v1/generations",
            json={
                "model_slug": "voxcpm-2",
                "text": raw_text,
                "normalize_indonesian": True,
                "profile_id": "movie_recap",
            },
        )
        assert resp.status_code == 202
        job_id = resp.json()["id"]

        final_job = None
        for _ in range(30):
            poll = client.get(f"/api/v1/jobs/{job_id}").json()
            if poll["status"] in ("completed", "failed"):
                final_job = poll
                break
            time.sleep(0.05)

        assert final_job is not None
        assert final_job["status"] == "completed"
        assert final_job["audio_asset_id"]

        with app.state.inference_manager.session_factory() as session:
            job = session.execute(
                select(GenerationJob).where(GenerationJob.id == job_id)
            ).scalar_one()
            payload = dict(job.request_payload or {})
            assert payload["raw_text"] == raw_text
            assert payload["text"] != raw_text
            assert "delapan lewat tiga puluh menit we i be" in payload["text"]
            assert "daunlod" in payload["text"]

            nlp_meta = payload.get("nlp_metadata")
            assert isinstance(nlp_meta, dict)
            assert nlp_meta["profile_id"] == "movie_recap"
            assert nlp_meta["g2p_ipa"]
            assert len(nlp_meta["ambiguous_resolutions"]) == 1
            assert nlp_meta["ambiguous_resolutions"][0]["selected_sense"] == "apel_upacara"
            assert len(nlp_meta["adapted_segments"]) == 1
            assert payload.get("voice_design_prompt")
