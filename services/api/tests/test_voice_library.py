from __future__ import annotations

import io

import numpy as np
import soundfile as sf
from fastapi.testclient import TestClient


def _make_wav() -> bytes:
    sr = 16000
    t = np.linspace(0, 2.0, sr * 2, endpoint=False, dtype=np.float32)
    wave = 0.25 * np.sin(2 * np.pi * 220.0 * t)
    buf = io.BytesIO()
    sf.write(buf, wave, sr, format="WAV", subtype="PCM_16")
    return buf.getvalue()


def test_voice_library_search_filter_edit_compatibility_and_delete(client: TestClient) -> None:
    wav_bytes = _make_wav()

    # Create 2 profiles in different languages and categories
    res_id = client.post(
        "/api/v1/voices",
        files={"file": ("id_voice.wav", wav_bytes, "audio/wav")},
        data={
            "name": "Budi Nusantara",
            "category": "Documentary",
            "language": "id-ID",
            "model_slug": "voxcpm-2",
            "consent_status": "authorized",
        },
    )
    assert res_id.status_code == 201
    id_voice = res_id.json()
    assert id_voice["is_model_compatible"] is True

    res_en = client.post(
        "/api/v1/voices",
        files={"file": ("en_voice.wav", wav_bytes, "audio/wav")},
        data={
            "name": "Clara Studio",
            "category": "News",
            "language": "en-US",
            "model_slug": "voxcpm-2",
            "consent_status": "authorized",
        },
    )
    assert res_en.status_code == 201
    en_voice = res_en.json()

    # Multiple profiles coexist
    all_voices = client.get("/api/v1/voices").json()
    assert len(all_voices) >= 2

    # Search by q
    search_res = client.get("/api/v1/voices", params={"q": "Budi"}).json()
    assert len(search_res) == 1
    assert search_res[0]["id"] == id_voice["id"]

    # Filter by language and category
    lang_res = client.get("/api/v1/voices", params={"language": "en-US"}).json()
    assert all(v["language"] == "en-US" for v in lang_res)
    assert any(v["id"] == en_voice["id"] for v in lang_res)

    cat_res = client.get("/api/v1/voices", params={"category": "Documentary"}).json()
    assert all(v["category"] == "Documentary" for v in cat_res)

    # Edit metadata and check incompatibility display when switched to unsupported model/lang
    patch_res = client.patch(
        f"/api/v1/voices/{id_voice['id']}",
        json={
            "name": "Budi Updated",
            "description": "Narasi sejarah Indonesia",
            "transcript": "Halo Indonesia",
            "model_slug": "unknown-legacy-model",
        },
    )
    assert patch_res.status_code == 200
    updated = patch_res.json()
    assert updated["name"] == "Budi Updated"
    assert updated["references"][0]["transcript"] == "Halo Indonesia"
    assert updated["is_model_compatible"] is False
    assert len(updated["compatibility_notes"]) > 0

    # Audio reference resolves cleanly
    ref_audio = client.get(updated["references"][0]["reference_audio_url"])
    assert ref_audio.status_code == 200
    assert ref_audio.content[:4] == b"RIFF"

    # Delete profile and verify it cannot be selected
    del_res = client.delete(f"/api/v1/voices/{en_voice['id']}")
    assert del_res.status_code == 204
    assert client.get(f"/api/v1/voices/{en_voice['id']}").status_code == 404
    assert (
        client.patch(f"/api/v1/voices/{en_voice['id']}", json={"name": "Nope"}).status_code == 404
    )
    remaining_ids = {v["id"] for v in client.get("/api/v1/voices").json()}
    assert en_voice["id"] not in remaining_ids
