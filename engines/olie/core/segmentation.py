from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

_ID_DIR = Path(__file__).resolve().parents[2] / "indonesian-nlp"
_SPEC = importlib.util.spec_from_file_location("ove_id_segmentation", _ID_DIR / "segmentation.py")
assert _SPEC is not None and _SPEC.loader is not None
_MOD = sys.modules.get("ove_id_segmentation") or importlib.util.module_from_spec(_SPEC)
if "ove_id_segmentation" not in sys.modules:
    sys.modules["ove_id_segmentation"] = _MOD
    _SPEC.loader.exec_module(_MOD)

BreathSegment = _MOD.BreathSegment
segment_paragraphs = _MOD.segment_paragraphs
segment_sentences = _MOD.segment_sentences
split_phrase_groups = _MOD.split_phrase_groups
split_breath_friendly = _MOD.split_breath_friendly
plan_long_form_segments = _MOD.plan_long_form_segments

__all__ = [
    "BreathSegment",
    "plan_long_form_segments",
    "segment_paragraphs",
    "segment_sentences",
    "split_breath_friendly",
    "split_phrase_groups",
]
