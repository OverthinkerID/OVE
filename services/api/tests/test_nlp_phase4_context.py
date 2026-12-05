from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

_NLP_DIR = Path(__file__).resolve().parents[3] / "engines" / "indonesian-nlp"
if str(_NLP_DIR) not in sys.path:
    sys.path.insert(0, str(_NLP_DIR))


def _load(name: str):
    spec = importlib.util.spec_from_file_location(f"ove_phase4_{name}", _NLP_DIR / f"{name}.py")
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"ove_phase4_{name}"] = mod
    spec.loader.exec_module(mod)
    return mod


_CTX = _load("context_resolver")
_DICT = _load("pronunciation_dict")


def test_module7_homograph_context_resolution() -> None:
    # Apel merah (buah) vs apel pagi (upacara)
    r1 = _CTX.resolve_context_and_ambiguity("Saya makan buah apel merah.")
    assert r1.resolutions[0].selected_sense == "apel_buah"
    assert r1.resolutions[0].ipa_hint == "a.pəl"
    assert r1.flagged_for_review == []

    r2 = _CTX.resolve_context_and_ambiguity("Peserta mengikuti upacara apel pagi.")
    assert r2.resolutions[0].selected_sense == "apel_upacara"
    assert r2.resolutions[0].ipa_hint == "a.pel"

    # Saya tahu vs tahu bulat
    r3 = _CTX.resolve_context_and_ambiguity("Saya tidak tahu bahwa dia datang.")
    assert r3.resolutions[0].selected_sense == "tahu_mengerti"

    r4 = _CTX.resolve_context_and_ambiguity("Pedagang itu menjual tahu bulat.")
    assert r4.resolutions[0].selected_sense == "tahu_makanan"

    # Mental baja vs bola mental
    r5 = _CTX.resolve_context_and_ambiguity("Kondisi mental baja sangat penting.")
    assert r5.resolutions[0].selected_sense == "mental_psikis"

    r6 = _CTX.resolve_context_and_ambiguity("Bola itu langsung mental jauh.")
    assert r6.resolutions[0].selected_sense == "mental_terpental"


def test_module7_low_confidence_abstains_and_flags_for_review() -> None:
    # Insufficient context around ambiguous word "apel" -> must abstain and preserve text
    amb = _CTX.resolve_context_and_ambiguity("Apel itu ada di sana.")
    assert amb.resolved_text == "Apel itu ada di sana."
    assert len(amb.flagged_for_review) == 1
    assert amb.flagged_for_review[0].layer_used == "abstained"
    assert amb.flagged_for_review[0].needs_review is True


def test_module7_human_override_layer_takes_priority() -> None:
    d = _DICT.PronunciationDictionary(
        [
            _DICT.PronunciationEntry(
                pattern="teras",
                replacement="tə-ras",
                context_before=["pejabat"],
                category="homograf",
                verification_status="verified",
            )
        ]
    )
    res = _CTX.resolve_context_and_ambiguity("Para pejabat teras berkumpul.", dictionary=d)
    assert res.resolved_text == "Para pejabat tə-ras berkumpul."
    assert res.resolutions[0].layer_used == "human_override"
    assert res.resolutions[0].confidence == 1.0
