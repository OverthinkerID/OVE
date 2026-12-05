from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

_ID_DIR = Path(__file__).resolve().parents[3] / "indonesian-nlp"
_SPEC = importlib.util.spec_from_file_location("ove_id_g2p", _ID_DIR / "g2p_id.py")
assert _SPEC is not None and _SPEC.loader is not None
_MOD = sys.modules.get("ove_id_g2p") or importlib.util.module_from_spec(_SPEC)
if "ove_id_g2p" not in sys.modules:
    sys.modules["ove_id_g2p"] = _MOD
    _SPEC.loader.exec_module(_MOD)

G2PResult = _MOD.G2PResult
G2PWordResult = _MOD.G2PWordResult
syllabify_indonesian = _MOD.syllabify_indonesian
text_to_phonemes = _MOD.text_to_phonemes
word_to_phonemes = _MOD.word_to_phonemes

__all__ = [
    "G2PResult",
    "G2PWordResult",
    "syllabify_indonesian",
    "text_to_phonemes",
    "word_to_phonemes",
]
