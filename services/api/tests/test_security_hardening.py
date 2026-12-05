from __future__ import annotations

import io
from pathlib import Path

import numpy as np
import soundfile as sf
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.errors import OVEError
from app.core.security import redact_sensitive_dict, safe_resolve_within, sanitize_filename
from app.main import create_app


def _wav_bytes(duration_sec: float = 2.0, sr: int = 16000) -> bytes:
    t = np.linspace(0, duration_sec, int(sr * duration_sec), endpoint=False, dtype=np.float32)
    wave = 0.25 * np.sin(2 * np.pi * 220.0 * t)
    buf = io.BytesIO()
    sf.write(buf, wave, sr, format="WAV", subtype="PCM_16")
    return buf.getvalue()


def test_security_headers_and_path_traversal_guards(tmp_path: Path) -> None:
    app = create_app(Settings(data_dir=str(tmp_path / "OVE-Data"), max_upload_bytes=1024 * 1024))
    with TestClient(app) as client:
        resp = client.get("/api/v1/system/status")
        assert resp.status_code == 200
        assert resp.headers["X-Content-Type-Options"] == "nosniff"
        assert resp.headers["X-Frame-Options"] == "DENY"
        assert resp.headers["Referrer-Policy"] == "no-referrer"
        assert resp.headers["Cache-Control"] == "no-store"
        assert "X-Request-ID" in resp.headers

    # Path traversal guard must block escaping base directory
    base = tmp_path / "OVE-Data" / "voices"
    base.mkdir(parents=True, exist_ok=True)
    try:
        safe_resolve_within(base, "../database/ove.db")
        raise AssertionError("Expected OVEError for path traversal")
    except OVEError as exc:
        assert exc.status_code == 403
        assert exc.code == "FORBIDDEN_PATH"

    assert sanitize_filename("../../etc/passwd") == "passwd"
    assert sanitize_filename("..\\evil\x00.wav") == "evil.wav"

    redacted = redact_sensitive_dict({"cloud_auth_token": "secret-123", "endpoint": "ok"})
    assert redacted["cloud_auth_token"] == "***REDACTED***"
    assert redacted["endpoint"] == "ok"


def test_upload_limits_cloud_url_validation_consent_revocation_and_audit_logs(
    tmp_path: Path,
) -> None:
    app = create_app(Settings(data_dir=str(tmp_path / "OVE-Data"), max_upload_bytes=2048))
    with TestClient(app) as client:
        # Empty upload -> 422
        empty_resp = client.post(
            "/api/v1/voices/analyze",
            files={"file": ("empty.wav", b"", "audio/wav")},
        )
        assert empty_resp.status_code == 422
        assert empty_resp.json()["error"]["code"] == "EMPTY_UPLOAD"

        # Oversized upload -> 413
        big_resp = client.post(
            "/api/v1/voices/analyze",
            files={"file": ("big.wav", b"0" * 4096, "audio/wav")},
        )
        assert big_resp.status_code == 413
        assert big_resp.json()["error"]["code"] == "PAYLOAD_TOO_LARGE"

        # Reject insecure remote HTTP or non-HTTP cloud endpoint URLs
        bad_scheme = client.put(
            "/api/v1/infrastructure/config",
            json={"local_only": False, "cloud_endpoint": "ftp://remote-gpu.example/v1"},
        )
        assert bad_scheme.status_code == 422

        bad_http = client.put(
            "/api/v1/infrastructure/config",
            json={"local_only": False, "cloud_endpoint": "http://remote-gpu.example:8765"},
        )
        assert bad_http.status_code == 422

        # Valid HTTPS endpoint stores config without exposing token in audit log
        ok_cfg = client.put(
            "/api/v1/infrastructure/config",
            json={
                "local_only": False,
                "cloud_endpoint": "https://gpu.example.internal:8443",
                "cloud_auth_token": "super-secret-token",
            },
        )
        assert ok_cfg.status_code == 200
        assert ok_cfg.json()["has_cloud_token"] is True

    # Test consent revocation blocks preview/generation
    app2 = create_app(Settings(data_dir=str(tmp_path / "OVE-Data-2")))
    with TestClient(app2) as client:
        wav = _wav_bytes()
        created = client.post(
            "/api/v1/voices",
            files={"file": ("../../speaker.wav", wav, "audio/wav")},
            data={
                "name": "Speaker Consent Test",
                "language": "id-ID",
                "consent_status": "authorized",
            },
        )
        assert created.status_code == 201
        voice_id = created.json()["id"]
        assert created.json()["references"][0]["original_filename"] == "speaker.wav"

        revoked = client.patch(
            f"/api/v1/voices/{voice_id}/consent",
            json={"consent_status": "revoked", "notes": "User revoked consent"},
        )
        assert revoked.status_code == 200
        assert revoked.json()["consent"]["consent_status"] == "revoked"

        preview_blocked = client.post(f"/api/v1/voices/{voice_id}/preview", json={})
        assert preview_blocked.status_code == 403
        assert preview_blocked.json()["error"]["code"] == "CONSENT_REVOKED"

        gen_blocked = client.post(
            "/api/v1/generations",
            json={"voice_profile_id": voice_id, "text": "Tes keamanan consent."},
        )
        assert gen_blocked.status_code == 403
        assert gen_blocked.json()["error"]["code"] == "CONSENT_REVOKED"

        logs_resp = client.get("/api/v1/system/audit-logs?limit=10")
        assert logs_resp.status_code == 200
        actions = [item["action"] for item in logs_resp.json()]
        assert "voice_profile.created" in actions
        assert "voice_consent.updated" in actions
