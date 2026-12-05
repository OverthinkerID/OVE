from __future__ import annotations

import asyncio
import sys
from contextlib import asynccontextmanager
from pathlib import Path

from database.schemas.models import AudioAsset, GenerationJob
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select

from app.api.v1.router import api_v1_router
from app.core.config import Settings, get_settings
from app.core.database import DatabaseManager
from app.core.errors import register_exception_handlers
from app.core.logging import configure_logging
from app.core.storage import ensure_storage_layout
from app.middleware.request_logging import RequestLoggingMiddleware

_INFERENCE_WORKER_DIR = str(Path(__file__).resolve().parents[2] / "inference-worker")
if _INFERENCE_WORKER_DIR not in sys.path:
    sys.path.insert(0, _INFERENCE_WORKER_DIR)

from runtime.registry import ModelRegistry  # noqa: E402
from scheduler.manager import InferenceManager  # noqa: E402
from scheduler.router import HybridConfig  # noqa: E402


def create_app(settings_override: Settings | None = None) -> FastAPI:
    settings = settings_override or get_settings()
    storage_paths = ensure_storage_layout(settings.resolved_data_dir)
    logger = configure_logging(settings.log_level, storage_paths.logs)
    db_manager = DatabaseManager(settings.resolved_database_url, storage_paths.root)
    model_registry = ModelRegistry(storage_paths.models)
    inference_manager = InferenceManager(
        registry=model_registry,
        session_factory=db_manager.session_factory,
        projects_root=storage_paths.projects,
        exports_root=storage_paths.exports,
        hybrid_config=HybridConfig(
            local_only=settings.local_only,
            cloud_endpoint=settings.cloud_endpoint,
        ),
    )

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        logger.info("Starting %s v%s (%s)", settings.app_name, settings.app_version, settings.env)
        db_manager.initialize()
        inference_manager.sync_installed_models_on_boot()
        logger.info("Storage root initialized at %s", storage_paths.root)
        yield
        for slug in list(model_registry._adapters.keys()):
            model_registry.unload_model(slug)
        inference_manager.shutdown()
        db_manager.engine.dispose()
        logger.info("Shutdown complete for %s", settings.app_name)

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        lifespan=lifespan,
    )
    app.state.settings = settings
    app.state.storage_paths = storage_paths
    app.state.db_manager = db_manager
    app.state.model_registry = model_registry
    app.state.inference_manager = inference_manager

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_origin_regex=(
            r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$|^https://[a-z0-9-]+\.github\.io$"
        ),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(RequestLoggingMiddleware)
    register_exception_handlers(app)
    app.include_router(api_v1_router)

    @app.get("/health")
    def health_check() -> dict[str, str]:
        return {"status": "ok", "service": "ove-api", "version": settings.app_version}

    @app.websocket("/ws/jobs/{job_id}")
    async def job_progress_ws(websocket: WebSocket, job_id: str) -> None:
        await websocket.accept()
        try:
            while True:
                with db_manager.session_factory() as session:
                    job = session.execute(
                        select(GenerationJob).where(GenerationJob.id == job_id)
                    ).scalar_one_or_none()
                    if job is None:
                        await websocket.send_json({"error": "NOT_FOUND", "job_id": job_id})
                        break
                    asset = (
                        session.execute(
                            select(AudioAsset).where(AudioAsset.generation_job_id == job.id)
                        )
                        .scalars()
                        .first()
                    )
                    payload = {
                        "id": job.id,
                        "status": job.status,
                        "progress_percent": job.progress_percent,
                        "execution_route": job.execution_route,
                        "audio_asset_id": asset.id if asset else None,
                        "error_message": job.error_message,
                    }
                await websocket.send_json(payload)
                if payload["status"] in ("completed", "failed", "cancelled"):
                    break
                await asyncio.sleep(0.25)
        except WebSocketDisconnect:
            return
        finally:
            try:
                await websocket.close()
            except RuntimeError:
                pass

    return app


app = create_app()
