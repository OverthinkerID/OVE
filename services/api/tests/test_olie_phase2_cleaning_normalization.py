from __future__ import annotations

from fastapi.testclient import TestClient


def test_olie_phase2_text_cleaning_modes_and_entity_detection() -> None:
    from engines.olie.core.text_cleaner import clean_text

    messy = (
        "• Halo\u200b   dunia ,,   kunjungi https://overthinker.studio "
        "atau halo@overthinker.studio 😊 !!"
    )

    conservative = clean_text(messy, mode="conservative")
    assert conservative.cleaning_mode == "conservative"
    assert conservative.original_text == messy
    assert "\u200b" not in conservative.cleaned_text
    assert "!!" in conservative.cleaned_text
    assert "https://overthinker.studio" in conservative.detected_urls
    assert "halo@overthinker.studio" in conservative.detected_emails
    assert len(conservative.detected_emojis) >= 1
    assert "invisible_or_nbsp_chars" in conservative.copy_paste_artifacts
    assert "bullet_symbols" in conservative.copy_paste_artifacts

    standard = clean_text(messy, mode="standard")
    assert standard.cleaning_mode == "standard"
    assert "!!" not in standard.cleaned_text
    assert ",," not in standard.cleaned_text
    assert "dunia," in standard.cleaned_text


def test_olie_phase2_contextual_normalization_and_api(client: TestClient) -> None:
    res = client.post(
        "/api/v1/olie/inspect",
        json={
            "text": (
                "Pada 3/4/2026, harga Rp25.000 naik 15% untuk 3/4 bagian seberat 15 kg; "
                "hubungi 0812-3456-7890 pukul 08.00-10.00 WIB atau halo@overthinker.studio "
                "tentang v0.3.0."
            ),
            "language": "id-ID",
        },
    )
    assert res.status_code == 200
    body = res.json()
    norm = body["normalized_text"]

    assert "tiga april dua ribu dua puluh enam" in norm.lower()
    assert "dua puluh lima ribu rupiah" in norm.lower()
    assert "lima belas persen" in norm.lower()
    assert "tiga per empat" in norm.lower()
    assert "lima belas kilogram" in norm.lower()
    assert "halo at overthinker dot studio" in norm.lower()
    assert body["language_metadata"]["detected_emails"] == ["halo@overthinker.studio"]
