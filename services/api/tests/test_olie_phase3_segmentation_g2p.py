from __future__ import annotations

from fastapi.testclient import TestClient


def test_olie_phase3_segmentation_links_and_name_protection() -> None:
    from engines.olie.core.segmentation import plan_long_form_segments, split_breath_friendly

    text = (
        "Pada pagi hari, Dr. Budi Santoso berangkat ke Jakarta Selatan bersama tim riset "
        "untuk meninjau proyek strategis nasional.\n\n"
        "Setelah itu, laporan lengkap diserahkan kepada Prof. Andi Wijaya."
    )
    segments = plan_long_form_segments(text, max_chars_per_breath=75, mode="semantic")
    assert len(segments) == 2
    assert segments[0].previous_segment_id is None
    assert segments[0].next_segment_id == segments[1].segment_id
    assert segments[1].previous_segment_id == segments[0].segment_id
    assert segments[1].next_segment_id is None
    assert len(segments[0].clause_boundaries) >= 2

    # Ensure multi-word title+name is never broken mid-name across chunks
    chunks = split_breath_friendly(
        "Hari ini Dr. Budi Santoso mempresentasikan laporan riset terbaru.", max_chars=28
    )
    assert any("Dr. Budi Santoso" in c for c in chunks)


def test_olie_phase3_indonesian_g2p_diphthongs_digraphs_and_api(client: TestClient) -> None:
    from engines.olie.packs.indonesian.g2p import text_to_phonemes, word_to_phonemes

    pandai = word_to_phonemes("pandai")
    assert pandai.syllables == ["pan", "dai"]
    assert "aɪ̯" in pandai.ipa
    assert pandai.diphthongs == ["ai"]

    pulau = word_to_phonemes("pulau")
    assert pulau.syllables == ["pu", "lau"]
    assert "aʊ̯" in pulau.ipa
    assert pulau.diphthongs == ["au"]

    # Hiatus word 'air' / 'lain' must NOT be treated as a single diphthong
    lain = word_to_phonemes("lain")
    assert lain.syllables == ["la", "in"]
    assert lain.diphthongs == []

    # Digraphs, pepet/taling, and glottal stop
    g2p = text_to_phonemes("bebek makan tempe di dekat bapak khusus syarat nyanyi")
    assert "e" in g2p.ipa_text
    assert "ə" in g2p.ipa_text
    assert "ʔ" in g2p.ipa_text
    assert "x" in g2p.ipa_text
    assert "ʃ" in g2p.ipa_text
    assert "ɲ" in g2p.ipa_text

    res = client.post(
        "/api/v1/olie/g2p",
        json={"text": "pandai di pulau khusus syarat", "language": "id-ID"},
    )
    assert res.status_code == 200
    body = res.json()
    assert "aɪ̯" in body["ipa_text"]
    assert "aʊ̯" in body["ipa_text"]
