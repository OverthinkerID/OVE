import type { StudioRouteId } from "@ove/shared-types";

export interface StudioRouteConfig {
  id: StudioRouteId;
  label: string;
  icon: string;
  description: string;
  phase: string;
}

const DEFAULT_API_HOST = "127.0.0.1";
const DEFAULT_API_PORT = 8765;
export const DEFAULT_API_BASE_URL = `http://${DEFAULT_API_HOST}:${DEFAULT_API_PORT}`;

export const STUDIO_ROUTES: StudioRouteConfig[] = [
  {
    id: "dashboard",
    label: "Dashboard",
    icon: "LayoutDashboard",
    description: "System status, hardware capability, and workspace overview",
    phase: "Phase 01",
  },
  {
    id: "integrated-studio",
    label: "Integrated Studio",
    icon: "Sparkles",
    description: "End-to-end workflow: Project, Script, Voice, Direction, NLP, TTS, Composer & Export",
    phase: "Phase 08",
  },
  {
    id: "voice-cloning",
    label: "Voice Cloning Studio",
    icon: "Mic",
    description: "Reference audio analysis and authorized voice cloning",
    phase: "Phase 03",
  },
  {
    id: "voice-library",
    label: "Voice Library",
    icon: "Users",
    description: "Persistent voice profiles, consent status, and compatibility",
    phase: "Phase 04",
  },
  {
    id: "indonesian-nlp",
    label: "Indonesian NLP Studio",
    icon: "FileText",
    description: "Normalization, G2P phonemes, homograph context, and 9 narrative profiles",
    phase: "Phase 07",
  },
  {
    id: "text-to-speech",
    label: "Text to Speech",
    icon: "AudioLines",
    description: "Indonesian-first speech synthesis and long-form narration",
    phase: "Phase 05 / 07",
  },
  {
    id: "voice-direction",
    label: "Voice Direction",
    icon: "Sliders",
    description: "Delivery styles, speaking pace, and expression presets",
    phase: "Phase 06",
  },
  {
    id: "audio-editor",
    label: "Audio Editor",
    icon: "Waves",
    description: "Waveform inspection, segment merging, and studio export",
    phase: "Phase 08",
  },
  {
    id: "projects",
    label: "Projects",
    icon: "FolderKanban",
    description: "Persistent narration projects and local storage directories",
    phase: "Phase 01 / 07",
  },
  {
    id: "ai-engines",
    label: "AI Engine Manager",
    icon: "Cpu",
    description: "Model adapters, downloads, verification, and hardware routing",
    phase: "Phase 02 / 09",
  },
  {
    id: "settings",
    label: "Settings",
    icon: "Settings",
    description: "Local storage path, privacy mode, and pronunciation rules",
    phase: "Phase 01",
  },
];

export function formatBytes(bytes: number): string {
  if (!Number.isFinite(bytes) || bytes <= 0) return "0 B";
  const units = ["B", "KB", "MB", "GB", "TB"];
  const index = Math.min(Math.floor(Math.log(bytes) / Math.log(1024)), units.length - 1);
  const value = bytes / Math.pow(1024, index);
  return `${value.toFixed(index >= 2 ? 1 : 0)} ${units[index]}`;
}
