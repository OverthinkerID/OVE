from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

_NLP_DIR = Path(__file__).resolve().parents[3] / "engines" / "indonesian-nlp"
if str(_NLP_DIR) not in sys.path:
    sys.path.insert(0, str(_NLP_DIR))


def _load(name: str):
    spec = importlib.util.spec_from_file_location(f"ove_phase6_{name}", _NLP_DIR / f"{name}.py")
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"ove_phase6_{name}"] = mod
    spec.loader.exec_module(mod)
    return mod


_SEG = _load("segmentation")
_PROSODY = _load("prosody_planner")
_ADAPTER = _load("tts_adapter")


def test_module9_breath_friendly_segmentation_preserves_all_words() -> None:
    long_sent = (
        "Pada awal penyelidikan tim menemukan dokumen lama yang tersimpan rapi, "
        "sedangkan saksi kunci belum bersedia memberikan keterangan resmi kepada "
        "publik karena situasi masih belum sepenuhnya kondusif."
    )
    chunks = _SEG.split_breath_friendly(long_sent, max_chars=90)
    assert len(chunks) >= 2
    assert all(len(c) <= 90 for c in chunks)
    # No words lost or altered
    assert " ".join(chunks).split() == long_sent.split()


def test_module10_nine_content_profiles_and_prosody_plan() -> None:
    assert len(_PROSODY.CONTENT_PROFILES) == 9
    expected_profiles = {
        "documentary",
        "cinematic_storytelling",
        "movie_recap",
        "news_journalism",
        "educational",
        "casual_conversation",
        "formal_presentation",
        "historical_narration",
        "science_technology",
    }
    assert set(_PROSODY.CONTENT_PROFILES.keys()) == expected_profiles

    text = 'Apakah sistem ini siap?\n\nPastikan semua unit "ALPHA" aktif!'
    plan = _PROSODY.plan_prosody(text, profile_id="movie_recap")
    assert plan.profile_id == "movie_recap"
    assert len(plan.instructions) == 2
    assert plan.instructions[0].question_intonation == "rising"
    assert plan.instructions[0].paragraph_boundary is True
    assert plan.instructions[1].exclamation_emphasis == "high"
    assert "ALPHA" in plan.instructions[1].emphasis_hints


def test_module11_tts_capability_adapter_honesty() -> None:
    plan = _PROSODY.plan_prosody("Apakah sistem ini siap?", profile_id="documentary")
    adapted = _ADAPTER.adapt_for_tts_model(
        segment_id=plan.instructions[0].segment_id,
        original_text=plan.instructions[0].original_text,
        processed_text="Apakah sistem ini siap?",
        instruction=plan.instructions[0],
        model_slug="voxcpm-2",
        profile_id="documentary",
    )
    assert adapted.native_style_prompt is not None
    assert "narrative_delivery_hints" in adapted.supported_prosody
    # VoxCPM 2 does not have explicit pitch contour control -> must be reported honestly
    assert any("question pitch contour" in u for u in adapted.unsupported_prosody)
