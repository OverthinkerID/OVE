from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

_NLP_DIR = Path(__file__).resolve().parents[3] / "engines" / "indonesian-nlp"
if str(_NLP_DIR) not in sys.path:
    sys.path.insert(0, str(_NLP_DIR))


def _load(name: str):
    spec = importlib.util.spec_from_file_location(f"ove_phase5_{name}", _NLP_DIR / f"{name}.py")
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"ove_phase5_{name}"] = mod
    spec.loader.exec_module(mod)
    return mod


_FOREIGN = _load("foreign_resolver")
_DICT = _load("pronunciation_dict")


def test_module8_mixed_language_and_proper_names() -> None:
    res = _FOREIGN.resolve_foreign_and_proper_names(
        "Bruce Wayne merilis update software podcast dan backup ke cloud."
    )
    assert "Bruce" in res.proper_names
    assert "Wayne" in res.proper_names
    assert "apdet" in res.resolved_text
    assert "sofwer" in res.resolved_text
    assert "podkes" in res.resolved_text
    assert "bekap" in res.resolved_text
    assert "klaud" in res.resolved_text


def test_module8_unknown_foreign_flagged_not_mangled_and_id_false_positives_safe() -> None:
    # Indonesian words ending in -ing like "penting" must NOT be flagged as foreign
    res = _FOREIGN.resolve_foreign_and_proper_names(
        "Hal penting ini menggunakan quantum throughput."
    )
    assert "penting" not in res.unknown_foreign_tokens
    assert "quantum" in res.unknown_foreign_tokens
    assert "throughput" in res.unknown_foreign_tokens
    assert "quantum throughput" in res.resolved_text


def test_module8_dictionary_override_for_proper_name() -> None:
    d = _DICT.PronunciationDictionary(
        [
            _DICT.PronunciationEntry(
                pattern="Wayne",
                replacement="Wein",
                category="nama_orang",
                verification_status="verified",
            )
        ]
    )
    res = _FOREIGN.resolve_foreign_and_proper_names("Wayne di Gotham.", dictionary=d)
    assert res.resolved_text == "Wein di Gotham."
    assert "Gotham" in res.proper_names
