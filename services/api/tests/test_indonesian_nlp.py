from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

from fastapi.testclient import TestClient

_NORMALIZER_PATH = (
    Path(__file__).resolve().parents[3] / "engines" / "indonesian-nlp" / "normalizer.py"
)
_SPEC = importlib.util.spec_from_file_location("ove_id_normalizer_test", _NORMALIZER_PATH)
assert _SPEC is not None and _SPEC.loader is not None
_MOD = importlib.util.module_from_spec(_SPEC)
sys.modules["ove_id_normalizer_test"] = _MOD
_SPEC.loader.exec_module(_MOD)

normalize_indonesian_text = _MOD.normalize_indonesian_text
segment_paragraphs = _MOD.segment_paragraphs
segment_sentences = _MOD.segment_sentences


def test_currency_and_number_conversion() -> None:
    res = normalize_indonesian_text("Rp150.000")
    assert res.normalized_text == "seratus lima puluh ribu rupiah"

    res_scale = normalize_indonesian_text("Total dana Rp 1,5 juta untuk 25 peserta.")
    assert "satu koma lima juta rupiah" in res_scale.normalized_text
    assert "dua puluh lima peserta." in res_scale.normalized_text


def test_date_and_time_conversion() -> None:
    res = normalize_indonesian_text("17 Agustus 1945")
    assert res.normalized_text == "tujuh belas Agustus seribu sembilan ratus empat puluh lima"

    res_num = normalize_indonesian_text("Rapat tanggal 17-08-1945 pukul 08.30 WIB.")
    assert "tujuh belas Agustus seribu sembilan ratus empat puluh lima" in res_num.normalized_text
    assert "pukul delapan lewat tiga puluh menit we i be." in res_num.normalized_text
    assert "pukul pukul" not in res_num.normalized_text


def test_acronyms_abbreviations_and_foreign_terms() -> None:
    res = normalize_indonesian_text("JLA dan GCPD membahas software baru, dll.")
    assert "je el a" in res.normalized_text
    assert "ge ce pe de" in res.normalized_text
    assert "sofwer" in res.normalized_text
    assert "dan lain-lain" in res.normalized_text


def test_context_aware_guards_for_phone_ids_and_decimals() -> None:
    # Phone numbers must NOT become millions/currency
    phone_res = normalize_indonesian_text("Hubungi 0812-3456-7890.")
    assert "juta" not in phone_res.normalized_text
    assert "rupiah" not in phone_res.normalized_text
    assert "nol delapan satu dua" in phone_res.normalized_text

    # NIK / long IDs must NOT become trillions
    nik_res = normalize_indonesian_text("NIK 3271012345670001 terdaftar.")
    assert "triliun" not in nik_res.normalized_text
    assert "tiga dua tujuh satu" in nik_res.normalized_text

    # Decimals must NOT become years
    dec_res = normalize_indonesian_text("Nilai pi adalah 3.14.")
    assert dec_res.normalized_text == "Nilai pi adalah tiga koma satu empat."

    # Lowercase words containing acronym substrings must NOT be expanded
    word_res = normalize_indonesian_text("Hari ini kita mulai.")
    assert word_res.normalized_text == "Hari ini kita mulai."


def test_sentence_and_paragraph_segmentation_preserves_punctuation() -> None:
    text = (
        "Dr. Budi tinggal di Jl. Merdeka No. 5. Harga tiket Rp150.000!\n\n"
        "Apakah acara dimulai pukul 08.30 WIB?"
    )
    paragraphs = segment_paragraphs(text)
    assert len(paragraphs) == 2

    sentences = segment_sentences(text)
    assert len(sentences) == 3
    assert sentences[0].startswith("Dr. Budi")
    assert sentences[1] == "Harga tiket Rp150.000!"
    assert sentences[2] == "Apakah acara dimulai pukul 08.30 WIB?"


def test_custom_dictionary_api_and_regression(client: TestClient) -> None:
    # Add custom pronunciation rule
    rule_res = client.post(
        "/api/v1/pronunciation",
        json={
            "pattern": "OVE",
            "replacement": "overthinker voice engine",
            "rule_type": "acronym",
        },
    )
    assert rule_res.status_code == 201
    rule_id = rule_res.json()["id"]

    norm_res = client.post(
        "/api/v1/nlp/normalize",
        json={"text": "Tim OVE merilis fitur Rp150.000 pada 17 Agustus 1945."},
    )
    assert norm_res.status_code == 200
    data = norm_res.json()
    assert "overthinker voice engine" in data["normalized_text"]
    assert "seratus lima puluh ribu rupiah" in data["normalized_text"]
    assert "seribu sembilan ratus empat puluh lima" in data["normalized_text"]

    # Delete custom rule and confirm it is no longer applied
    del_res = client.delete(f"/api/v1/pronunciation/{rule_id}")
    assert del_res.status_code == 204
    after_res = client.post("/api/v1/nlp/normalize", json={"text": "Tim OVE."})
    assert "overthinker voice engine" not in after_res.json()["normalized_text"]
