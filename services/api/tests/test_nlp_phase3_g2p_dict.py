from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

_NLP_DIR = Path(__file__).resolve().parents[3] / "engines" / "indonesian-nlp"
if str(_NLP_DIR) not in sys.path:
    sys.path.insert(0, str(_NLP_DIR))


def _load(name: str):
    spec = importlib.util.spec_from_file_location(f"ove_phase3_{name}", _NLP_DIR / f"{name}.py")
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"ove_phase3_{name}"] = mod
    spec.loader.exec_module(mod)
    return mod


_DICT = _load("pronunciation_dict")
_G2P = _load("g2p_id")


def test_module5_pronunciation_dict_project_override_variants_and_io() -> None:
    d = _DICT.PronunciationDictionary()
    d.add_or_update(
        _DICT.PronunciationEntry(
            pattern="Wayne",
            replacement="Wein",
            category="nama_orang",
            variants=["Wein", "Weyn"],
            verification_status="verified",
        )
    )
    # Per-project override takes precedence over global
    d.add_or_update(
        _DICT.PronunciationEntry(
            pattern="Wayne",
            replacement="Weyn",
            category="nama_orang",
            project_id="proj-1",
            verification_status="verified",
        )
    )
    # Unverified rule must NOT be applied automatically
    d.add_or_update(
        _DICT.PronunciationEntry(
            pattern="Gotham",
            replacement="Go Tham Unverified",
            verification_status="pending",
        )
    )

    assert d.apply_to_text("Wayne di Gotham.") == "Wein di Gotham."
    assert d.apply_to_text("Wayne di Gotham.", project_id="proj-1") == "Weyn di Gotham."

    # Context-aware pronunciation entry
    d.add_or_update(
        _DICT.PronunciationEntry(
            pattern="apel",
            replacement="a-pəl",
            category="homograf",
            context_after=["pagi", "siang"],
            verification_status="verified",
        )
    )
    assert "a-pəl pagi" in d.apply_to_text("Peserta mengikuti apel pagi.")
    assert "apel merah" in d.apply_to_text("Saya makan apel merah.")

    # JSON & CSV roundtrip
    as_json = d.export_json()
    reloaded_json = _DICT.PronunciationDictionary.import_json(as_json)
    assert reloaded_json.lookup("Wayne", project_id="proj-1").replacement == "Weyn"

    as_csv = d.export_csv()
    reloaded_csv = _DICT.PronunciationDictionary.import_csv(as_csv)
    assert reloaded_csv.lookup("apel", right_context="pagi").replacement == "a-pəl"


def test_module6_g2p_pepet_taling_digraphs_glottal_and_syllables() -> None:
    # E pepet vs E taling
    bebek = _G2P.word_to_phonemes("bebek")
    assert bebek.e_vowel_type == "taling"
    assert "e" in bebek.ipa and "ə" not in bebek.ipa

    benar = _G2P.word_to_phonemes("benar")
    assert benar.e_vowel_type == "pepet"
    assert "ə" in benar.ipa

    # Digraphs ng, ny, sy, kh
    syarat = _G2P.word_to_phonemes("syarat")
    assert "ʃ" in syarat.ipa
    nyanyi = _G2P.word_to_phonemes("nyanyi")
    assert "ɲ" in nyanyi.ipa
    khusus = _G2P.word_to_phonemes("khusus")
    assert "x" in khusus.ipa
    bangun = _G2P.word_to_phonemes("bangun")
    assert "ŋ" in bangun.ipa

    # Glottal stop on native final -k vs retained /k/ on loanwords
    tidak = _G2P.word_to_phonemes("tidak")
    assert tidak.has_glottal_stop is True
    assert tidak.ipa.endswith("ʔ")

    musik = _G2P.word_to_phonemes("musik")
    assert musik.has_glottal_stop is False
    assert musik.ipa.endswith("k")

    # Syllabification
    assert _G2P.syllabify_indonesian("mengapa") == ["me", "nga", "pa"]
    assert _G2P.syllabify_indonesian("indonesia") == ["in", "do", "ne", "si", "a"]

    sent = _G2P.text_to_phonemes("Anak itu tidak suka musik.")
    assert "ʔ" in sent.ipa_text
    assert sent.ipa_text.endswith("k.")
