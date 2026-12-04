from __future__ import annotations

from fastapi.testclient import TestClient


def test_health_endpoint(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["service"] == "ove-api"
    assert "X-Request-ID" in response.headers


def test_system_status_reports_real_hardware_and_db(client: TestClient) -> None:
    response = client.get("/api/v1/system/status")
    assert response.status_code == 200
    data = response.json()
    assert data["database_connected"] is True
    assert data["local_only"] is True
    assert data["hardware"]["cpu_cores"] >= 1
    assert data["hardware"]["disk_free_bytes"] > 0
    assert data["hardware"]["os_name"] != ""
