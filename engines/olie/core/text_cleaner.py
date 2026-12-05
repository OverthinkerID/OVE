from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from typing import Any

_ID_DIR = Path(__file__).resolve().parents[2] / "indonesian-nlp"
_SPEC = importlib.util.spec_from_file_location("ove_id_text_cleaner", _ID_DIR / "text_cleaner.py")
assert _SPEC is not None and _SPEC.loader is not None
_MOD = sys.modules.get("ove_id_text_cleaner") or importlib.util.module_from_spec(_SPEC)
if "ove_id_text_cleaner" not in sys.modules:
    sys.modules["ove_id_text_cleaner"] = _MOD
    _SPEC.loader.exec_module(_MOD)

TextCleanerResult = _MOD.TextCleanerResult
clean_text = _MOD.clean_text
validate_text_for_tts = _MOD.validate_text_for_tts

__all__ = ["TextCleanerResult", "clean_text", "validate_text_for_tts"]


def inspect_cleaning(text: str, mode: str = "standard") -> dict[str, Any]:
    return dict(clean_text(text, mode=mode).to_dict())
