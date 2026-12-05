from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient


def test_olie_phase7_regional_profiles_honesty_and_2500_benchmark(client: TestClient) -> None:
    reg_res = client.get("/api/v1/olie/regional-profiles?model_slug=voxcpm-2")
    assert reg_res.status_code == 200
    profiles = {p["id"]: p for p in reg_res.json()}
    assert profiles["id-ID-standard"]["native_accent_supported"] is True
    assert profiles["id-ID-jawa"]["native_accent_supported"] is False
    assert profiles["id-ID-jawa"]["preserves_cloned_voice_identity"] is True
    assert profiles["id-ID-jawa"]["lexical_and_prosody_hint_supported"] is True

    # Verify 2500-case benchmark dataset directly and via API
    repo_root = Path(__file__).resolve().parents[3]
    assert (repo_root / "tests" / "fixtures" / "olie_eval_2500.json").exists()

    eval_res = client.post("/api/v1/olie/evaluation/run?dataset=2500")
    assert eval_res.status_code == 200
    report = eval_res.json()
    assert report["total_cases"] == 2500
    assert report["passed_cases"] == 2500
    assert report["normalization_accuracy"] == 1.0
    assert report["homograph_accuracy"] == 1.0
    assert report["phonetic_accuracy"] == 1.0
    assert report["segmentation_accuracy"] == 1.0
    assert len(report["category_breakdown"]) == 8


def test_olie_phase7_feedback_persists_rule_and_audit_log(client: TestClient) -> None:
    fb = client.post(
        "/api/v1/olie/feedback",
        json={
            "pattern": "Metropolis",
            "replacement": "Me-tro-po-lis",
            "category": "nama_tempat",
            "notes": "Koreksi operator",
        },
    )
    assert fb.status_code == 201
    fb_body = fb.json()
    assert fb_body["source"] == "human_feedback"

    # Rule immediately takes effect in OLIE pipeline
    insp = client.post(
        "/api/v1/olie/inspect",
        json={"text": "Kota Metropolis sangat ramai.", "language": "id-ID"},
    )
    assert insp.status_code == 200
    assert "Me-tro-po-lis" in insp.json()["final_tts_text"]

    logs = client.get("/api/v1/system/audit-logs?limit=15").json()
    assert any(log["action"] == "olie.feedback_recorded" for log in logs)
