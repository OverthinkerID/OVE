from __future__ import annotations

from fastapi.testclient import TestClient


def test_olie_phase6_long_form_consistency_and_affected_segments() -> None:
    from engines.olie.core.long_form import (
        analyze_long_form_consistency,
        find_affected_segments,
    )

    segments = [
        {
            "id": "seg-1",
            "text": "Tim WayneCorp tiba di Jakarta.",
            "normalized_text": "Tim Wain Korp tiba di Jakarta.",
        },
        {
            "id": "seg-2",
            "text": "Laporan WayneCorp disahkan.",
            "normalized_text": "Laporan WayneCorp disahkan.",
        },
        {
            "id": "seg-3",
            "text": "Segmen belum diproses.",
            "normalized_text": None,
        },
    ]
    report = analyze_long_form_consistency(
        segments,
        dictionary_patterns=[{"pattern": "WayneCorp", "replacement": "Wain Korp"}],
    )
    assert report.total_segments == 3
    assert report.unprocessed_segment_ids == ["seg-3"]
    assert report.is_consistent is False
    assert len(report.inconsistencies) == 1
    assert report.inconsistencies[0].term == "waynecorp"
    assert set(report.inconsistencies[0].variants_found) == {"Wain Korp", "WayneCorp"}
    assert report.segment_links[0]["next_segment_id"] == "seg-2"
    assert report.segment_links[1]["previous_segment_id"] == "seg-1"

    affected = find_affected_segments(segments, "WayneCorp")
    assert affected == ["seg-1", "seg-2"]


def test_olie_phase6_script_consistency_and_affected_endpoints(client: TestClient) -> None:
    proj = client.post(
        "/api/v1/projects",
        json={"title": "Long-Form OLIE Test", "language": "id-ID"},
    )
    assert proj.status_code == 201
    project_id = proj.json()["id"]

    client.post(
        "/api/v1/pronunciation",
        json={
            "pattern": "StarLabs",
            "replacement": "Star Lebs",
            "category": "perusahaan",
            "project_id": project_id,
        },
    )

    script_res = client.post(
        f"/api/v1/projects/{project_id}/scripts",
        json={
            "title": "Episode 1",
            "raw_text": (
                "Riset StarLabs dimulai pagi ini.\n\n"
                "Tim di Magelang mencatat hasil kedua.\n\n"
                "Akhirnya StarLabs merilis laporan tahun 2026."
            ),
        },
    )
    assert script_res.status_code == 201
    script_id = script_res.json()["id"]

    cons = client.post(f"/api/v1/olie/scripts/{script_id}/consistency")
    assert cons.status_code == 200
    cons_body = cons.json()
    assert cons_body["total_segments"] == 3
    assert cons_body["is_consistent"] is True
    assert cons_body["unprocessed_segment_ids"] == []

    aff = client.post(
        f"/api/v1/olie/scripts/{script_id}/affected-segments",
        json={"pattern": "StarLabs"},
    )
    assert aff.status_code == 200
    aff_body = aff.json()
    assert aff_body["affected_count"] == 2
    assert len(aff_body["affected_segment_ids"]) == 2
