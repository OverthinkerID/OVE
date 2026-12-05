from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import inspect


def test_olie_core_language_packs_and_versioned_contract() -> None:
    from engines.olie import (
        OLIE_PROCESSING_VERSION,
        OLIE_SCHEMA_VERSION,
        OLIEOutputContract,
        get_language_pack_registry,
        run_olie_pipeline,
    )

    registry = get_language_pack_registry()
    packs = registry.list_packs()
    codes = {p["language_code"]: p for p in packs}
    assert "id-ID" in codes
    assert codes["id-ID"]["status"] == "active"
    assert codes["id-ID"]["is_default"] is True
    assert "en-US" in codes
    assert codes["en-US"]["status"] == "planned"

    contract = run_olie_pipeline(
        "Pada tahun 2026, nilainya mencapai 15%.",
        language="id-ID",
        profile_id="documentary",
        model_slug="voxcpm-2",
    )
    assert isinstance(contract, OLIEOutputContract)
    assert contract.schema_version == OLIE_SCHEMA_VERSION
    assert contract.processing_version == OLIE_PROCESSING_VERSION
    assert contract.language == "id-ID"
    assert contract.original_text == "Pada tahun 2026, nilainya mencapai 15%."
    assert "dua ribu dua puluh enam" in contract.normalized_text
    assert "lima belas persen" in contract.normalized_text
    assert len(contract.segments) >= 1
    assert "ipa" in contract.phoneme_data
    assert contract.language_metadata["pack"] == "id-ID"
    assert "profile_id" in contract.prosody_metadata
    assert "min_disambiguation_confidence" in contract.confidence_scores
    assert isinstance(contract.review_required, bool)

    with pytest.raises(NotImplementedError):
        run_olie_pipeline("Hello world.", language="en-US")


def test_olie_api_endpoints_db_columns_and_nlp_alias(client: TestClient) -> None:
    # Verify DB migration 0004 columns on script_segments
    engine = client.app.state.db_manager.engine  # type: ignore[attr-defined]
    cols = {col["name"] for col in inspect(engine).get_columns("script_segments")}
    assert "olie_metadata" in cols
    assert "processing_version" in cols

    langs = client.get("/api/v1/olie/languages")
    assert langs.status_code == 200
    assert any(
        item["language_code"] == "id-ID" and item["status"] == "active" for item in langs.json()
    )

    profiles = client.get("/api/v1/olie/profiles?language=id-ID")
    assert profiles.status_code == 200
    assert len(profiles.json()) == 9

    inspect_res = client.post(
        "/api/v1/olie/inspect",
        json={
            "text": "Rp25.000 pada 2026 naik 15%.",
            "language": "id-ID",
            "profile_id": "documentary",
            "model_slug": "voxcpm-2",
        },
    )
    assert inspect_res.status_code == 200
    body = inspect_res.json()
    assert body["schema_version"] == "1.0"
    assert body["language"] == "id-ID"
    assert "dua puluh lima ribu rupiah" in body["normalized_text"]

    norm_res = client.post(
        "/api/v1/olie/normalize",
        json={"text": "Rp25.000 pada 2026.", "language": "id-ID"},
    )
    assert norm_res.status_code == 200
    assert "dua puluh lima ribu rupiah" in norm_res.json()["normalized_text"]

    # Planned language pack returns honest 501
    planned_res = client.post(
        "/api/v1/olie/inspect",
        json={"text": "Hello world.", "language": "en-US"},
    )
    assert planned_res.status_code == 501

    # Legacy /api/v1/nlp/normalize alias continues to work
    legacy_res = client.post(
        "/api/v1/nlp/normalize",
        json={"text": "Rp25.000 pada 2026.", "language": "id-ID"},
    )
    assert legacy_res.status_code == 200
    assert legacy_res.json()["normalized_text"] == norm_res.json()["normalized_text"]
