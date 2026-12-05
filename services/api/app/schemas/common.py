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


class ProjectUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=2000)
    language: str | None = Field(default=None, min_length=2, max_length=20)
    default_voice_profile_id: str | None = None
    status: str | None = Field(default=None, pattern="^(active|archived)$")


class ProjectResponse(BaseModel):
    id: str
    workspace_id: str
    title: str
    description: str | None = None
    language: str
    default_voice_profile_id: str | None = None
    storage_dir: str
    status: str
    schema_version: str = "1.0.0"
    created_at: datetime
    updated_at: datetime


class ProjectVersionCreateRequest(BaseModel):
    trigger_type: str = Field(default="manual", pattern="^(manual|autosave|pre_restore)$")
    summary: str | None = Field(default=None, max_length=255)


class ProjectVersionResponse(BaseModel):
    id: str
    project_id: str
    version_number: int
    trigger_type: str
    schema_version: str
    summary: str | None = None
    snapshot_payload: dict[str, Any]
    created_at: datetime


class AudioAnalysisResponse(BaseModel):
    audio_format: str
    sample_rate: int
    channels: int
    duration_seconds: float
    peak_amplitude: float
    clipped_sample_ratio: float
    is_clipping: bool
    noise_floor_dbfs: float
    speech_rms_dbfs: float
    estimated_snr_db: float
    silence_ratio: float
    quality_score: float = 0.0
    readiness: str = "acceptable"
    warnings: list[str] = Field(default_factory=list)


class VoiceIdentityEvaluationRequest(BaseModel):
    audio_asset_id: str | None = None


class VoiceIdentityEvaluationResponse(BaseModel):
    voice_profile_id: str
    audio_asset_id: str
    similarity_score: float
    spectral_similarity: float
    pitch_proximity: float
    verdict: str
    details: dict[str, Any] = Field(default_factory=dict)


class VoiceReferenceSummary(BaseModel):
    id: str
    original_filename: str
    audio_format: str
    sample_rate: int
    duration_seconds: float
    transcript: str | None = None
    quality_metrics: dict[str, Any] = Field(default_factory=dict)
    is_primary: bool = True
    reference_audio_url: str


class VoiceConsentSummary(BaseModel):
    speaker_name: str
    consent_status: str
    consent_scope: str
    notes: str | None = None
    recorded_at: datetime


class VoiceProfileResponse(BaseModel):
    id: str
    workspace_id: str
    name: str
    description: str | None = None
    language: str
    category: str | None = None
    model_slug: str
    compatibility_metadata: dict[str, Any]
    is_model_compatible: bool = True
    compatibility_notes: list[str] = Field(default_factory=list)
    is_archived: bool
    references: list[VoiceReferenceSummary] = Field(default_factory=list)
    consent: VoiceConsentSummary | None = None
    latest_preview_audio_id: str | None = None
    latest_preview_url: str | None = None
    created_at: datetime
    updated_at: datetime


class VoiceUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    language: str | None = Field(default=None, min_length=2, max_length=20)
    category: str | None = Field(default=None, max_length=100)
    model_slug: str | None = Field(default=None, min_length=1, max_length=100)
    transcript: str | None = None
    is_archived: bool | None = None


class VoicePreviewRequest(BaseModel):
    text: str = Field(
        default="Halo, ini adalah pratinjau suara hasil kloning dari Overthinker Voice Engine.",
        min_length=1,
    )
    model_slug: str | None = None


class PronunciationRuleCreateRequest(BaseModel):
    pattern: str = Field(..., min_length=1, max_length=255)
    replacement: str = Field(..., min_length=1, max_length=512)
    rule_type: str = Field(default="custom", max_length=50)
    language: str = Field(default="id-ID", max_length=20)
    category: str = Field(default="umum", max_length=60)
    source: str = Field(default="manual", max_length=60)
    verification_status: str = Field(default="verified", max_length=40)
    variants: list[str] = Field(default_factory=list)
    context_before: list[str] = Field(default_factory=list)
    context_after: list[str] = Field(default_factory=list)
    project_id: str | None = None
    is_enabled: bool = True
    notes: str | None = None


class PronunciationRuleUpdateRequest(BaseModel):
    replacement: str | None = Field(default=None, min_length=1, max_length=512)
    rule_type: str | None = Field(default=None, max_length=50)
    category: str | None = Field(default=None, max_length=60)
    source: str | None = Field(default=None, max_length=60)
    verification_status: str | None = Field(default=None, max_length=40)
    variants: list[str] | None = None
    context_before: list[str] | None = None
    context_after: list[str] | None = None
    project_id: str | None = None
    is_enabled: bool | None = None
    notes: str | None = None


class PronunciationTestRequest(BaseModel):
    text: str = Field(..., min_length=1)
    language: str = Field(default="id-ID", max_length=20)
    project_id: str | None = None


class PronunciationRuleResponse(BaseModel):
    id: str
    pattern: str
    replacement: str
    rule_type: str
    language: str
    category: str = "umum"
    source: str = "manual"
    verification_status: str = "verified"
    variants: list[str] = Field(default_factory=list)
    context_before: list[str] = Field(default_factory=list)
    context_after: list[str] = Field(default_factory=list)
    project_id: str | None = None
    is_enabled: bool
    notes: str | None = None
    created_at: datetime
    updated_at: datetime


class NLPNormalizeRequest(BaseModel):
    text: str = Field(..., min_length=1)
    language: str = Field(default="id-ID")
    use_custom_dictionary: bool = True


class NLPInspectRequest(BaseModel):
    text: str = Field(..., min_length=1)
    language: str = Field(default="id-ID")
    profile_id: str = Field(default="documentary")
    model_slug: str = Field(default="voxcpm-2")
    project_id: str | None = None
    use_custom_dictionary: bool = True


class NLPNormalizeResponse(BaseModel):
    original_text: str
    normalized_text: str
    paragraphs: list[str]
    sentences: list[str]
    applied_rules: list[str]
    detected_language: str
    warnings: list[str]


class DirectionSettings(BaseModel):
    style: str = Field(default="documentary")
    emotion: str = Field(default="neutral")
    pace: float = Field(default=1.0, ge=0.75, le=1.35)
    intensity: float = Field(default=0.5, ge=0.0, le=1.0)
    pause_ms: int = Field(default=250, ge=0, le=2000)
    emphasis: str = Field(default="moderate")
    paragraph_direction: str | None = None


class DirectionValidateRequest(BaseModel):
    model_slug: str = Field(default="voxcpm-2")
    settings: DirectionSettings


class DirectionPlanResponse(BaseModel):
    model_slug: str
    style: str
    emotion: str = "neutral"
    pace: float
    intensity: float
    pause_ms: int
    emphasis: str
    paragraph_direction: str | None = None
    native_prompt: str | None = None
    cfg_value: float
    native_applied: list[str]
    post_processing_applied: list[str]
    unsupported_controls: list[str]


class DirectionProfileCreateRequest(BaseModel):
    project_id: str | None = None
    name: str = Field(..., min_length=1, max_length=150)
    style: str = Field(default="documentary", max_length=80)
    emotion: str = Field(default="neutral", max_length=80)
    speaking_rate: float = Field(default=1.0, ge=0.75, le=1.35)
    intensity: float = Field(default=0.5, ge=0.0, le=1.0)
    pause_ms: int = Field(default=250, ge=0, le=2000)
    emphasis: str = Field(default="moderate", max_length=40)
    timeline_cues: list[dict[str, Any]] = Field(default_factory=list)


class DirectionProfileUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=150)
    style: str | None = Field(default=None, max_length=80)
    emotion: str | None = Field(default=None, max_length=80)
    speaking_rate: float | None = Field(default=None, ge=0.75, le=1.35)
    intensity: float | None = Field(default=None, ge=0.0, le=1.0)
    pause_ms: int | None = Field(default=None, ge=0, le=2000)
    emphasis: str | None = Field(default=None, max_length=40)
    timeline_cues: list[dict[str, Any]] | None = None


class DirectionTimelineCueInput(BaseModel):
    cue_id: str | None = None
    at_ms: int = Field(default=0, ge=0)
    segment_index: int | None = Field(default=None, ge=0)
    style: str | None = None
    emotion: str | None = None
    speaking_rate: float | None = Field(default=None, ge=0.75, le=1.35)
    intensity: float | None = Field(default=None, ge=0.0, le=1.0)
    pause_ms: int | None = Field(default=None, ge=0, le=2000)
    emphasis: str | None = None
    note: str | None = None


class DirectionTimelineValidateRequest(BaseModel):
    model_slug: str = Field(default="voxcpm-2")
    base_settings: DirectionSettings = Field(default_factory=DirectionSettings)
    timeline_cues: list[DirectionTimelineCueInput] = Field(default_factory=list)


class DirectionTimelineUpdateRequest(BaseModel):
    timeline_cues: list[DirectionTimelineCueInput] = Field(default_factory=list)


class VoicePresetCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=150)
    style: str = Field(default="documentary", max_length=80)
    parameters: DirectionSettings


class VoicePresetResponse(BaseModel):
    id: str
    name: str
    style: str
    parameters: dict[str, Any]
    is_system: bool
    created_at: datetime


class ScriptCreateRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    raw_text: str = Field(..., min_length=1)
    voice_profile_id: str | None = None
    max_chars_per_segment: int = Field(default=280, ge=60, le=1000)
    direction_settings: DirectionSettings | None = None


class SegmentUpdateRequest(BaseModel):
    text: str | None = Field(default=None, min_length=1)
    voice_profile_id: str | None = None
    direction_settings: DirectionSettings | None = None


class ScriptSegmentResponse(BaseModel):
    id: str
    script_id: str
    scene_index: int
    segment_index: int
    voice_profile_id: str | None = None
    text: str
    normalized_text: str | None = None
    direction_settings: dict[str, Any]
    status: str
    duration_seconds: float | None = None
    audio_asset_id: str | None = None
    audio_url: str | None = None
    created_at: datetime
    updated_at: datetime


class ScriptDetailResponse(BaseModel):
    id: str
    project_id: str
    title: str
    raw_text: str
    normalized_text: str | None = None
    version: int
    segments: list[ScriptSegmentResponse]
    created_at: datetime
    updated_at: datetime


class ScriptMergeRequest(BaseModel):
    pause_ms: int = Field(default=200, ge=0, le=3000)


class ScriptImportRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    content: str = Field(..., min_length=1)
    source_format: str = Field(default="markdown", pattern="^(markdown|csv)$")
    voice_profile_id: str | None = None


class GenerationCreateRequest(BaseModel):
    project_id: str | None = None
    voice_profile_id: str | None = None
    model_slug: str = Field(default="voxcpm-2")
    text: str = Field(..., min_length=1)
    normalize_indonesian: bool = True
    profile_id: str = Field(default="documentary", max_length=60)
    voice_design_prompt: str | None = None
    direction_settings: DirectionSettings | None = None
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


class AudioAssetResponse(BaseModel):
    id: str
    project_id: str | None = None
    generation_job_id: str | None = None
    asset_type: str
    audio_format: str
    sample_rate: int
    channels: int
    duration_seconds: float
    size_bytes: int
    file_url: str
    created_at: datetime


class AudioEditRequest(BaseModel):
    output_format: str = Field(default="wav")
    trim_start_ms: int = Field(default=0, ge=0)
    trim_end_ms: int | None = Field(default=None, ge=0)
    gain_db: float = Field(default=0.0, ge=-24.0, le=12.0)
    fade_in_ms: int = Field(default=0, ge=0, le=10000)
    fade_out_ms: int = Field(default=0, ge=0, le=10000)
    leading_silence_ms: int = Field(default=0, ge=0, le=10000)
    trailing_silence_ms: int = Field(default=0, ge=0, le=10000)
    normalize_loudness: bool = False
    target_lufs: float = Field(default=-16.0, ge=-24.0, le=-10.0)
    embed_provenance: bool = True


class AudioMergeRequest(BaseModel):
    project_id: str | None = None
    asset_ids: list[str] = Field(..., min_length=1)
    pause_ms: int = Field(default=150, ge=0, le=3000)
    output_format: str = Field(default="wav")


class HybridConfigResponse(BaseModel):
    local_only: bool
    cloud_endpoint: str
    has_cloud_token: bool
    allow_cloud_upload: bool
    fallback_to_local: bool
    request_timeout_seconds: float
    max_retries: int


class HybridConfigUpdateRequest(BaseModel):
    local_only: bool = True
    cloud_endpoint: str = Field(default="")
    cloud_auth_token: str | None = None
    allow_cloud_upload: bool = False
    fallback_to_local: bool = True
    request_timeout_seconds: float = Field(default=60.0, ge=5.0, le=600.0)
    max_retries: int = Field(default=1, ge=0, le=5)


class CloudTestResponse(BaseModel):
    reachable: bool
    endpoint: str
    status_code: int | None = None
    latency_ms: float | None = None
    detail: str


class VoiceConsentUpdateRequest(BaseModel):
    consent_status: str = Field(..., pattern="^(authorized|revoked)$")
    consent_scope: str = Field(default="local_synthesis", max_length=80)
    notes: str | None = Field(default=None, max_length=1000)


class AuditLogEntryResponse(BaseModel):
    id: str
    actor_id: str | None = None
    action: str
    resource_type: str
    resource_id: str | None = None
    details: dict[str, Any]
    created_at: datetime


class DirectionProfileSchema(BaseModel):
    id: str
    project_id: str | None = None
    name: str
    style: str = "documentary"
    emotion: str = "neutral"
    speaking_rate: float = 1.0
    intensity: float = 0.5
    pause_ms: int = 250
    emphasis: str = "moderate"
    timeline_cues: list[dict[str, Any]] = Field(default_factory=list)
    schema_version: str = "1.0.0"
    created_at: datetime
    updated_at: datetime


class AudioClipSchema(BaseModel):
    id: str
    track_id: str
    audio_asset_id: str
    segment_id: str | None = None
    start_ms: int = 0
    duration_ms: int = 0
    trim_start_ms: int = 0
    trim_end_ms: int | None = None
    fade_in_ms: int = 0
    fade_out_ms: int = 0
    gain_db: float = 0.0
    created_at: datetime


class AudioTrackSchema(BaseModel):
    id: str
    composer_project_id: str
    name: str
    track_type: str = "narration"
    order_index: int = 0
    volume_db: float = 0.0
    pan: float = 0.0
    is_muted: bool = False
    is_solo: bool = False
    fx_chain: dict[str, Any] = Field(default_factory=dict)
    automation: list[dict[str, Any]] = Field(default_factory=list)
    clips: list[AudioClipSchema] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class ComposerProjectSchema(BaseModel):
    id: str
    project_id: str | None = None
    title: str
    mode: str = Field(default="basic", pattern="^(basic|advanced)$")
    master_sample_rate: int = 48000
    master_lufs_target: float = -16.0
    timeline_state: dict[str, Any] = Field(default_factory=dict)
    schema_version: str = "1.0.0"
    autosaved_at: datetime | None = None
    tracks: list[AudioTrackSchema] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class ExportJobSchema(BaseModel):
    id: str
    project_id: str | None = None
    composer_project_id: str | None = None
    export_scope: str = "full_mix"
    output_format: str = "wav"
    status: str = "queued"
    output_asset_ids: list[str] = Field(default_factory=list)
    loudness_report: dict[str, Any] = Field(default_factory=dict)
    error_message: str | None = None
    created_at: datetime
    completed_at: datetime | None = None


class ComposerProjectCreateRequest(BaseModel):
    project_id: str | None = None
    title: str = Field(..., min_length=1, max_length=255)
    mode: str = Field(default="basic", pattern="^(basic|advanced)$")
    master_sample_rate: int = Field(default=48000)
    master_lufs_target: float = Field(default=-16.0, ge=-24.0, le=-10.0)


class ComposerProjectUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    mode: str | None = Field(default=None, pattern="^(basic|advanced)$")
    master_sample_rate: int | None = None
    master_lufs_target: float | None = Field(default=None, ge=-24.0, le=-10.0)
    timeline_state: dict[str, Any] | None = None


class AudioTrackCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    track_type: str = Field(default="narration", pattern="^(narration|music|sfx|ambience)$")
    order_index: int | None = Field(default=None, ge=0)
    volume_db: float = Field(default=0.0, ge=-48.0, le=12.0)
    pan: float = Field(default=0.0, ge=-1.0, le=1.0)


class AudioTrackUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    order_index: int | None = Field(default=None, ge=0)
    volume_db: float | None = Field(default=None, ge=-48.0, le=12.0)
    pan: float | None = Field(default=None, ge=-1.0, le=1.0)
    is_muted: bool | None = None
    is_solo: bool | None = None
    fx_chain: dict[str, Any] | None = None
    automation: list[dict[str, Any]] | None = None


class AudioClipCreateRequest(BaseModel):
    audio_asset_id: str
    segment_id: str | None = None
    start_ms: int | None = Field(default=None, ge=0)
    trim_start_ms: int = Field(default=0, ge=0)
    trim_end_ms: int | None = Field(default=None, ge=0)
    fade_in_ms: int = Field(default=0, ge=0, le=10000)
    fade_out_ms: int = Field(default=0, ge=0, le=10000)
    gain_db: float = Field(default=0.0, ge=-24.0, le=12.0)


class AudioClipUpdateRequest(BaseModel):
    start_ms: int | None = Field(default=None, ge=0)
    trim_start_ms: int | None = Field(default=None, ge=0)
    trim_end_ms: int | None = Field(default=None, ge=0)
    fade_in_ms: int | None = Field(default=None, ge=0, le=10000)
    fade_out_ms: int | None = Field(default=None, ge=0, le=10000)
    gain_db: float | None = Field(default=None, ge=-24.0, le=12.0)


class ComposerStitchRequest(BaseModel):
    track_id: str | None = None
    clip_ids: list[str] = Field(default_factory=list)
    silence_gap_ms: int = Field(default=150, ge=0, le=5000)


class ComposerExportRequest(BaseModel):
    export_scope: str = Field(default="full_mix", pattern="^(full_mix|per_track)$")
    output_format: str = Field(default="wav", pattern="^(wav|flac|mp3)$")
    leading_silence_ms: int = Field(default=0, ge=0, le=10000)
    trailing_silence_ms: int = Field(default=0, ge=0, le=10000)
    normalize_loudness: bool = False


class AudioClipSplitRequest(BaseModel):
    split_offset_ms: int = Field(..., gt=0)


class IntegratedComposeRequest(BaseModel):
    script_id: str
    title: str | None = Field(default=None, max_length=255)
    mode: str = Field(default="basic", pattern="^(basic|advanced)$")
    silence_gap_ms: int = Field(default=200, ge=0, le=5000)
    bgm_asset_id: str | None = None
    bgm_volume_db: float = Field(default=-12.0, ge=-48.0, le=6.0)
    sfx_asset_id: str | None = None
    sfx_start_ms: int = Field(default=0, ge=0)


class QualityEvaluationRequest(BaseModel):
    audio_asset_id: str | None = None
    reference_voice_id: str | None = None
    include_nlp_eval: bool = True


class RuntimeStatusResponse(BaseModel):
    mode: str
    local_only: bool
    cloud_configured: bool
    cloud_endpoint: str
    allow_cloud_upload: bool
    fallback_to_local: bool
    loaded_local_models: list[str] = Field(default_factory=list)
    privacy_posture: str
    job_route_counts: dict[str, int] = Field(default_factory=dict)
