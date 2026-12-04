import { STUDIO_ROUTES } from "@ove/configuration";
import { useEffect } from "react";

import { AppIcon } from "./components/AppIcon";
import { PhasePendingPanel } from "./components/PhasePendingPanel";
import { StatusBadge } from "./components/StatusBadge";
import { DashboardPage } from "./pages/DashboardPage";
import { EnginesPage } from "./pages/EnginesPage";
import { ProjectsPage } from "./pages/ProjectsPage";
import { SettingsPage } from "./pages/SettingsPage";
import { VoiceLibraryPage } from "./pages/VoiceLibraryPage";
import { useStudioStore } from "./store/useStudioStore";

export interface StudioAppProps {
  initialApiBaseUrl?: string;
  runtimeLabel?: string;
}

export function StudioApp({ initialApiBaseUrl, runtimeLabel = "Web Studio" }: StudioAppProps) {
  const {
    theme,
    toggleTheme,
    activeRoute,
    setActiveRoute,
    setApiBaseUrl,
    refreshAll,
    systemStatus,
    isLoading,
  } = useStudioStore();

  useEffect(() => {
    if (initialApiBaseUrl) {
      setApiBaseUrl(initialApiBaseUrl);
    }
    void refreshAll();
  }, [initialApiBaseUrl, refreshAll, setApiBaseUrl]);

  const currentRoute = STUDIO_ROUTES.find((r) => r.id === activeRoute) ?? STUDIO_ROUTES[0];

  const renderContent = () => {
    switch (activeRoute) {
      case "dashboard":
        return <DashboardPage />;
      case "projects":
        return <ProjectsPage />;
      case "voice-library":
        return <VoiceLibraryPage />;
      case "ai-engines":
        return <EnginesPage />;
      case "settings":
        return <SettingsPage />;
      case "voice-cloning":
        return (
          <PhasePendingPanel
            title="Voice Cloning Studio"
            phase="Phase 03"
            icon="Mic"
            summary="Upload authorized WAV, FLAC, or MP3 reference recordings, analyze audio quality, and condition voice profiles."
            requirements={[
              "Audio format & duration validation",
              "Sample rate, clipping & noise detection",
              "Model-specific voice conditioning",
              "Consent metadata recording",
            ]}
          />
        );
      case "text-to-speech":
        return (
          <PhasePendingPanel
            title="Indonesian Text to Speech & Long-Form Narration"
            phase="Phase 05 / Phase 07"
            icon="AudioLines"
            summary="Indonesian text normalization, segment-level generation queue, and voice consistency across long scripts."
            requirements={[
              "Indonesian number, currency & date normalizer",
              "Context-aware acronym & abbreviation rules",
              "Per-segment regeneration without full re-render",
              "Real-time WebSocket job progress",
            ]}
          />
        );
      case "voice-direction":
        return (
          <PhasePendingPanel
            title="Voice Direction Studio"
            phase="Phase 06"
            icon="Sliders"
            summary="Control speaking pace, pauses, and delivery styles using capability-verified model adapters."
            requirements={[
              "Model capability registry validation",
              "Documentary, storytelling & news presets",
              "Speaking pace & pause duration controls",
              "Persistent custom direction presets",
            ]}
          />
        );
      case "audio-editor":
        return (
          <PhasePendingPanel
            title="Audio Production Studio"
            phase="Phase 08"
            icon="Waves"
            summary="Non-destructive waveform editing, segment merging, loudness normalization, and WAV/FLAC/MP3 export."
            requirements={[
              "WaveSurfer.js interactive waveform",
              "Non-destructive trim & fade controls",
              "Multi-segment audio merging",
              "48 kHz WAV, FLAC & MP3 export",
            ]}
          />
        );
      default:
        return <DashboardPage />;
    }
  };

  return (
    <div
      data-theme={theme}
      className="min-h-screen bg-[var(--ove-bg)] text-[var(--ove-text-primary)] transition-colors"
    >
      <div className="mx-auto flex min-h-screen max-w-[1600px] flex-col md:flex-row">
        <aside className="w-full shrink-0 border-b border-[var(--ove-border)] bg-[var(--ove-surface)] p-4 md:w-64 md:border-b-0 md:border-r">
          <div className="flex items-center justify-between gap-2 pb-4">
            <div className="flex items-center gap-2.5">
              <div className="flex h-8 w-8 items-center justify-center rounded-full bg-[var(--ove-accent)] text-white">
                <AppIcon name="AudioLines" size={16} />
              </div>
              <div>
                <div className="text-sm font-medium leading-tight text-[var(--ove-text-primary)]">
                  Overthinker Voice
                </div>
                <div className="text-[11px] text-[var(--ove-text-muted)]">{runtimeLabel}</div>
              </div>
            </div>
          </div>

          <nav aria-label="Studio navigation" className="grid grid-cols-2 gap-1 sm:grid-cols-3 md:grid-cols-1">
            {STUDIO_ROUTES.map((route) => {
              const isActive = route.id === activeRoute;
              return (
                <button
                  key={route.id}
                  type="button"
                  onClick={() => setActiveRoute(route.id)}
                  className={`flex items-center gap-2.5 rounded-lg px-3 py-2 text-left text-xs font-medium transition-colors ${
                    isActive
                      ? "bg-[var(--ove-accent)]/15 text-[var(--ove-accent)]"
                      : "text-[var(--ove-text-secondary)] hover:bg-[var(--ove-surface-alt)] hover:text-[var(--ove-text-primary)]"
                  }`}
                >
                  <AppIcon name={route.icon} size={16} />
                  <span className="truncate">{route.label}</span>
                </button>
              );
            })}
          </nav>
        </aside>

        <div className="flex min-w-0 flex-1 flex-col">
          <header className="sticky top-0 z-20 flex flex-wrap items-center justify-between gap-3 border-b border-[var(--ove-border)] bg-[var(--ove-surface)]/90 px-6 py-4 backdrop-blur-md">
            <div>
              <h1 className="text-base font-medium text-[var(--ove-text-primary)]">
                {currentRoute.label}
              </h1>
              <p className="text-xs text-[var(--ove-text-secondary)]">{currentRoute.description}</p>
            </div>
            <div className="flex items-center gap-2.5">
              <StatusBadge
                tone={systemStatus?.database_connected ? "success" : "neutral"}
                label={systemStatus?.database_connected ? "Local API Ready" : "API Disconnected"}
              />
              <button
                type="button"
                onClick={() => void refreshAll()}
                disabled={isLoading}
                className="inline-flex items-center gap-1.5 rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-1.5 text-xs font-medium text-[var(--ove-text-primary)] transition-colors hover:border-[var(--ove-accent)] disabled:opacity-50"
              >
                <AppIcon name="RefreshCw" size={14} className={isLoading ? "animate-spin" : ""} />
                Refresh
              </button>
              <button
                type="button"
                onClick={toggleTheme}
                aria-label="Toggle theme"
                className="inline-flex items-center justify-center rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] p-1.5 text-[var(--ove-text-secondary)] transition-colors hover:text-[var(--ove-text-primary)]"
              >
                <AppIcon name={theme === "dark" ? "Sun" : "Moon"} size={15} />
              </button>
            </div>
          </header>

          <main className="flex-1 p-6">{renderContent()}</main>
        </div>
      </div>
    </div>
  );
}
