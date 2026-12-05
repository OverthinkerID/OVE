from __future__ import annotations

from fastapi.testclient import TestClient


def test_phase05_direction_emotion_timeline_validation_and_persistence(
    client: TestClient,
) -> None:
    # 1. Validate a multi-cue emotion timeline (including out-of-order cues to verify sorting)
    val_res = client.post(
        "/api/v1/direction/timeline/validate",
        json={
            "model_slug": "voxcpm-2",
            "base_settings": {
                "style": "storytelling",
                "emotion": "calm",
                "pace": 1.0,
                "intensity": 0.5,
                "pause_ms": 250,
                "emphasis": "moderate",
            },
            "timeline_cues": [
                {
                    "cue_id": "cue_late",
                    "at_ms": 4000,
                    "segment_index": 2,
                    "emotion": "enthusiastic",
                    "speaking_rate": 1.12,
                    "note": "Klimaks adegan",
                },
                {
                    "cue_id": "cue_early",
                    "at_ms": 0,
                    "segment_index": 0,
                    "emotion": "suspenseful",
                    "intensity": 0.8,
                    "note": "Pembuka misterius",
                },
            ],
        },
    )
    assert val_res.status_code == 200, val_res.text
    plan = val_res.json()
    assert plan["cue_count"] == 2
    assert plan["cues"][0]["cue_id"] == "cue_early"
    assert plan["cues"][0]["emotion"] == "suspenseful"
    assert plan["cues"][1]["cue_id"] == "cue_late"
    assert plan["cues"][1]["emotion"] == "enthusiastic"
    assert plan["cues"][1]["speaking_rate"] == 1.12
    assert plan["unsupported_controls"] == []

    # 2. Persist timeline cues on a DirectionProfile via PUT /timeline
    prof = client.post(
        "/api/v1/direction/profiles",
        json={"name": "Timeline Dokumenter", "style": "documentary", "emotion": "calm"},
    ).json()

    saved = client.put(
        f"/api/v1/direction/profiles/{prof['id']}/timeline",
        json={
            "timeline_cues": [
                {
                    "cue_id": "c2",
                    "at_ms": 2500,
                    "segment_index": 1,
                    "emotion": "authoritative",
                    "pause_ms": 400,
                },
                {
                    "cue_id": "c1",
                    "at_ms": 0,
                    "segment_index": 0,
                    "emotion": "empathetic",
                },
            ]
        },
    )
    assert saved.status_code == 200, saved.text
    cues = saved.json()["timeline_cues"]
    assert len(cues) == 2
    assert cues[0]["cue_id"] == "c1"
    assert cues[1]["cue_id"] == "c2"
