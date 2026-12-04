from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_v1_router
from app.core.config import Settings, get_settings
from app.core.database import DatabaseManager
from app.core.errors import register_exception_handlers
from app.core.logging import configure_logging
from app.core.storage import ensure_storage_layout
from app.middleware.request_logging import RequestLoggingMiddleware


def create_app(settings_override: Settings | None = None) -> FastAPI:
    settings = settings_override or get_settings()
    storage_paths = ensure_storage_layout(settings.resolved_data_dir)
    logger = configure_logging(settings.log_level, storage_paths.logs)
    db_manager = DatabaseManager(settings.resolved_database_url, storage_paths.root)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        logger.info("Starting %s v%s (%s)", settings.app_name, settings.app_version, settings.env)
        db_manager.initialize()
        logger.info("Storage root initialized at %s", storage_paths.root)
        yield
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

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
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

    return app


app = create_app()
