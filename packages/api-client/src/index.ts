import { DEFAULT_API_BASE_URL } from "@ove/configuration";
import type {
  APIErrorResponse,
  AudioAnalysis,
  AudioAssetItem,
  AudioClip,
  AudioEditPayload,
  AudioTrack,
  CloudTestResult,
  ComposerProject,
  DirectionPlan,
  DirectionProfile,
  DirectionSettings,
  DirectionTimelineCue,
  DirectionTimelinePlan,
  EngineInfo,
  ExportJob,
  GenerationJob,
  HybridInfraConfig,
  NLPNormalizeResult,
  Project,
  PronunciationRule,
  ScriptDetail,
  ScriptMergeResult,
  ScriptSegment,
  SystemStatus,
  VoicePreset,
  VoiceProfile,
} from "@ove/shared-types";

export class OVEApiError extends Error {
  readonly code: string;
  readonly status: number;
  readonly requestId: string | null;
  readonly details: Record<string, unknown>;

  constructor(
    message: string,
    code: string,
    status: number,
    requestId: string | null = null,
    details: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "OVEApiError";
    this.code = code;
    this.status = status;
    this.requestId = requestId;
    this.details = details;
  }
}

export class OVEApiClient {
  private baseUrl: string;
  private authToken: string | null = null;

  constructor(baseUrl: string = DEFAULT_API_BASE_URL, authToken: string | null = null) {
    this.baseUrl = baseUrl.replace(/\/+$/, "");
    this.authToken = authToken;
  }

  setBaseUrl(baseUrl: string): void {
    this.baseUrl = baseUrl.replace(/\/+$/, "");
  }

  setAuthToken(token: string | null): void {
    this.authToken = token;
  }

  getBaseUrl(): string {
    return this.baseUrl;
  }

  getAudioFileUrl(audioId: string): string {
    return `${this.baseUrl}/api/v1/audio/${encodeURIComponent(audioId)}/file`;
  }

  getVoiceReferenceUrl(voiceId: string): string {
    return `${this.baseUrl}/api/v1/voices/${encodeURIComponent(voiceId)}/reference`;
  }

  private async request<T>(path: string, init?: RequestInit, timeoutMs = 30000): Promise<T> {
    const isFormData = typeof FormData !== "undefined" && init?.body instanceof FormData;
    const controller = typeof AbortController !== "undefined" ? new AbortController() : null;
    const timer = controller ? setTimeout(() => controller.abort(), timeoutMs) : null;
    try {
      const response = await fetch(`${this.baseUrl}${path}`, {
        ...init,
        signal: init?.signal ?? controller?.signal,
        headers: {
          ...(isFormData ? {} : { "Content-Type": "application/json" }),
          ...(this.authToken ? { Authorization: `Bearer ${this.authToken}` } : {}),
          ...(init?.headers ?? {}),
        },
      });

    if (!response.ok) {
      let parsed: APIErrorResponse | null = null;
      try {
        parsed = (await response.json()) as APIErrorResponse;
      } catch {
        parsed = null;
      }
      if (parsed?.error) {
        throw new OVEApiError(
          parsed.error.message,
          parsed.error.code,
          response.status,
          parsed.error.request_id,
          parsed.error.details,
        );
      }
      throw new OVEApiError(
        `Request failed with status ${response.status}`,
        `HTTP_${response.status}`,
        response.status,
      );
    }

      if (response.status === 204) {
        return undefined as T;
      }

      return (await response.json()) as T;
    } finally {
      if (timer) clearTimeout(timer);
    }
  }

  getSystemStatus(): Promise<SystemStatus> {
    return this.request<SystemStatus>("/api/v1/system/status");
  }

  listEngines(): Promise<EngineInfo[]> {
    return this.request<EngineInfo[]>("/api/v1/engines");
  }

  installEngine(slugOrId: string): Promise<{ status: string; slug: string; message: string }> {
    return this.request(`/api/v1/engines/${encodeURIComponent(slugOrId)}/install`, {
      method: "POST",
    });
  }

  loadEngine(
    slugOrId: string,
    device: string = "auto",
  ): Promise<{ slug: string; runtime_status: string; active_device: string; warnings: string[] }> {
    return this.request(`/api/v1/engines/${encodeURIComponent(slugOrId)}/load`, {
      method: "POST",
      body: JSON.stringify({ device }),
    });
  }

  unloadEngine(slugOrId: string): Promise<{ slug: string; runtime_status: string }> {
    return this.request(`/api/v1/engines/${encodeURIComponent(slugOrId)}/unload`, {
      method: "POST",
    });
  }

  createGeneration(payload: {
    model_slug: string;
    text: string;
    project_id?: string;
    voice_profile_id?: string;
    voice_design_prompt?: string;
    cfg_value?: number;
    inference_timesteps?: number;
    seed?: number;
    normalize_indonesian?: boolean;
    execution_route?: "local" | "cloud" | "auto";
  }): Promise<GenerationJob> {
    return this.request<GenerationJob>("/api/v1/generations", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  }

  getJob(jobId: string): Promise<GenerationJob> {
    return this.request<GenerationJob>(`/api/v1/jobs/${encodeURIComponent(jobId)}`);
  }

  cancelJob(jobId: string): Promise<GenerationJob> {
    return this.request<GenerationJob>(`/api/v1/jobs/${encodeURIComponent(jobId)}/cancel`, {
      method: "POST",
    });
  }

  retryJob(jobId: string): Promise<GenerationJob> {
    return this.request<GenerationJob>(`/api/v1/jobs/${encodeURIComponent(jobId)}/retry`, {
      method: "POST",
    });
  }

  analyzeVoiceAudio(file: File): Promise<AudioAnalysis> {
    const formData = new FormData();
    formData.append("file", file);
    return this.request<AudioAnalysis>("/api/v1/voices/analyze", {
      method: "POST",
      body: formData,
    });
  }

  listVoices(includeArchived = false): Promise<VoiceProfile[]> {
    const query = includeArchived ? "?include_archived=true" : "";
    return this.request<VoiceProfile[]>(`/api/v1/voices${query}`);
  }

  createVoice(formData: FormData): Promise<VoiceProfile> {
    return this.request<VoiceProfile>("/api/v1/voices", {
      method: "POST",
      body: formData,
    });
  }

  addVoiceReference(voiceId: string, formData: FormData): Promise<VoiceProfile> {
    return this.request<VoiceProfile>(
      `/api/v1/voices/${encodeURIComponent(voiceId)}/references`,
      {
        method: "POST",
        body: formData,
      },
    );
  }

  setPrimaryVoiceReference(voiceId: string, refId: string): Promise<VoiceProfile> {
    return this.request<VoiceProfile>(
      `/api/v1/voices/${encodeURIComponent(voiceId)}/references/${encodeURIComponent(refId)}/primary`,
      { method: "PATCH" },
    );
  }

  deleteVoiceReference(voiceId: string, refId: string): Promise<void> {
    return this.request<void>(
      `/api/v1/voices/${encodeURIComponent(voiceId)}/references/${encodeURIComponent(refId)}`,
      { method: "DELETE" },
    );
  }

  evaluateVoiceIdentity(
    voiceId: string,
    audioAssetId?: string,
  ): Promise<{
    voice_profile_id: string;
    audio_asset_id: string;
    similarity_score: number;
    spectral_similarity: number;
    pitch_proximity: number;
    verdict: string;
    details: Record<string, unknown>;
  }> {
    return this.request(
      `/api/v1/voices/${encodeURIComponent(voiceId)}/evaluate-identity`,
      {
        method: "POST",
        body: JSON.stringify(audioAssetId ? { audio_asset_id: audioAssetId } : {}),
      },
    );
  }

  previewVoice(voiceId: string, text?: string): Promise<GenerationJob> {
    return this.request<GenerationJob>(`/api/v1/voices/${encodeURIComponent(voiceId)}/preview`, {
      method: "POST",
      body: JSON.stringify(text ? { text } : {}),
    });
  }

  updateVoice(
    voiceId: string,
    payload: {
      name?: string;
      description?: string;
      language?: string;
      category?: string;
      model_slug?: string;
      transcript?: string;
      is_archived?: boolean;
    },
  ): Promise<VoiceProfile> {
    return this.request<VoiceProfile>(`/api/v1/voices/${encodeURIComponent(voiceId)}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  }

  deleteVoice(voiceId: string): Promise<void> {
    return this.request<void>(`/api/v1/voices/${encodeURIComponent(voiceId)}`, {
      method: "DELETE",
    });
  }

  listProjects(): Promise<Project[]> {
    return this.request<Project[]>("/api/v1/projects");
  }

  createProject(payload: {
    title: string;
    description?: string;
    language?: string;
  }): Promise<Project> {
    return this.request<Project>("/api/v1/projects", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  }

  updateProject(
    projectId: string,
    payload: { title?: string; description?: string; status?: string },
  ): Promise<Project> {
    return this.request<Project>(`/api/v1/projects/${encodeURIComponent(projectId)}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  }

  deleteProject(projectId: string): Promise<void> {
    return this.request<void>(`/api/v1/projects/${encodeURIComponent(projectId)}`, {
      method: "DELETE",
    });
  }

  createScript(
    projectId: string,
    payload: {
      title: string;
      raw_text: string;
      voice_profile_id?: string;
      max_chars_per_segment?: number;
    },
  ): Promise<ScriptDetail> {
    return this.request<ScriptDetail>(`/api/v1/projects/${encodeURIComponent(projectId)}/scripts`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  }

  listProjectScripts(projectId: string): Promise<ScriptDetail[]> {
    return this.request<ScriptDetail[]>(
      `/api/v1/projects/${encodeURIComponent(projectId)}/scripts`,
    );
  }

  getScript(scriptId: string): Promise<ScriptDetail> {
    return this.request<ScriptDetail>(`/api/v1/scripts/${encodeURIComponent(scriptId)}`);
  }

  updateSegment(
    segmentId: string,
    payload: { text?: string; voice_profile_id?: string },
  ): Promise<ScriptSegment> {
    return this.request<ScriptSegment>(`/api/v1/segments/${encodeURIComponent(segmentId)}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  }

  regenerateSegment(segmentId: string): Promise<GenerationJob> {
    return this.request<GenerationJob>(
      `/api/v1/segments/${encodeURIComponent(segmentId)}/generate`,
      { method: "POST" },
    );
  }

  generateScriptSegments(scriptId: string): Promise<GenerationJob[]> {
    return this.request<GenerationJob[]>(
      `/api/v1/scripts/${encodeURIComponent(scriptId)}/generate`,
      { method: "POST" },
    );
  }

  recoverScriptSegments(scriptId: string): Promise<GenerationJob[]> {
    return this.request<GenerationJob[]>(
      `/api/v1/scripts/${encodeURIComponent(scriptId)}/recover`,
      { method: "POST" },
    );
  }

  mergeScriptAudio(scriptId: string, pauseMs: number = 200): Promise<ScriptMergeResult> {
    return this.request<ScriptMergeResult>(
      `/api/v1/scripts/${encodeURIComponent(scriptId)}/merge`,
      {
        method: "POST",
        body: JSON.stringify({ pause_ms: pauseMs }),
      },
    );
  }

  listPronunciationRules(): Promise<PronunciationRule[]> {
    return this.request<PronunciationRule[]>("/api/v1/pronunciation");
  }

  createPronunciationRule(payload: {
    pattern: string;
    replacement: string;
    rule_type?: string;
    language?: string;
    notes?: string;
  }): Promise<PronunciationRule> {
    return this.request<PronunciationRule>("/api/v1/pronunciation", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  }

  deletePronunciationRule(ruleId: string): Promise<void> {
    return this.request<void>(`/api/v1/pronunciation/${encodeURIComponent(ruleId)}`, {
      method: "DELETE",
    });
  }

  normalizeIndonesianText(text: string): Promise<NLPNormalizeResult> {
    return this.request<NLPNormalizeResult>("/api/v1/nlp/normalize", {
      method: "POST",
      body: JSON.stringify({ text, language: "id-ID", use_custom_dictionary: true }),
    });
  }

  listPresets(): Promise<VoicePreset[]> {
    return this.request<VoicePreset[]>("/api/v1/presets");
  }

  createPreset(payload: {
    name: string;
    style: string;
    parameters: DirectionSettings;
  }): Promise<VoicePreset> {
    return this.request<VoicePreset>("/api/v1/presets", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  }

  deletePreset(presetId: string): Promise<void> {
    return this.request<void>(`/api/v1/presets/${encodeURIComponent(presetId)}`, {
      method: "DELETE",
    });
  }

  validateDirection(model_slug: string, settings: DirectionSettings): Promise<DirectionPlan> {
    return this.request<DirectionPlan>("/api/v1/direction/validate", {
      method: "POST",
      body: JSON.stringify({ model_slug, settings }),
    });
  }

  listAudioAssets(projectId?: string): Promise<AudioAssetItem[]> {
    const query = projectId ? `?project_id=${encodeURIComponent(projectId)}` : "";
    return this.request<AudioAssetItem[]>(`/api/v1/audio${query}`);
  }

  editAudioAsset(audioId: string, payload: AudioEditPayload): Promise<AudioAssetItem> {
    return this.request<AudioAssetItem>(`/api/v1/audio/${encodeURIComponent(audioId)}/edit`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  }

  mergeAudioAssets(payload: {
    project_id?: string;
    asset_ids: string[];
    pause_ms?: number;
    output_format?: "wav" | "flac" | "mp3";
  }): Promise<AudioAssetItem> {
    return this.request<AudioAssetItem>("/api/v1/audio/merge", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  }

  getHybridConfig(): Promise<HybridInfraConfig> {
    return this.request<HybridInfraConfig>("/api/v1/infrastructure/config");
  }

  updateHybridConfig(payload: {
    local_only: boolean;
    cloud_endpoint: string;
    cloud_auth_token?: string;
    allow_cloud_upload: boolean;
    fallback_to_local: boolean;
  }): Promise<HybridInfraConfig> {
    return this.request<HybridInfraConfig>("/api/v1/infrastructure/config", {
      method: "PUT",
      body: JSON.stringify(payload),
    });
  }

  testCloudConnection(): Promise<CloudTestResult> {
    return this.request<CloudTestResult>("/api/v1/infrastructure/cloud/test", {
      method: "POST",
    });
  }

  getRuntimeStatus(): Promise<{
    mode: string;
    local_only: boolean;
    cloud_configured: boolean;
    cloud_endpoint: string;
    allow_cloud_upload: boolean;
    fallback_to_local: boolean;
    loaded_local_models: string[];
    privacy_posture: string;
    job_route_counts: Record<string, number>;
  }> {
    return this.request("/api/v1/infrastructure/runtime-status");
  }

  evaluateQuality(payload: {
    audio_asset_id?: string;
    reference_voice_id?: string;
    include_nlp_eval?: boolean;
  } = {}): Promise<Record<string, unknown>> {
    return this.request("/api/v1/system/evaluate-quality", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  }

  listAuditLogs(limit: number = 25): Promise<
    Array<{
      id: string;
      action: string;
      resource_type: string;
      resource_id: string | null;
      details: Record<string, unknown>;
      created_at: string;
    }>
  > {
    return this.request(`/api/v1/system/audit-logs?limit=${limit}`);
  }

  createWorkspaceBackup(): Promise<{ filename: string; path: string; size_bytes: number }> {
    return this.request("/api/v1/system/backup", { method: "POST" });
  }

  analyzePronunciationRisks(text: string): Promise<{
    risk_count: number;
    risks: Array<{ token: string; category: string }>;
    normalized_preview: string;
  }> {
    return this.request("/api/v1/nlp/analyze-risks", {
      method: "POST",
      body: JSON.stringify({ text, language: "id-ID", use_custom_dictionary: true }),
    });
  }

  importScript(
    projectId: string,
    payload: { title: string; content: string; source_format: "markdown" | "csv" },
  ): Promise<ScriptDetail> {
    return this.request<ScriptDetail>(
      `/api/v1/projects/${encodeURIComponent(projectId)}/scripts/import`,
      { method: "POST", body: JSON.stringify(payload) },
    );
  }

  getScriptSubtitleUrl(scriptId: string, format: "srt" | "vtt" = "srt"): string {
    return `${this.baseUrl}/api/v1/scripts/${encodeURIComponent(scriptId)}/subtitles?format=${format}`;
  }

  getStorageUsage(): Promise<{
    models_bytes: number;
    cache_bytes: number;
    voices_bytes: number;
    projects_bytes: number;
    backups_bytes: number;
    database_bytes: number;
  }> {
    return this.request("/api/v1/system/storage");
  }

  clearCache(): Promise<{ removed_files: number; reclaimed_bytes: number }> {
    return this.request("/api/v1/system/cache", { method: "DELETE" });
  }

  listJobs(limit: number = 25): Promise<GenerationJob[]> {
    return this.request<GenerationJob[]>(`/api/v1/jobs?limit=${limit}`);
  }

  mixAudioWithBgm(audioId: string, formData: FormData): Promise<AudioAssetItem> {
    return this.request<AudioAssetItem>(
      `/api/v1/audio/${encodeURIComponent(audioId)}/mix-bgm`,
      { method: "POST", body: formData },
    );
  }

  importPronunciationRules(
    items: Array<{
      pattern: string;
      replacement: string;
      rule_type?: string;
      language?: string;
      is_enabled?: boolean;
      notes?: string;
    }>,
  ): Promise<{ imported: number; updated: number }> {
    return this.request("/api/v1/pronunciation/import", {
      method: "POST",
      body: JSON.stringify(items),
    });
  }

  deleteAudioAsset(audioId: string): Promise<void> {
    return this.request<void>(`/api/v1/audio/${encodeURIComponent(audioId)}`, {
      method: "DELETE",
    });
  }

  updateVoiceConsent(
    voiceId: string,
    payload: {
      consent_status: "authorized" | "revoked";
      consent_scope?: string;
      notes?: string;
    },
  ): Promise<VoiceProfile> {
    return this.request<VoiceProfile>(
      `/api/v1/voices/${encodeURIComponent(voiceId)}/consent`,
      {
        method: "PATCH",
        body: JSON.stringify(payload),
      },
    );
  }

  getDiagnostics(): Promise<Record<string, unknown>> {
    return this.request<Record<string, unknown>>("/api/v1/system/diagnostics");
  }

  getNlpProfiles(): Promise<
    Array<{
      id: string;
      label: string;
      delivery_style: string;
      pace: number;
      intensity: number;
      comma_pause_ms: number;
      full_stop_pause_ms: number;
      paragraph_pause_ms: number;
      max_chars_per_breath: number;
      emphasis_mode: string;
      narrative_delivery_hint: string;
    }>
  > {
    return this.request("/api/v1/nlp/profiles");
  }

  inspectIndonesianText(payload: {
    text: string;
    language?: string;
    profile_id?: string;
    model_slug?: string;
    project_id?: string;
    use_custom_dictionary?: boolean;
  }): Promise<{
    original_text: string;
    cleaned_text: string;
    normalized_text: string;
    context_resolved_text: string;
    final_tts_text: string;
    g2p_ipa: string;
    g2p_syllables: string;
    profile_id: string;
    model_slug: string;
    ambiguous_resolutions: Array<{
      token: string;
      position: number;
      selected_sense: string;
      ipa_hint: string;
      confidence: number;
      layer_used: string;
      needs_review: boolean;
      reason: string;
    }>;
    flagged_for_review: Array<{
      token: string;
      confidence: number;
      reason: string;
    }>;
    foreign_tokens: Array<{
      token: string;
      category: string;
      replacement: string;
      was_adapted: boolean;
    }>;
    proper_names: string[];
    unknown_foreign_tokens: string[];
    adapted_segments: Array<{
      segment_id: string;
      original_text: string;
      processed_text: string;
      native_style_prompt: string | null;
      dsp_pace: number;
      dsp_trailing_pause_ms: number;
      supported_prosody: string[];
      unsupported_prosody: string[];
    }>;
    applied_rules: string[];
    warnings: string[];
  }> {
    return this.request("/api/v1/nlp/inspect", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  }

  getDirectionCapabilities(): Promise<{
    styles: string[];
    emotions: string[];
    models: Record<string, unknown>;
  }> {
    return this.request("/api/v1/direction/capabilities");
  }

  listDirectionProfiles(projectId?: string): Promise<DirectionProfile[]> {
    const query = projectId ? `?project_id=${encodeURIComponent(projectId)}` : "";
    return this.request<DirectionProfile[]>(`/api/v1/direction/profiles${query}`);
  }

  createDirectionProfile(payload: {
    project_id?: string;
    name: string;
    style?: string;
    emotion?: string;
    speaking_rate?: number;
    intensity?: number;
    pause_ms?: number;
    emphasis?: string;
    timeline_cues?: Record<string, unknown>[];
  }): Promise<DirectionProfile> {
    return this.request<DirectionProfile>("/api/v1/direction/profiles", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  }

  updateDirectionProfile(
    profileId: string,
    payload: Partial<{
      name: string;
      style: string;
      emotion: string;
      speaking_rate: number;
      intensity: number;
      pause_ms: number;
      emphasis: string;
      timeline_cues: Record<string, unknown>[];
    }>,
  ): Promise<DirectionProfile> {
    return this.request<DirectionProfile>(
      `/api/v1/direction/profiles/${encodeURIComponent(profileId)}`,
      {
        method: "PATCH",
        body: JSON.stringify(payload),
      },
    );
  }

  deleteDirectionProfile(profileId: string): Promise<void> {
    return this.request<void>(`/api/v1/direction/profiles/${encodeURIComponent(profileId)}`, {
      method: "DELETE",
    });
  }

  validateDirectionTimeline(
    model_slug: string,
    base_settings: DirectionSettings,
    timeline_cues: DirectionTimelineCue[],
  ): Promise<DirectionTimelinePlan> {
    return this.request<DirectionTimelinePlan>("/api/v1/direction/timeline/validate", {
      method: "POST",
      body: JSON.stringify({ model_slug, base_settings, timeline_cues }),
    });
  }

  updateDirectionProfileTimeline(
    profileId: string,
    timeline_cues: DirectionTimelineCue[],
  ): Promise<DirectionProfile> {
    return this.request<DirectionProfile>(
      `/api/v1/direction/profiles/${encodeURIComponent(profileId)}/timeline`,
      {
        method: "PUT",
        body: JSON.stringify({ timeline_cues }),
      },
    );
  }

  listComposerProjects(projectId?: string): Promise<ComposerProject[]> {
    const query = projectId ? `?project_id=${encodeURIComponent(projectId)}` : "";
    return this.request<ComposerProject[]>(`/api/v1/composer/projects${query}`);
  }

  createComposerProject(payload: {
    project_id?: string;
    title: string;
    mode?: "basic" | "advanced";
  }): Promise<ComposerProject> {
    return this.request<ComposerProject>("/api/v1/composer/projects", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  }

  getComposerProject(composerId: string): Promise<ComposerProject> {
    return this.request<ComposerProject>(
      `/api/v1/composer/projects/${encodeURIComponent(composerId)}`,
    );
  }

  updateComposerProject(
    composerId: string,
    payload: Partial<{
      title: string;
      mode: "basic" | "advanced";
      master_sample_rate: number;
      master_lufs_target: number;
      timeline_state: Record<string, unknown>;
    }>,
  ): Promise<ComposerProject> {
    return this.request<ComposerProject>(
      `/api/v1/composer/projects/${encodeURIComponent(composerId)}`,
      {
        method: "PATCH",
        body: JSON.stringify(payload),
      },
    );
  }

  addComposerTrack(
    composerId: string,
    payload: {
      name: string;
      track_type?: "narration" | "music" | "sfx" | "ambience";
      volume_db?: number;
      pan?: number;
    },
  ): Promise<AudioTrack> {
    return this.request<AudioTrack>(
      `/api/v1/composer/projects/${encodeURIComponent(composerId)}/tracks`,
      {
        method: "POST",
        body: JSON.stringify(payload),
      },
    );
  }

  updateComposerTrack(
    trackId: string,
    payload: Partial<{
      name: string;
      order_index: number;
      volume_db: number;
      pan: number;
      is_muted: boolean;
      is_solo: boolean;
      fx_chain: Record<string, unknown>;
      automation: Record<string, unknown>[];
    }>,
  ): Promise<AudioTrack> {
    return this.request<AudioTrack>(`/api/v1/composer/tracks/${encodeURIComponent(trackId)}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  }

  addComposerClip(
    trackId: string,
    payload: {
      audio_asset_id: string;
      segment_id?: string;
      start_ms?: number;
      trim_start_ms?: number;
      trim_end_ms?: number;
      fade_in_ms?: number;
      fade_out_ms?: number;
      gain_db?: number;
    },
  ): Promise<AudioClip> {
    return this.request<AudioClip>(`/api/v1/composer/tracks/${encodeURIComponent(trackId)}/clips`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  }

  updateComposerClip(
    clipId: string,
    payload: Partial<{
      start_ms: number;
      trim_start_ms: number;
      trim_end_ms: number;
      fade_in_ms: number;
      fade_out_ms: number;
      gain_db: number;
    }>,
  ): Promise<AudioClip> {
    return this.request<AudioClip>(`/api/v1/composer/clips/${encodeURIComponent(clipId)}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  }

  deleteComposerClip(clipId: string): Promise<void> {
    return this.request<void>(`/api/v1/composer/clips/${encodeURIComponent(clipId)}`, {
      method: "DELETE",
    });
  }

  stitchComposerClips(
    composerId: string,
    payload: { track_id?: string; clip_ids?: string[]; silence_gap_ms?: number },
  ): Promise<ComposerProject> {
    return this.request<ComposerProject>(
      `/api/v1/composer/projects/${encodeURIComponent(composerId)}/stitch`,
      {
        method: "POST",
        body: JSON.stringify(payload),
      },
    );
  }

  exportComposerProject(
    composerId: string,
    payload: {
      export_scope?: "full_mix" | "per_track";
      output_format?: "wav" | "flac" | "mp3";
      leading_silence_ms?: number;
      trailing_silence_ms?: number;
      normalize_loudness?: boolean;
    },
  ): Promise<ExportJob> {
    return this.request<ExportJob>(
      `/api/v1/composer/projects/${encodeURIComponent(composerId)}/export`,
      {
        method: "POST",
        body: JSON.stringify(payload),
      },
    );
  }

  splitComposerClip(clipId: string, splitOffsetMs: number): Promise<AudioClip[]> {
    return this.request<AudioClip[]>(
      `/api/v1/composer/clips/${encodeURIComponent(clipId)}/split`,
      {
        method: "POST",
        body: JSON.stringify({ split_offset_ms: splitOffsetMs }),
      },
    );
  }

  meterComposerProject(composerId: string): Promise<{
    peak_dbfs: number;
    rms_dbfs: number;
    estimated_lufs: number;
    dynamic_range_db: number;
  }> {
    return this.request(
      `/api/v1/composer/projects/${encodeURIComponent(composerId)}/meter`,
      { method: "POST" },
    );
  }

  integratedComposeProject(
    projectId: string,
    payload: {
      script_id: string;
      title?: string;
      mode?: "basic" | "advanced";
      silence_gap_ms?: number;
      bgm_asset_id?: string;
      bgm_volume_db?: number;
      sfx_asset_id?: string;
      sfx_start_ms?: number;
    },
  ): Promise<ComposerProject> {
    return this.request<ComposerProject>(
      `/api/v1/projects/${encodeURIComponent(projectId)}/integrated-compose`,
      {
        method: "POST",
        body: JSON.stringify(payload),
      },
    );
  }

  listOlieLanguages(): Promise<
    Array<{
      language_code: string;
      name: string;
      native_name: string;
      status: string;
      is_default: boolean;
      capabilities: Record<string, boolean>;
    }>
  > {
    return this.request("/api/v1/olie/languages");
  }

  getOlieProfiles(language: string = "id-ID"): Promise<
    Array<{
      id: string;
      label: string;
      delivery_style: string;
      pace: number;
      intensity: number;
      comma_pause_ms: number;
      full_stop_pause_ms: number;
      paragraph_pause_ms: number;
      max_chars_per_breath: number;
      emphasis_mode: string;
      narrative_delivery_hint: string;
    }>
  > {
    return this.request(`/api/v1/olie/profiles?language=${encodeURIComponent(language)}`);
  }

  inspectOlieText(payload: {
    text: string;
    language?: string;
    profile_id?: string;
    model_slug?: string;
    project_id?: string;
    use_custom_dictionary?: boolean;
  }): Promise<Record<string, unknown>> {
    return this.request("/api/v1/olie/inspect", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  }

  normalizeOlieText(
    text: string,
    language: string = "id-ID",
  ): Promise<NLPNormalizeResult> {
    return this.request<NLPNormalizeResult>("/api/v1/olie/normalize", {
      method: "POST",
      body: JSON.stringify({ text, language, use_custom_dictionary: true }),
    });
  }
}
