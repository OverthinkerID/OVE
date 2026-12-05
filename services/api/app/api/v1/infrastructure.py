from __future__ import annotations

import time

import httpx
from database.schemas.models import AuditLog
from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.api.v1.deps import get_db_session
from app.core.security import validate_cloud_endpoint_url
from app.schemas.common import (
    CloudTestResponse,
    HybridConfigResponse,
    HybridConfigUpdateRequest,
)

router = APIRouter(prefix="/infrastructure", tags=["infrastructure"])


@router.get("/config", response_model=HybridConfigResponse)
def get_hybrid_config(request: Request) -> HybridConfigResponse:
    cfg = request.app.state.inference_manager.hybrid_config
    return HybridConfigResponse(
        local_only=cfg.local_only,
        cloud_endpoint=cfg.cloud_endpoint,
        has_cloud_token=bool(cfg.cloud_auth_token),
        allow_cloud_upload=cfg.allow_cloud_upload,
        fallback_to_local=cfg.fallback_to_local,
        request_timeout_seconds=cfg.request_timeout_seconds,
        max_retries=cfg.max_retries,
    )


@router.put("/config", response_model=HybridConfigResponse)
def update_hybrid_config(
    payload: HybridConfigUpdateRequest,
    request: Request,
    db: Session = Depends(get_db_session),
) -> HybridConfigResponse:
    validated_endpoint = validate_cloud_endpoint_url(payload.cloud_endpoint)
    cfg = request.app.state.inference_manager.hybrid_config
    cfg.local_only = payload.local_only
    cfg.cloud_endpoint = validated_endpoint
    if payload.cloud_auth_token is not None:
        cfg.cloud_auth_token = payload.cloud_auth_token.strip()
    cfg.allow_cloud_upload = payload.allow_cloud_upload
    cfg.fallback_to_local = payload.fallback_to_local
    cfg.request_timeout_seconds = payload.request_timeout_seconds
    cfg.max_retries = payload.max_retries

    request.app.state.settings.local_only = cfg.local_only

    db.add(
        AuditLog(
            action="infrastructure.config_updated",
            resource_type="hybrid_config",
            resource_id="default",
            details={
                "local_only": cfg.local_only,
                "cloud_endpoint": cfg.cloud_endpoint,
                "allow_cloud_upload": cfg.allow_cloud_upload,
                "has_cloud_token": bool(cfg.cloud_auth_token),
            },
        )
    )
    db.commit()

    return HybridConfigResponse(
        local_only=cfg.local_only,
        cloud_endpoint=cfg.cloud_endpoint,
        has_cloud_token=bool(cfg.cloud_auth_token),
        allow_cloud_upload=cfg.allow_cloud_upload,
        fallback_to_local=cfg.fallback_to_local,
        request_timeout_seconds=cfg.request_timeout_seconds,
        max_retries=cfg.max_retries,
    )


@router.post("/cloud/test", response_model=CloudTestResponse)
def test_cloud_connection(request: Request) -> CloudTestResponse:
    cfg = request.app.state.inference_manager.hybrid_config
    if cfg.local_only:
        return CloudTestResponse(
            reachable=False,
            endpoint=cfg.cloud_endpoint,
            detail="Local-Only privacy mode is enabled; disable Local-Only mode to test cloud.",
        )
    if not cfg.cloud_endpoint:
        return CloudTestResponse(
            reachable=False,
            endpoint="",
            detail="No cloud endpoint URL configured.",
        )

    headers: dict[str, str] = {}
    if cfg.cloud_auth_token:
        headers["Authorization"] = f"Bearer {cfg.cloud_auth_token}"

    start = time.perf_counter()
    try:
        with httpx.Client(timeout=min(10.0, cfg.request_timeout_seconds)) as client:
            resp = client.get(f"{cfg.cloud_endpoint}/health", headers=headers)
        latency_ms = round((time.perf_counter() - start) * 1000.0, 1)
        if resp.status_code < 400:
            return CloudTestResponse(
                reachable=True,
                endpoint=cfg.cloud_endpoint,
                status_code=resp.status_code,
                latency_ms=latency_ms,
                detail="Cloud endpoint reachable.",
            )
        return CloudTestResponse(
            reachable=False,
            endpoint=cfg.cloud_endpoint,
            status_code=resp.status_code,
            latency_ms=latency_ms,
            detail=f"Cloud endpoint returned HTTP {resp.status_code}.",
        )
    except Exception as exc:
        return CloudTestResponse(
            reachable=False,
            endpoint=cfg.cloud_endpoint,
            detail=f"Connection failed: {exc}",
        )
