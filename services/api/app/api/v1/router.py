from __future__ import annotations

from fastapi import APIRouter

from app.api.v1.composer import router as composer_router
from app.api.v1.engines import router as engines_router
from app.api.v1.generations import audio_router, generations_router, pronunciation_router
from app.api.v1.infrastructure import router as infrastructure_router
from app.api.v1.nlp import router as nlp_router
from app.api.v1.olie import router as olie_router
from app.api.v1.presets import direction_router, presets_router
from app.api.v1.projects import router as projects_router
from app.api.v1.scripts import scripts_router
from app.api.v1.system import router as system_router
from app.api.v1.voices import router as voices_router

api_v1_router = APIRouter(prefix="/api/v1")
api_v1_router.include_router(system_router)
api_v1_router.include_router(engines_router)
api_v1_router.include_router(voices_router)
api_v1_router.include_router(projects_router)
api_v1_router.include_router(scripts_router)
api_v1_router.include_router(generations_router)
api_v1_router.include_router(audio_router)
api_v1_router.include_router(composer_router)
api_v1_router.include_router(pronunciation_router)
api_v1_router.include_router(olie_router)
api_v1_router.include_router(nlp_router)
api_v1_router.include_router(presets_router)
api_v1_router.include_router(direction_router)
api_v1_router.include_router(infrastructure_router)
