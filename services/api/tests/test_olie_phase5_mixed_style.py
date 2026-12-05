from __future__ import annotations

from fastapi.testclient import TestClient


def test_olie_phase5_mixed_language_overrides_and_style_detection() -> None:
    from engines.olie.core.mixed_language import resolve_foreign_and_proper_names
    from engines.olie.packs.indonesian.style_engine import detect_language_style

    # Without override, known loanword 'cloud' adapts to 'klaud'
    adapted = resolve_foreign_and_proper_names("Layanan cloud dan software berjalan lancar.")
    assert "klaud" in adapted.resolved_text
    assert "sofwer" in adapted.resolved_text

    # With explicit per-word language_override to en-US, 'cloud' stays 'cloud'
    overridden = resolve_foreign_and_proper_names(
        "Layanan cloud dan software berjalan lancar.",
        language_overrides={"cloud": "en-US"},
    )
    assert "cloud" in overridden.resolved_text
    assert "sofwer" in overridden.resolved_text
    assert any(
        t.token == "cloud" and t.category == "language_override" and t.language == "en-US"
        for t in overridden.tokens
    )

    news = detect_language_style("Pemirsa, wartawan kami melaporkan konferensi pers terkini.")
    assert news.detected_profile_id == "news_journalism"
    assert news.confidence >= 0.75

    casual = detect_language_style("Eh guys, gue lagi ngobrol santai banget nih sama kamu.")
    assert casual.detected_profile_id == "casual_conversation"


def test_olie_phase5_style_detect_endpoint_and_inspect_metadata(client: TestClient) -> None:
    res = client.post(
        "/api/v1/olie/style/detect",
        json={
            "text": "Penelitian teknologi neural dan algoritma dataset ini sangat presisi.",
            "language": "id-ID",
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["detected_profile_id"] == "science_technology"
    assert body["confidence"] >= 0.75

    insp = client.post(
        "/api/v1/olie/inspect",
        json={
            "text": "Hadirin yang terhormat, selamat pagi Bapak dan Ibu sekalian.",
            "language": "id-ID",
        },
    )
    assert insp.status_code == 200
    assert insp.json()["language_metadata"]["detected_style"]["detected_profile_id"] == (
        "formal_presentation"
    )
