from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

_ID_DIR = Path(__file__).resolve().parents[2] / "indonesian-nlp"
_SPEC = importlib.util.spec_from_file_location("ove_id_context", _ID_DIR / "context_resolver.py")
assert _SPEC is not None and _SPEC.loader is not None
_MOD = sys.modules.get("ove_id_context") or importlib.util.module_from_spec(_SPEC)
if "ove_id_context" not in sys.modules:
    sys.modules["ove_id_context"] = _MOD
    _SPEC.loader.exec_module(_MOD)

AmbiguousResolution = _MOD.AmbiguousResolution
ContextResolutionResult = _MOD.ContextResolutionResult
resolve_context_and_ambiguity = _MOD.resolve_context_and_ambiguity

__all__ = [
    "AmbiguousResolution",
    "ContextResolutionResult",
    "resolve_context_and_ambiguity",
]
