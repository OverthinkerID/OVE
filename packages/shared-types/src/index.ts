export type StudioRouteId =
  | "dashboard"
  | "voice-cloning"
  | "voice-library"
  | "indonesian-nlp"
  | "text-to-speech"
  | "voice-direction"
  | "audio-editor"
  | "projects"
  | "ai-engines"
  | "settings";

export interface HardwareSummary {
  os_name: string;
  os_version: string;
  architecture: string;
  cpu_model: string;
  cpu_cores: number;
  total_ram_bytes: number;
  gpu_backend: string;
  gpu_name: string | null;
  cuda_available: boolean;
  mps_available: boolean;
  disk_free_bytes: number;
  disk_total_bytes: number;
}

export interface SystemStatus {
  app_name: string;
  version: string;
  environment: string;
  phase: string;
  status: string;
  local_only: boolean;
  storage_root: string;
  database_connected: boolean;
  hardware: HardwareSummary;
}

export interface EngineInfo {
  id: string;
  slug: string;
  name: string;
  adapter_type: string;
  version: string;
  license_name: string;
  supported_languages: string[];
  capabilities: Record<string, unknown>;
  hardware_requirements: Record<string, unknown>;
  installation_status: string;
  runtime_status: string;
  active_device: string | null;
  compatibility_warnings: string[];
  error_message: string | null;
}

export interface GenerationJob {
  id: string;
  project_id: string | null;
  voice_profile_id: string | null;
  model_slug: string;
  execution_route: string;
  status: string;
  progress_percent: number;
  audio_asset_id: string | null;
  error_message: string | null;
  created_at: string;
}

export interface AudioAnalysis {
  audio_format: string;
  sample_rate: number;
  channels: number;
  duration_seconds: number;
  peak_amplitude: number;
  clipped_sample_ratio: number;
  is_clipping: boolean;
  noise_floor_dbfs: number;
  speech_rms_dbfs: number;
  estimated_snr_db: number;
  silence_ratio: number;
  warnings: string[];
}

export interface VoiceReferenceSummary {
  id: string;
  original_filename: string;
  audio_format: string;
  sample_rate: number;
  duration_seconds: number;
  transcript: string | null;
  quality_metrics: Record<string, unknown>;
  reference_audio_url: string;
}

export interface VoiceConsentSummary {
  speaker_name: string;
  consent_status: string;
  consent_scope: string;
  notes: string | null;
  recorded_at: string;
}

export interface VoiceProfile {
  id: string;
  workspace_id: string;
  name: string;
  description: string | null;
  language: string;
  category: string | null;
  model_slug: string;
  compatibility_metadata: Record<string, unknown>;
  is_model_compatible: boolean;
  compatibility_notes: string[];
  is_archived: boolean;
  references: VoiceReferenceSummary[];
  consent: VoiceConsentSummary | null;
  latest_preview_audio_id: string | null;
  latest_preview_url: string | null;
  created_at: string;
  updated_at: string;
}

export interface Project {
  id: string;
  workspace_id: string;
  title: string;
  description: string | null;
  language: string;
  default_voice_profile_id: string | null;
  storage_dir: string;
  status: string;
  created_at: string;
  updated_at: string;
}

export interface PronunciationRule {
  id: string;
  pattern: string;
  replacement: string;
  rule_type: string;
  language: string;
  is_enabled: boolean;
  notes: string | null;
  created_at: string;
  updated_at: string;
}

export interface NLPNormalizeResult {
  original_text: string;
  normalized_text: string;
  paragraphs: string[];
  sentences: string[];
  applied_rules: string[];
  detected_language: string;
  warnings: string[];
}

export interface DirectionSettings {
  style: string;
  pace: number;
  intensity: number;
  pause_ms: number;
  emphasis: string;
  paragraph_direction?: string;
}

export interface DirectionPlan {
  model_slug: string;
  style: string;
  pace: number;
  intensity: number;
  pause_ms: number;
  emphasis: string;
  paragraph_direction: string | null;
  native_prompt: string | null;
  cfg_value: number;
  native_applied: string[];
  post_processing_applied: string[];
  unsupported_controls: string[];
}

export interface VoicePreset {
  id: string;
  name: string;
  style: string;
  parameters: Record<string, unknown>;
  is_system: boolean;
  created_at: string;
}

export interface ScriptSegment {
  id: string;
  script_id: string;
  scene_index: number;
  segment_index: number;
  voice_profile_id: string | null;
  text: string;
  normalized_text: string | null;
  direction_settings: Record<string, unknown>;
  status: string;
  duration_seconds: number | null;
  audio_asset_id: string | null;
  audio_url: string | null;
  created_at: string;
  updated_at: string;
}

export interface ScriptDetail {
  id: string;
  project_id: string;
  title: string;
  raw_text: string;
  normalized_text: string | null;
  version: number;
  segments: ScriptSegment[];
  created_at: string;
  updated_at: string;
}

export interface ScriptMergeResult {
  audio_asset_id: string;
  audio_url: string;
  segment_count: number;
  duration_seconds: number;
  sample_rate: number;
}

export interface AudioAssetItem {
  id: string;
  project_id: string | null;
  generation_job_id: string | null;
  asset_type: string;
  audio_format: string;
  sample_rate: number;
  channels: number;
  duration_seconds: number;
  size_bytes: number;
  file_url: string;
  created_at: string;
}

export interface AudioEditPayload {
  output_format: "wav" | "flac" | "mp3";
  trim_start_ms: number;
  trim_end_ms?: number | null;
  gain_db: number;
  fade_in_ms: number;
  fade_out_ms: number;
  leading_silence_ms: number;
  trailing_silence_ms: number;
  normalize_loudness: boolean;
}

export interface HybridInfraConfig {
  local_only: boolean;
  cloud_endpoint: string;
  has_cloud_token: boolean;
  allow_cloud_upload: boolean;
  fallback_to_local: boolean;
  request_timeout_seconds: number;
  max_retries: number;
}

export interface CloudTestResult {
  reachable: boolean;
  endpoint: string;
  status_code: number | null;
  latency_ms: number | null;
  detail: string;
}

export interface APIErrorDetail {
  code: string;
  message: string;
  details: Record<string, unknown>;
  request_id: string | null;
}

export interface APIErrorResponse {
  error: APIErrorDetail;
}
