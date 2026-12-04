import { DEFAULT_API_BASE_URL } from "@ove/configuration";
import type {
  APIErrorResponse,
  AudioAnalysis,
  EngineInfo,
  GenerationJob,
  Project,
  PronunciationRule,
  SystemStatus,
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

  constructor(baseUrl: string = DEFAULT_API_BASE_URL) {
    this.baseUrl = baseUrl.replace(/\/+$/, "");
  }

  setBaseUrl(baseUrl: string): void {
    this.baseUrl = baseUrl.replace(/\/+$/, "");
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

  private async request<T>(path: string, init?: RequestInit): Promise<T> {
    const isFormData = typeof FormData !== "undefined" && init?.body instanceof FormData;
    const response = await fetch(`${this.baseUrl}${path}`, {
      ...init,
      headers: {
        ...(isFormData ? {} : { "Content-Type": "application/json" }),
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
  }): Promise<GenerationJob> {
    return this.request<GenerationJob>("/api/v1/generations", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  }

  getJob(jobId: string): Promise<GenerationJob> {
    return this.request<GenerationJob>(`/api/v1/jobs/${encodeURIComponent(jobId)}`);
  }

  analyzeVoiceAudio(file: File): Promise<AudioAnalysis> {
    const formData = new FormData();
    formData.append("file", file);
    return this.request<AudioAnalysis>("/api/v1/voices/analyze", {
      method: "POST",
      body: formData,
    });
  }

  listVoices(): Promise<VoiceProfile[]> {
    return this.request<VoiceProfile[]>("/api/v1/voices");
  }

  createVoice(formData: FormData): Promise<VoiceProfile> {
    return this.request<VoiceProfile>("/api/v1/voices", {
      method: "POST",
      body: formData,
    });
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

  normalizeIndonesianText(text: string): Promise<import("@ove/shared-types").NLPNormalizeResult> {
    return this.request("/api/v1/nlp/normalize", {
      method: "POST",
      body: JSON.stringify({ text, language: "id-ID", use_custom_dictionary: true }),
    });
  }

  listPresets(): Promise<import("@ove/shared-types").VoicePreset[]> {
    return this.request("/api/v1/presets");
  }

  createPreset(payload: {
    name: string;
    style: string;
    parameters: import("@ove/shared-types").DirectionSettings;
  }): Promise<import("@ove/shared-types").VoicePreset> {
    return this.request("/api/v1/presets", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  }

  deletePreset(presetId: string): Promise<void> {
    return this.request(`/api/v1/presets/${encodeURIComponent(presetId)}`, {
      method: "DELETE",
    });
  }

  validateDirection(
    model_slug: string,
    settings: import("@ove/shared-types").DirectionSettings,
  ): Promise<import("@ove/shared-types").DirectionPlan> {
    return this.request("/api/v1/direction/validate", {
      method: "POST",
      body: JSON.stringify({ model_slug, settings }),
    });
  }
}
