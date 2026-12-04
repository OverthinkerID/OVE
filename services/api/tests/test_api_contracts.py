from __future__ import annotations

from fastapi.testclient import TestClient


def test_engines_seeded_and_unimplemented_adapter_returns_501(client: TestClient) -> None:
    res = client.get("/api/v1/engines")
    assert res.status_code == 200
    engines = res.json()
    slugs = {e["slug"] for e in engines}
    assert "voxcpm-2" in slugs
    assert "fish-speech" in slugs
    assert all(e["installation_status"] == "not_installed" for e in engines)

    install_res = client.post("/api/v1/engines/fish-speech/install")
    assert install_res.status_code == 501
    assert install_res.json()["error"]["code"] == "NOT_IMPLEMENTED_YET"


def test_not_found_returns_standardized_404(client: TestClient) -> None:
    res = client.get("/api/v1/projects/non-existent-id")
    assert res.status_code == 404
    body = res.json()
    assert body["error"]["code"] == "NOT_FOUND"
    assert body["error"]["request_id"] is not None


def test_validation_error_returns_422(client: TestClient) -> None:
    res = client.post("/api/v1/projects", json={"title": ""})
    assert res.status_code == 422
    assert res.json()["error"]["code"] == "VALIDATION_ERROR"
