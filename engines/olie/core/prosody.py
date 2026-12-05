from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

_ID_DIR = Path(__file__).resolve().parents[2] / "indonesian-nlp"

_PSPEC = importlib.util.spec_from_file_location("ove_id_prosody", _ID_DIR / "prosody_planner.py")
assert _PSPEC is not None and _PSPEC.loader is not None
_PMOD = sys.modules.get("ove_id_prosody") or importlib.util.module_from_spec(_PSPEC)
if "ove_id_prosody" not in sys.modules:
    sys.modules["ove_id_prosody"] = _PMOD
    _PSPEC.loader.exec_module(_PMOD)

_ASPEC = importlib.util.spec_from_file_location("ove_id_tts_adapter", _ID_DIR / "tts_adapter.py")
assert _ASPEC is not None and _ASPEC.loader is not None
_AMOD = sys.modules.get("ove_id_tts_adapter") or importlib.util.module_from_spec(_ASPEC)
if "ove_id_tts_adapter" not in sys.modules:
    sys.modules["ove_id_tts_adapter"] = _AMOD
    _ASPEC.loader.exec_module(_AMOD)

CONTENT_PROFILES = _PMOD.CONTENT_PROFILES
ContentProfile = _PMOD.ContentProfile
ProsodyInstruction = _PMOD.ProsodyInstruction
ProsodyPlan = _PMOD.ProsodyPlan
get_content_profile = _PMOD.get_content_profile
plan_prosody = _PMOD.plan_prosody
adapt_for_tts_model = _AMOD.adapt_for_tts_model

__all__ = [
    "CONTENT_PROFILES",
    "ContentProfile",
    "ProsodyInstruction",
    "ProsodyPlan",
    "adapt_for_tts_model",
    "get_content_profile",
    "plan_prosody",
]
