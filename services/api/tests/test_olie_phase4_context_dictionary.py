from __future__ import annotations

from fastapi.testclient import TestClient


def test_olie_phase4_contextual_homographs_and_low_confidence_abstention() -> None:
    from engines.olie.core.context import resolve_context_and_ambiguity

    kota = resolve_context_and_ambiguity("Kami berangkat menuju Kota Serang besok pagi.")
    assert kota.resolutions[0].selected_sense == "serang_kota"
    assert kota.resolutions[0].needs_review is False

    aksi = resolve_context_and_ambiguity("Pasukan musuh siap serang markas pertahanan.")
    assert aksi.resolutions[0].selected_sense == "serang_aksi"
    assert aksi.resolutions[0].needs_review is False

    sedan_mobil = resolve_context_and_ambiguity("Dia mengendarai mobil sedan hitam.")
    assert sedan_mobil.resolutions[0].selected_sense == "sedan_mobil"

    # Low-confidence ambiguous sentence must abstain and flag for user review
    ambiguous = resolve_context_and_ambiguity("Tentang serang tersebut.")
    assert len(ambiguous.flagged_for_review) == 1
    assert ambiguous.flagged_for_review[0].needs_review is True
    assert ambiguous.flagged_for_review[0].layer_used == "abstained"


def test_olie_phase4_dictionary_crud_search_project_override_and_test_endpoint(
    client: TestClient,
) -> None:
    # 1. Create global rule
    g_res = client.post(
        "/api/v1/pronunciation",
        json={
            "pattern": "WayneCorp",
            "replacement": "Weyn Korp",
            "category": "perusahaan",
            "language": "id-ID",
            "verification_status": "verified",
        },
    )
    assert g_res.status_code == 201
    rule_id = g_res.json()["id"]

    # 2. Edit rule via PATCH
    patch_res = client.patch(
        f"/api/v1/pronunciation/{rule_id}",
        json={"replacement": "Wain Korp", "notes": "Updated via OLIE Phase 4"},
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["replacement"] == "Wain Korp"
    assert patch_res.json()["notes"] == "Updated via OLIE Phase 4"

    # 3. Search & filter
    search_res = client.get("/api/v1/pronunciation?q=Wayne&category=perusahaan")
    assert search_res.status_code == 200
    assert len(search_res.json()) == 1
    assert search_res.json()[0]["id"] == rule_id

    # 4. Test pronunciation endpoint
    test_res = client.post(
        "/api/v1/pronunciation/test",
        json={"text": "Laporan WayneCorp tahun 2026.", "language": "id-ID"},
    )
    assert test_res.status_code == 200
    body = test_res.json()
    assert "Wain Korp" in body["final_tts_text"]
    assert "dua ribu dua puluh enam" in body["final_tts_text"]
    assert body["schema_version"] == "1.0"
