from __future__ import annotations

import json
import zipfile
from pathlib import Path

from fastapi.testclient import TestClient


def test_phase12_release_readiness_version_sync_and_backup(client: TestClient) -> None:
    repo_root = Path(__file__).resolve().parents[3]
    pkg = json.loads((repo_root / "package.json").read_text(encoding="utf-8"))
    tauri_cfg = json.loads(
        (repo_root / "apps" / "desktop" / "src-tauri" / "tauri.conf.json").read_text(
            encoding="utf-8"
        )
    )
    assert pkg["version"] == "0.4.0"
    assert tauri_cfg["version"] == "0.4.0"

    status_res = client.get("/api/v1/system/status")
    assert status_res.status_code == 200
    assert status_res.json()["version"] == "0.4.0"
    assert status_res.headers["X-Content-Type-Options"] == "nosniff"
    assert status_res.headers["X-Frame-Options"] == "DENY"

    readiness = client.get("/api/v1/system/release-readiness")
    assert readiness.status_code == 200
    body = readiness.json()
    assert body["version"] == "0.4.0"
    assert body["ready"] is True
    assert body["checks"]["database_connected"] is True
    assert body["checks"]["storage_layout_ready"] is True
    assert body["checks"]["cloud_tls_valid"] is True
    assert body["checks"]["models_registered"] is True

    # Ensure cloud token is never leaked in config responses or audit logs
    secret = "ove-ultra-secret-token-999"
    cfg_res = client.put(
        "/api/v1/infrastructure/config",
        json={
            "local_only": False,
            "cloud_endpoint": "https://secure-gpu.example.internal",
            "cloud_auth_token": secret,
            "allow_cloud_upload": False,
        },
    )
    assert cfg_res.status_code == 200
    assert secret not in cfg_res.text

    logs_res = client.get("/api/v1/system/audit-logs?limit=15")
    assert logs_res.status_code == 200
    assert secret not in logs_res.text

    # Verify workspace backup archive creation and listing
    backup_res = client.post("/api/v1/system/backup")
    assert backup_res.status_code == 201
    backup_info = backup_res.json()
    assert Path(backup_info["path"]).exists()
    with zipfile.ZipFile(backup_info["path"], "r") as zf:
        assert "database/ove.db" in zf.namelist()

    list_backups = client.get("/api/v1/system/backups")
    assert list_backups.status_code == 200
    assert any(item["filename"] == backup_info["filename"] for item in list_backups.json())
