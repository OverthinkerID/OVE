from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

_NLP_DIR = Path(__file__).resolve().parents[3] / "engines" / "indonesian-nlp"
if str(_NLP_DIR) not in sys.path:
    sys.path.insert(0, str(_NLP_DIR))


def _load(name: str):
    spec = importlib.util.spec_from_file_location(f"ove_phase2_{name}", _NLP_DIR / f"{name}.py")
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"ove_phase2_{name}"] = mod
    spec.loader.exec_module(mod)
    return mod


_CLEANER = _load("text_cleaner")
_NUMBERS = _load("number_normalizer")
_ABBR = _load("abbreviation_resolver")
_NORM = _load("normalizer")


def test_module1_text_cleaner_unicode_punct_and_warnings() -> None:
    res = _CLEANER.clean_text("“Halo\u200b dunia!!!” — siap??")
    assert res.cleaned_text == '"Halo dunia!" , siap?'
    assert "zero_width_removed" in res.applied_rules
    assert "punctuation_collapsed" in res.applied_rules
    assert "dash_to_pause" in res.applied_rules

    # Valid email '@' must NOT trigger special symbol warning
    email_res = _CLEANER.clean_text("Kirim ke halo@overthinker.studio sekarang.")
    assert email_res.warnings == []


def test_module3_version_numbers_and_alphanumeric_codes() -> None:
    applied: list[str] = []
    ver = _NUMBERS.normalize_version_numbers("Rilis v2.1.0 dan versi 1.0.4-beta.", applied)
    assert "versi dua titik satu titik nol" in ver
    assert "versi satu titik nol titik empat beta" in ver

    # 1.000.000 must NOT be treated as a version number
    grouped = _NUMBERS.normalize_all_numbers("Anggaran 1.000.000 rupiah dan v0.1.9.", [])
    assert "satu juta rupiah" in grouped
    assert "versi nol titik satu titik sembilan" in grouped

    # Alphanumeric ID codes read per-character/digit
    code_res = _NUMBERS.normalize_id_numbers("Gunakan Kode A-104 dan ID 402.", [])
    assert "Kode A satu nol empat" in code_res
    assert "ID empat nol dua" in code_res


def test_module4_honorifics_and_abbreviations() -> None:
    applied: list[str] = []
    text = "Yth. Prof. Ir. Wayne, S.Kom., dr. Strange, dan Dr. Fate, hal. 5."
    out = _ABBR.resolve_abbreviations_and_acronyms(text, None, applied)
    assert "yang terhormat" in out.lower()
    assert "profesor" in out.lower()
    assert "insinyur" in out.lower()
    assert "Sarjana Komputer" in out
    assert "dokter Strange" in out
    assert "Doktor Fate" in out
    assert "halaman" in out.lower()


def test_module2_end_to_end_phase2_pipeline() -> None:
    res = _NORM.normalize_indonesian_text(
        "Rilis v2.1.0 tersedia untuk Yth. Prof. Wayne, harga Rp150.000,- pukul 08.00-10.00 WIB."
    )
    assert "versi dua titik satu titik nol" in res.normalized_text
    assert "seratus lima puluh ribu rupiah" in res.normalized_text
    assert "pukul delapan sampai pukul sepuluh we i be" in res.normalized_text
    assert "profesor" in res.normalized_text.lower()
