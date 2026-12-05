from __future__ import annotations

from fastapi.testclient import TestClient


def test_phase10_script_pipeline_uses_project_dictionary_and_preserves_raw_text(
    client: TestClient,
) -> None:
    proj = client.post(
        "/api/v1/projects",
        json={"title": "Uji NLP Naskah", "language": "id-ID"},
    ).json()
    project_id = proj["id"]

    # Add project-scoped verified pronunciation override
    rule = client.post(
        "/api/v1/pronunciation",
        json={
            "pattern": "Overthinker",
            "replacement": "Overtingker",
            "category": "brand",
            "source": "human_verified",
            "verification_status": "verified",
            "project_id": project_id,
            "language": "id-ID",
        },
    )
    assert rule.status_code == 201

    raw_text = "Tim Overthinker menguji download pukul 08.30 WIB."
    script = client.post(
        f"/api/v1/projects/{project_id}/scripts",
        json={"title": "Naskah Uji NLP", "raw_text": raw_text},
    )
    assert script.status_code == 201, script.text
    data = script.json()
    assert data["raw_text"] == raw_text
    assert "Overtingker" in data["normalized_text"]
    assert "daunlod" in data["normalized_text"]
    assert "delapan lewat tiga puluh menit we i be" in data["normalized_text"]
    assert data["segments"][0]["text"] == raw_text
    assert data["segments"][0]["normalized_text"] == data["normalized_text"]
