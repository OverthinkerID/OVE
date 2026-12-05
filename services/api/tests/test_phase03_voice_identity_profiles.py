from __future__ import annotations

import io

import numpy as np
import soundfile as sf
from fastapi.testclient import TestClient


def _encode_wav(freq_hz: float, duration_s: float = 2.5) -> bytes:
    sr = 24000
    t = np.linspace(0, duration_s, int(duration_s * sr), endpoint=False, dtype=np.float32)
    envelope = np.where((t % 1.0) < 0.72, 1.0, 0.01).astype(np.float32)
    wave = (envelope * 0.35 * np.sin(2 * np.pi * freq_hz * t)).astype(np.float32)
    buf = io.BytesIO()
    sf.write(buf, wave, sr, format="WAV")
    return buf.getvalue()


def test_phase03_voice_archive_unarchive_and_multi_reference_management(
    client: TestClient,
) -> None:
    wav_1 = _encode_wav(160.0)
    wav_2 = _encode_wav(220.0)

    created = client.post(
        "/api/v1/voices",
        files={"file": ("ref1.wav", wav_1, "audio/wav")},
        data={
            "name": "Profil Multi-Ref",
            "category": "Documentary",
            "language": "id-ID",
            "model_slug": "voxcpm-2",
            "consent_status": "authorized",
            "transcript": "Referensi pertama.",
        },
    )
    assert created.status_code == 201
    voice_id = created.json()["id"]
    first_ref_id = created.json()["references"][0]["id"]
    assert created.json()["references"][0]["is_primary"] is True

    # Add a second reference audio clip
    added = client.post(
        f"/api/v1/voices/{voice_id}/references",
        files={"file": ("ref2.wav", wav_2, "audio/wav")},
        data={"transcript": "Referensi kedua.", "set_primary": "false"},
    )
    assert added.status_code == 201, added.text
    refs = added.json()["references"]
    assert len(refs) == 2
    second_ref = next(r for r in refs if r["id"] != first_ref_id)
    assert second_ref["is_primary"] is False

    # Promote second reference to primary
    promoted = client.patch(f"/api/v1/voices/{voice_id}/references/{second_ref['id']}/primary")
    assert promoted.status_code == 200
    promoted_refs = promoted.json()["references"]
    assert next(r for r in promoted_refs if r["id"] == second_ref["id"])["is_primary"] is True
    assert next(r for r in promoted_refs if r["id"] == first_ref_id)["is_primary"] is False

    # Stream primary reference and query specific ref_id
    assert client.get(f"/api/v1/voices/{voice_id}/reference").status_code == 200
    assert (
        client.get(f"/api/v1/voices/{voice_id}/reference?ref_id={first_ref_id}").status_code == 200
    )

    # Delete non-primary reference succeeds
    del_ref = client.delete(f"/api/v1/voices/{voice_id}/references/{first_ref_id}")
    assert del_ref.status_code == 204

    # Deleting the sole remaining reference must be blocked (409 Conflict)
    del_last = client.delete(f"/api/v1/voices/{voice_id}/references/{second_ref['id']}")
    assert del_last.status_code == 409

    # Archive & unarchive voice profile
    archived = client.patch(f"/api/v1/voices/{voice_id}", json={"is_archived": True})
    assert archived.status_code == 200
    assert archived.json()["is_archived"] is True

    active_list = client.get("/api/v1/voices").json()
    assert all(v["id"] != voice_id for v in active_list)

    all_list = client.get("/api/v1/voices?include_archived=true").json()
    assert any(v["id"] == voice_id for v in all_list)

    unarchived = client.patch(f"/api/v1/voices/{voice_id}", json={"is_archived": False})
    assert unarchived.status_code == 200
    assert unarchived.json()["is_archived"] is False
