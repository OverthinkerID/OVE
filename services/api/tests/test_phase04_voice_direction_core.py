from __future__ import annotations

from fastapi.testclient import TestClient


def test_phase04_direction_capabilities_emotion_and_profile_crud(client: TestClient) -> None:
    caps_res = client.get("/api/v1/direction/capabilities")
    assert caps_res.status_code == 200
    caps = caps_res.json()
    assert "documentary" in caps["styles"]
    assert "suspenseful" in caps["emotions"]
    assert "voxcpm-2" in caps["models"]

    # Validate emotion + speaking rate on voxcpm-2
    val_res = client.post(
        "/api/v1/direction/validate",
        json={
            "model_slug": "voxcpm-2",
            "settings": {
                "style": "cinematic",
                "emotion": "suspenseful",
                "pace": 0.92,
                "intensity": 0.8,
                "pause_ms": 300,
                "emphasis": "strong",
            },
        },
    )
    assert val_res.status_code == 200
    plan = val_res.json()
    assert plan["emotion"] == "suspenseful"
    assert "emotion:suspenseful" in plan["native_applied"]
    assert "suspenseful" in (plan["native_prompt"] or "")
    assert plan["unsupported_controls"] == []

    # Create a project and attach a DirectionProfile
    proj = client.post("/api/v1/projects", json={"title": "Proyek Arah Suara"}).json()
    created = client.post(
        "/api/v1/direction/profiles",
        json={
            "project_id": proj["id"],
            "name": "Trailer Tegang",
            "style": "cinematic",
            "emotion": "suspenseful",
            "speaking_rate": 0.95,
            "intensity": 0.85,
            "pause_ms": 350,
            "emphasis": "strong",
        },
    )
    assert created.status_code == 201, created.text
    prof = created.json()
    assert prof["project_id"] == proj["id"]
    assert prof["emotion"] == "suspenseful"
    assert prof["speaking_rate"] == 0.95

    listed = client.get(f"/api/v1/direction/profiles?project_id={proj['id']}")
    assert listed.status_code == 200
    assert len(listed.json()) == 1

    updated = client.patch(
        f"/api/v1/direction/profiles/{prof['id']}",
        json={"emotion": "authoritative", "speaking_rate": 1.05},
    )
    assert updated.status_code == 200
    assert updated.json()["emotion"] == "authoritative"
    assert updated.json()["speaking_rate"] == 1.05

    deleted = client.delete(f"/api/v1/direction/profiles/{prof['id']}")
    assert deleted.status_code == 204
