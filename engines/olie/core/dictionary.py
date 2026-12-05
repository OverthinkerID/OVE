from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

_ID_DIR = Path(__file__).resolve().parents[2] / "indonesian-nlp"
_SPEC = importlib.util.spec_from_file_location("ove_id_dict", _ID_DIR / "pronunciation_dict.py")
assert _SPEC is not None and _SPEC.loader is not None
_MOD = sys.modules.get("ove_id_dict") or importlib.util.module_from_spec(_SPEC)
if "ove_id_dict" not in sys.modules:
    sys.modules["ove_id_dict"] = _MOD
    _SPEC.loader.exec_module(_MOD)

PronunciationDictionary = _MOD.PronunciationDictionary
PronunciationEntry = _MOD.PronunciationEntry

__all__ = ["PronunciationDictionary", "PronunciationEntry"]
