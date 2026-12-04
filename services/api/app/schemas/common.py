from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class HardwareSummary(BaseModel):
    os_name: str
    os_version: str
    architecture: str
    cpu_model: str
    cpu_cores: int
    total_ram_bytes: int
    gpu_backend: str
    gpu_name: str | None = None
    cuda_available: bool
    mps_available: bool
    disk_free_bytes: int
    disk_total_bytes: int


class SystemStatusResponse(BaseModel):
    app_name: str
    version: str
    environment: str
    phase: str
    status: str
    local_only: bool
    storage_root: str
    database_connected: bool
    hardware: HardwareSummary


class EngineInfoResponse(BaseModel):
    id: str
    slug: str
    name: str
    adapter_type: str
    version: str
    license_name: str
    supported_languages: list[str]
    capabilities: dict[str, Any]
    hardware_requirements: dict[str, Any]
    installation_status: str
    runtime_status: str = "unloaded"
    active_device: str | None = None
    compatibility_warnings: list[str] = Field(default_factory=list)
    error_message: str | None = None


class EngineLoadRequest(BaseModel):
    device: str = Field(default="auto")


class ProjectCreateRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=2000)
    language: str = Field(default="id-ID", min_length=2, max_length=20)
    default_voice_profile_id: str | None = None


class ProjectResponse(BaseModel):
    id: str
    workspace_id: str
    title: str
    description: str | None = None
    language: str
    default_voice_profile_id: str | None = None
    storage_dir: str
    status: str
    created_at: datetime
    updated_at: datetime


class VoiceProfileResponse(BaseModel):
    id: str
    workspace_id: str
    name: str
    description: str | None = None
    language: str
    category: str | None = None
    model_slug: str
    compatibility_metadata: dict[str, Any]
    is_archived: bool
    created_at: datetime
    updated_at: datetime


class VoiceCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    language: str = Field(default="id-ID", min_length=2, max_length=20)
    category: str | None = Field(default=None, max_length=100)
    model_slug: str = Field(default="voxcpm-2", min_length=1, max_length=100)


class PronunciationRuleCreateRequest(BaseModel):
    pattern: str = Field(..., min_length=1, max_length=255)
    replacement: str = Field(..., min_length=1, max_length=512)
    rule_type: str = Field(default="custom", max_length=50)
    language: str = Field(default="id-ID", max_length=20)
    is_enabled: bool = True
    notes: str | None = None


class PronunciationRuleResponse(BaseModel):
    id: str
    pattern: str
    replacement: str
    rule_type: str
    language: str
    is_enabled: bool
    notes: str | None = None
    created_at: datetime
    updated_at: datetime


class GenerationCreateRequest(BaseModel):
    project_id: str | None = None
    voice_profile_id: str | None = None
    model_slug: str = Field(default="voxcpm-2")
    text: str = Field(..., min_length=1)
    voice_design_prompt: str | None = None
    cfg_value: float = Field(default=2.0, ge=0.5, le=5.0)
    inference_timesteps: int = Field(default=10, ge=2, le=50)
    seed: int = Field(default=42)
    execution_route: str = Field(default="local")


class JobStatusResponse(BaseModel):
    id: str
    project_id: str | None = None
    voice_profile_id: str | None = None
    model_slug: str
    execution_route: str
    status: str
    progress_percent: float
    audio_asset_id: str | None = None
    error_message: str | None = None
    created_at: datetime


class AudioMergeRequest(BaseModel):
    project_id: str
    asset_ids: list[str] = Field(..., min_length=1)
    output_format: str = Field(default="wav")
