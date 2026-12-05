import { OVEApiClient } from "@ove/api-client";
import { DEFAULT_API_BASE_URL } from "@ove/configuration";
import type {
  EngineInfo,
  Project,
  PronunciationRule,
  StudioRouteId,
  SystemStatus,
  VoiceProfile,
} from "@ove/shared-types";
import { create } from "zustand";
import { persist } from "zustand/middleware";

export type ThemeMode = "dark" | "light";

interface StudioState {
  theme: ThemeMode;
  activeRoute: StudioRouteId;
  apiBaseUrl: string;
  systemStatus: SystemStatus | null;
  engines: EngineInfo[];
  voices: VoiceProfile[];
  projects: Project[];
  pronunciationRules: PronunciationRule[];
  isLoading: boolean;
  errorMessage: string | null;
  setTheme: (theme: ThemeMode) => void;
  toggleTheme: () => void;
  setActiveRoute: (route: StudioRouteId) => void;
  setApiBaseUrl: (url: string) => void;
  refreshAll: () => Promise<void>;
  createProject: (title: string, description?: string) => Promise<void>;
  createVoice: (formData: FormData) => Promise<VoiceProfile>;
  updateVoice: (
    voiceId: string,
    payload: {
      name?: string;
      description?: string;
      language?: string;
      category?: string;
      model_slug?: string;
      transcript?: string;
    },
  ) => Promise<VoiceProfile>;
  deleteVoice: (voiceId: string) => Promise<void>;
  createPronunciationRule: (payload: {
    pattern: string;
    replacement: string;
    rule_type?: string;
    notes?: string;
  }) => Promise<void>;
}

const client = new OVEApiClient(DEFAULT_API_BASE_URL);

export const useStudioStore = create<StudioState>()(
  persist(
    (set, get) => ({
      theme: "dark",
      activeRoute: "dashboard",
      apiBaseUrl: DEFAULT_API_BASE_URL,
      systemStatus: null,
      engines: [],
      voices: [],
      projects: [],
      pronunciationRules: [],
      isLoading: false,
      errorMessage: null,

      setTheme: (theme) => set({ theme }),
      toggleTheme: () => set((state) => ({ theme: state.theme === "dark" ? "light" : "dark" })),
      setActiveRoute: (activeRoute) => set({ activeRoute }),
      setApiBaseUrl: (apiBaseUrl) => {
        client.setBaseUrl(apiBaseUrl);
        set({ apiBaseUrl });
      },

      refreshAll: async () => {
        const baseUrl = get().apiBaseUrl;
        client.setBaseUrl(baseUrl);
        set({ isLoading: true, errorMessage: null });
        try {
          const systemStatus = await client.getSystemStatus();
          const [engines, voices, projects, pronunciationRules] = await Promise.all([
            client.listEngines(),
            client.listVoices(),
            client.listProjects(),
            client.listPronunciationRules(),
          ]);
          set({
            systemStatus,
            engines,
            voices,
            projects,
            pronunciationRules,
            isLoading: false,
          });
        } catch (err) {
          const raw = err instanceof Error ? err.message : "";
          const isOffline =
            !raw ||
            /failed to fetch|networkerror|connection|refused|offline/i.test(raw);
          const message = isOffline
            ? `Backend lokal tidak aktif di ${baseUrl}. Jalankan ./scripts/setup/dev.sh untuk menyalakan API + Web Studio.`
            : raw;
          set({ isLoading: false, errorMessage: message });
        }
      },

      createProject: async (title, description) => {
        client.setBaseUrl(get().apiBaseUrl);
        const created = await client.createProject({ title, description, language: "id-ID" });
        set((state) => ({ projects: [created, ...state.projects] }));
      },

      createVoice: async (formData) => {
        client.setBaseUrl(get().apiBaseUrl);
        const created = await client.createVoice(formData);
        set((state) => ({ voices: [created, ...state.voices] }));
        return created;
      },

      updateVoice: async (voiceId, payload) => {
        client.setBaseUrl(get().apiBaseUrl);
        const updated = await client.updateVoice(voiceId, payload);
        set((state) => ({
          voices: state.voices.map((v) => (v.id === voiceId ? updated : v)),
        }));
        return updated;
      },

      deleteVoice: async (voiceId) => {
        client.setBaseUrl(get().apiBaseUrl);
        await client.deleteVoice(voiceId);
        set((state) => ({ voices: state.voices.filter((v) => v.id !== voiceId) }));
      },

      createPronunciationRule: async (payload) => {
        client.setBaseUrl(get().apiBaseUrl);
        const created = await client.createPronunciationRule(payload);
        set((state) => {
          const others = state.pronunciationRules.filter((r) => r.id !== created.id);
          return { pronunciationRules: [...others, created].sort((a, b) => a.pattern.localeCompare(b.pattern)) };
        });
      },
    }),
    {
      name: "ove-studio-preferences",
      partialize: (state) => ({
        theme: state.theme,
        activeRoute: state.activeRoute,
        apiBaseUrl: state.apiBaseUrl,
      }),
    },
  ),
);
