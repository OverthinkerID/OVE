import { OVEApiClient } from "@ove/api-client";
import { STUDIO_ROUTES } from "@ove/configuration";
import { useEffect, useState } from "react";

import { AppIcon, OVEMonogram } from "./components/AppIcon";
import { StatusBadge } from "./components/StatusBadge";
import { ToastProvider, useToast } from "./components/ToastContext";
import { AudioEditorPage } from "./pages/AudioEditorPage";
import { DashboardPage } from "./pages/DashboardPage";
import { EnginesPage } from "./pages/EnginesPage";
import { IndonesianNlpStudioPage } from "./pages/IndonesianNlpStudioPage";
import { IntegratedStudioPage } from "./pages/IntegratedStudioPage";
import { ProjectsPage } from "./pages/ProjectsPage";
import { SettingsPage } from "./pages/SettingsPage";
import { TextToSpeechPage } from "./pages/TextToSpeechPage";
import { VoiceCloningPage } from "./pages/VoiceCloningPage";
import { VoiceDirectionPage } from "./pages/VoiceDirectionPage";
import { VoiceLibraryPage } from "./pages/VoiceLibraryPage";
import { useStudioStore } from "./store/useStudioStore";

export interface StudioAppProps {
  initialApiBaseUrl?: string;
  runtimeLabel?: string;
}

const MOBILE_SLOT_IDS = [
  "dashboard",
  "text-to-speech",
  "voice-cloning",
  "projects",
  "settings",
];

type TauriWindow = Window & {
  __TAURI_INTERNALS__?: {
    invoke?: (cmd: string, args?: Record<string, unknown>) => Promise<unknown>;
  };
};

function StudioShell({ initialApiBaseUrl, runtimeLabel = "Web Studio" }: StudioAppProps) {
  const {
    apiBaseUrl,
    theme,
    toggleTheme,
    activeRoute,
    setActiveRoute,
    setApiBaseUrl,
    refreshAll,
    systemStatus,
    isLoading,
    errorMessage,
  } = useStudioStore();

  const { showToast } = useToast();
  const [railCollapsed, setRailCollapsed] = useState(false);
  const [commandOpen, setCommandOpen] = useState(false);
  const [commandQuery, setCommandQuery] = useState("");
  const [privacyOpen, setPrivacyOpen] = useState(false);
  const [jobsOpen, setJobsOpen] = useState(false);
  const [recentJobs, setRecentJobs] = useState<
    Array<{ id: string; model_slug: string; status: string; progress_percent: number; created_at: string }>
  >([]);
  const [auditLogs, setAuditLogs] = useState<
    Array<{ id: string; action: string; resource_type: string; created_at: string }>
  >([]);
  const [sidecarBusy, setSidecarBusy] = useState(false);

  const isTauriRuntime =
    typeof window !== "undefined" && Boolean((window as TauriWindow).__TAURI_INTERNALS__);

  useEffect(() => {
    if (initialApiBaseUrl) {
      setApiBaseUrl(initialApiBaseUrl);
    }
    const boot = async () => {
      const tauriInvoke = (window as TauriWindow).__TAURI_INTERNALS__?.invoke;
      if (tauriInvoke) {
        try {
          await tauriInvoke("start_local_backend");
        } catch {
          // ignore if backend already active or python not bundled
        }
      }
      await refreshAll();
    };
    void boot();
  }, [initialApiBaseUrl, refreshAll, setApiBaseUrl]);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setCommandOpen((prev) => !prev);
      } else if (e.key === "Escape") {
        setCommandOpen(false);
        setPrivacyOpen(false);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, []);

  const handleToggleSidecar = async () => {
    const tauriInvoke = (window as TauriWindow).__TAURI_INTERNALS__?.invoke;
    if (!tauriInvoke) return;
    setSidecarBusy(true);
    try {
      if (systemStatus?.database_connected) {
        await tauriInvoke("stop_local_backend");
        showToast("Backend lokal dihentikan.", "info");
      } else {
        await tauriInvoke("start_local_backend");
        showToast("Backend lokal dinyalakan.", "success");
      }
      await refreshAll();
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Gagal mengatur sidecar backend", "error");
    } finally {
      setSidecarBusy(false);
    }
  };

  const openPrivacyDrawer = async () => {
    setPrivacyOpen(true);
    try {
      const apiClient = new OVEApiClient(apiBaseUrl);
      const rows = await apiClient.listAuditLogs(25);
      setAuditLogs(rows);
    } catch {
      setAuditLogs([]);
    }
  };

  const openJobsDrawer = async () => {
    setJobsOpen(true);
    try {
      const apiClient = new OVEApiClient(apiBaseUrl);
      const rows = await apiClient.listJobs(20);
      setRecentJobs(rows);
    } catch {
      setRecentJobs([]);
    }
  };

  const handleExportAuditLogs = () => {
    const blob = new Blob([JSON.stringify(auditLogs, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `ove-audit-logs-${new Date().toISOString().slice(0, 10)}.json`;
    a.click();
    URL.revokeObjectURL(url);
    showToast("Audit log JSON diekspor.", "success");
  };

  const currentRoute = STUDIO_ROUTES.find((r) => r.id === activeRoute) ?? STUDIO_ROUTES[0];
  const filteredRoutes = STUDIO_ROUTES.filter((r) =>
    r.label.toLowerCase().includes(commandQuery.trim().toLowerCase()),
  );
  const mobileRoutes = STUDIO_ROUTES.filter((r) => MOBILE_SLOT_IDS.includes(r.id));

  const renderContent = () => {
    switch (activeRoute) {
      case "dashboard":
        return <DashboardPage />;
      case "integrated-studio":
        return <IntegratedStudioPage />;
      case "projects":
        return <ProjectsPage />;
      case "voice-library":
        return <VoiceLibraryPage />;
      case "indonesian-nlp":
        return <IndonesianNlpStudioPage />;
      case "ai-engines":
        return <EnginesPage />;
      case "settings":
        return <SettingsPage />;
      case "text-to-speech":
        return <TextToSpeechPage />;
      case "voice-cloning":
        return <VoiceCloningPage />;
      case "voice-direction":
        return <VoiceDirectionPage />;
      case "audio-editor":
        return <AudioEditorPage />;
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
        <aside
          className={`hidden shrink-0 p-3 transition-all md:flex md:flex-col ${
            railCollapsed ? "w-[88px]" : "w-72"
          }`}
        >
          <div className="sticky top-3 flex h-[calc(100vh-24px)] flex-col rounded-2xl border border-[var(--ove-border)] bg-[var(--ove-surface)] p-3 shadow-sm">
            <div className="flex items-center justify-between gap-2 border-b border-[var(--ove-border)] pb-3">
              <div className="flex items-center gap-2.5 overflow-hidden">
                <div className="flex h-10 shrink-0 items-center justify-center rounded-xl bg-[#0F172A] px-2">
                  <OVEMonogram className="h-6 w-auto" />
                </div>
                {!railCollapsed && (
                  <div className="min-w-0">
                    <div className="truncate text-xs font-semibold tracking-tight text-[var(--ove-text-primary)]">
                      Overthinker Studio
                    </div>
                    <div className="truncate font-mono text-[10px] text-[var(--ove-text-muted)]">
                      {runtimeLabel}
                    </div>
                  </div>
                )}
              </div>
              <button
                type="button"
                onClick={() => setRailCollapsed((v) => !v)}
                aria-label={railCollapsed ? "Expand sidebar" : "Collapse sidebar"}
                className="rounded-lg p-1.5 text-[var(--ove-text-muted)] hover:bg-[var(--ove-surface-alt)] hover:text-[var(--ove-text-primary)]"
              >
                <AppIcon name={railCollapsed ? "PanelLeftOpen" : "PanelLeftClose"} size={15} />
              </button>
            </div>

            <nav
              aria-label="Studio navigation"
              className="mt-3 flex flex-1 flex-col gap-1 overflow-y-auto"
            >
              {STUDIO_ROUTES.map((route) => {
                const isActive = route.id === activeRoute;
                return (
                  <button
                    key={route.id}
                    type="button"
                    title={route.label}
                    aria-label={route.label}
                    onClick={() => setActiveRoute(route.id)}
                    className={`group relative flex items-center gap-3 rounded-xl px-3 py-2 text-left text-xs font-medium transition-colors ${
                      isActive
                        ? "bg-[var(--ove-accent)]/12 text-[var(--ove-accent)]"
                        : "text-[var(--ove-text-secondary)] hover:bg-[var(--ove-surface-alt)] hover:text-[var(--ove-text-primary)]"
                    } ${railCollapsed ? "justify-center px-2" : ""}`}
                  >
                    {isActive && !railCollapsed ? (
                      <span className="absolute left-0 top-2 bottom-2 w-1 rounded-r-full bg-[var(--ove-accent)]" />
                    ) : null}
                    <AppIcon name={route.icon} size={19} />
                    {!railCollapsed && <span className="truncate">{route.label}</span>}
                  </button>
                );
              })}
            </nav>

            {!railCollapsed ? (
              <div className="mt-3 rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] p-3 text-[11px]">
                <div className="font-medium text-[var(--ove-text-primary)]">VoxCPM 2 · 48 kHz</div>
                <div className="mt-0.5 text-[var(--ove-text-muted)]">
                  Indonesian NLP &amp; Local-First
                </div>
              </div>
            ) : null}
          </div>
        </aside>

        <div className="flex min-w-0 flex-1 flex-col">
          <div className="sticky top-0 z-30 px-4 pt-3">
            <header className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-[var(--ove-border)] bg-[var(--ove-surface)]/85 px-5 py-3 shadow-sm backdrop-blur-xl">
              <div>
                <div className="flex items-center gap-1.5 text-[11px] text-[var(--ove-text-muted)]">
                  <span>Overthinker Studio</span>
                  <span>/</span>
                  <span className="text-[var(--ove-accent)]">{currentRoute.label}</span>
                </div>
                <h1 className="text-base font-semibold tracking-tight text-[var(--ove-text-primary)]">
                  {currentRoute.label}
                </h1>
                <p className="text-xs text-[var(--ove-text-secondary)]">
                  {currentRoute.description}
                </p>
              </div>
              <div className="flex flex-wrap items-center gap-2">
                <div className="inline-flex rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] p-0.5 text-[11px] font-medium">
                  <button
                    type="button"
                    aria-label="Mode Integrated Studio"
                    onClick={() => setActiveRoute("integrated-studio")}
                    className={`rounded-md px-2.5 py-1 transition-colors ${
                      activeRoute === "integrated-studio"
                        ? "bg-[var(--ove-accent)] text-slate-950"
                        : "text-[var(--ove-text-secondary)] hover:text-[var(--ove-text-primary)]"
                    }`}
                  >
                    Integrated Studio
                  </button>
                  <button
                    type="button"
                    aria-label="Mode Modular Studio"
                    onClick={() => {
                      if (activeRoute === "integrated-studio") {
                        setActiveRoute("dashboard");
                      }
                    }}
                    className={`rounded-md px-2.5 py-1 transition-colors ${
                      activeRoute !== "integrated-studio"
                        ? "bg-[var(--ove-accent)] text-slate-950"
                        : "text-[var(--ove-text-secondary)] hover:text-[var(--ove-text-primary)]"
                    }`}
                  >
                    Modular Studio
                  </button>
                </div>
                {isTauriRuntime ? (
                  <button
                    type="button"
                    disabled={sidecarBusy}
                    onClick={() => void handleToggleSidecar()}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-2.5 py-1.5 text-xs font-medium text-[var(--ove-text-primary)] hover:border-[var(--ove-accent)] disabled:opacity-50"
                  >
                    <AppIcon name="Cpu" size={13} />
                    <span>{systemStatus?.database_connected ? "Stop API" : "Start API"}</span>
                  </button>
                ) : null}
                <button
                  type="button"
                  onClick={() => setCommandOpen(true)}
                  className="hidden items-center gap-1.5 rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-2.5 py-1.5 text-xs text-[var(--ove-text-secondary)] hover:border-[var(--ove-accent)] sm:inline-flex"
                >
                  <AppIcon name="Command" size={13} />
                  <span>Quick Jump</span>
                  <kbd className="rounded bg-[var(--ove-surface)] px-1 font-mono text-[10px]">
                    ⌘K
                  </kbd>
                </button>
                <button
                  type="button"
                  onClick={() => void openJobsDrawer()}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-2.5 py-1.5 text-xs font-medium text-[var(--ove-text-secondary)] hover:border-[var(--ove-accent)]"
                  title="Inspect Recent Synthesis Jobs"
                >
                  <AppIcon name="Activity" size={13} />
                  <span>Jobs</span>
                </button>
                <button
                  type="button"
                  onClick={() => void openPrivacyDrawer()}
                  className="cursor-pointer rounded-full"
                  title="Inspect Local-First Privacy & Audit Logs"
                >
                  <StatusBadge
                    tone={systemStatus?.database_connected ? "success" : "neutral"}
                    label={systemStatus?.database_connected ? "Local API Ready" : "API Disconnected"}
                  />
                </button>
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
          </div>

          <main className="flex-1 p-6 pb-28 md:pb-6">
            {errorMessage ? (
              <div className="mb-4 flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-amber-500/30 bg-amber-500/10 px-4 py-3 text-xs text-amber-200">
                <div className="flex items-center gap-2">
                  <AppIcon name="AlertCircle" size={16} className="shrink-0 text-amber-400" />
                  <span>{errorMessage}</span>
                </div>
                <button
                  type="button"
                  onClick={() => void refreshAll()}
                  className="rounded-lg border border-amber-400/40 px-3 py-1 font-medium text-amber-200 hover:bg-amber-500/20"
                >
                  Coba Hubungkan Ulang
                </button>
              </div>
            ) : null}
            <div key={activeRoute}>{renderContent()}</div>
          </main>

          <footer className="mx-6 mb-24 mt-auto flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-[var(--ove-border)] bg-[var(--ove-surface)] px-5 py-3 text-xs text-[var(--ove-text-muted)] md:mb-6">
            <div className="flex items-center gap-2.5">
              <div className="flex h-7 items-center rounded-lg bg-[#0F172A] px-2">
                <OVEMonogram className="h-4 w-auto" />
              </div>
              <span className="font-medium text-[var(--ove-text-primary)]">
                Overthinker Studio
              </span>
              <span>·</span>
              <span>Overthinker Voice Engine</span>
            </div>
            <div className="flex flex-wrap items-center gap-3 font-mono text-[11px]">
              <span className="rounded-md bg-[var(--ove-surface-alt)] px-2 py-0.5 text-[var(--ove-text-secondary)]">
                VoxCPM 2 (48 kHz)
              </span>
              <span className="rounded-md bg-[var(--ove-surface-alt)] px-2 py-0.5 text-[var(--ove-text-secondary)]">
                Indonesian NLP (id-ID)
              </span>
            </div>
          </footer>
        </div>
      </div>

      <nav
        aria-label="Mobile navigation"
        className="fixed inset-x-3 bottom-3 z-30 flex items-center justify-around rounded-[28px] border border-[var(--ove-border)] bg-[var(--ove-surface)]/95 px-2 py-2 shadow-lg backdrop-blur-xl md:hidden"
        style={{ paddingBottom: "max(0.375rem, env(safe-area-inset-bottom))" }}
      >
        {mobileRoutes.map((route) => {
          const isActive = route.id === activeRoute;
          return (
            <button
              key={route.id}
              type="button"
              aria-label={`Mobile ${route.label}`}
              onClick={() => setActiveRoute(route.id)}
              className={`flex flex-col items-center gap-1 rounded-xl px-2.5 py-1 text-[10px] font-medium ${
                isActive ? "text-[var(--ove-accent)]" : "text-[var(--ove-text-muted)]"
              }`}
            >
              <AppIcon name={route.icon} size={18} />
              <span className="max-w-[56px] truncate">{route.label.split(" ")[0]}</span>
            </button>
          );
        })}
      </nav>

      {commandOpen && (
        <div
          onClick={() => setCommandOpen(false)}
          className="fixed inset-0 z-50 flex items-start justify-center bg-black/50 p-4 pt-20 backdrop-blur-sm"
        >
          <div
            onClick={(e) => e.stopPropagation()}
            className="w-full max-w-lg rounded-2xl border border-[var(--ove-border)] bg-[var(--ove-surface)] p-4 shadow-xl"
          >
            <div className="flex items-center gap-2 border-b border-[var(--ove-border)] pb-3">
              <AppIcon name="Search" size={16} className="text-[var(--ove-text-muted)]" />
              <input
                autoFocus
                value={commandQuery}
                onChange={(e) => setCommandQuery(e.target.value)}
                placeholder="Cari modul studio..."
                className="w-full bg-transparent text-sm text-[var(--ove-text-primary)] outline-none"
              />
              <button
                type="button"
                onClick={() => setCommandOpen(false)}
                aria-label="Close command palette"
                className="rounded-lg p-1 text-[var(--ove-text-muted)] hover:bg-[var(--ove-surface-alt)]"
              >
                <AppIcon name="X" size={15} />
              </button>
            </div>
            <div className="mt-2 flex max-h-72 flex-col gap-1 overflow-y-auto">
              {filteredRoutes.map((r) => (
                <button
                  key={r.id}
                  type="button"
                  onClick={() => {
                    setActiveRoute(r.id);
                    setCommandOpen(false);
                    setCommandQuery("");
                  }}
                  className="flex items-center justify-between rounded-xl px-3 py-2 text-left text-xs hover:bg-[var(--ove-surface-alt)]"
                >
                  <span className="flex items-center gap-2.5 font-medium text-[var(--ove-text-primary)]">
                    <AppIcon name={r.icon} size={16} />
                    {r.label}
                  </span>
                  <span className="text-[11px] text-[var(--ove-text-muted)]">{r.description}</span>
                </button>
              ))}
            </div>
          </div>
        </div>
      )}

      {privacyOpen && (
        <div
          onClick={() => setPrivacyOpen(false)}
          className="fixed inset-0 z-50 flex justify-end bg-black/50 backdrop-blur-sm"
        >
          <div
            onClick={(e) => e.stopPropagation()}
            className="flex h-full w-full max-w-md flex-col border-l border-[var(--ove-border)] bg-[var(--ove-surface)] p-5 shadow-xl"
          >
            <div className="flex items-center justify-between border-b border-[var(--ove-border)] pb-3">
              <div className="flex items-center gap-2 text-sm font-medium text-[var(--ove-text-primary)]">
                <AppIcon name="Lock" size={16} />
                <span>Local-First Privacy &amp; Audit Trail</span>
              </div>
              <button
                type="button"
                onClick={() => setPrivacyOpen(false)}
                aria-label="Close privacy drawer"
                className="rounded-lg p-1 text-[var(--ove-text-muted)] hover:bg-[var(--ove-surface-alt)]"
              >
                <AppIcon name="X" size={16} />
              </button>
            </div>
            <div className="mt-4 space-y-2 text-xs text-[var(--ove-text-secondary)]">
              <div className="rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] p-3">
                <div>
                  Privacy Mode:{" "}
                  <strong className="text-[var(--ove-text-primary)]">
                    {systemStatus?.local_only ? "Local-Only Enforced" : "Hybrid Cloud Enabled"}
                  </strong>
                </div>
                <div className="mt-1 truncate font-mono text-[11px] text-[var(--ove-text-muted)]">
                  {systemStatus?.storage_root ?? "OVE-Data"}
                </div>
              </div>
              <div className="flex items-center justify-between pt-2">
                <span className="text-xs font-medium text-[var(--ove-text-primary)]">
                  Recent Audit Events
                </span>
                <button
                  type="button"
                  disabled={auditLogs.length === 0}
                  onClick={handleExportAuditLogs}
                  className="inline-flex items-center gap-1 rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-2.5 py-1 text-[11px] font-medium text-[var(--ove-accent)] hover:border-[var(--ove-accent)] disabled:opacity-40"
                >
                  <AppIcon name="Download" size={12} />
                  <span>Export JSON</span>
                </button>
              </div>
              <div className="max-h-[60vh] space-y-2 overflow-y-auto">
                {auditLogs.length === 0 ? (
                  <div className="rounded-xl border border-[var(--ove-border)] p-3 text-[var(--ove-text-muted)]">
                    No audit entries loaded.
                  </div>
                ) : (
                  auditLogs.map((log) => (
                    <div
                      key={log.id}
                      className="rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] p-2.5"
                    >
                      <div className="font-mono text-[11px] font-medium text-[var(--ove-accent)]">
                        {log.action}
                      </div>
                      <div className="text-[11px] text-[var(--ove-text-muted)]">
                        {log.resource_type} • {new Date(log.created_at).toLocaleString()}
                      </div>
                    </div>
                  ))
                )}
              </div>
            </div>
          </div>
        </div>
      )}

      {jobsOpen && (
        <div
          onClick={() => setJobsOpen(false)}
          className="fixed inset-0 z-50 flex justify-end bg-black/50 backdrop-blur-sm"
        >
          <div
            onClick={(e) => e.stopPropagation()}
            className="flex h-full w-full max-w-md flex-col border-l border-[var(--ove-border)] bg-[var(--ove-surface)] p-5 shadow-xl"
          >
            <div className="flex items-center justify-between border-b border-[var(--ove-border)] pb-3">
              <div className="flex items-center gap-2 text-sm font-medium text-[var(--ove-text-primary)]">
                <AppIcon name="Activity" size={16} />
                <span>Synthesis Job Queue</span>
              </div>
              <button
                type="button"
                onClick={() => setJobsOpen(false)}
                aria-label="Close job queue drawer"
                className="rounded-lg p-1 text-[var(--ove-text-muted)] hover:bg-[var(--ove-surface-alt)]"
              >
                <AppIcon name="X" size={16} />
              </button>
            </div>
            <div className="mt-4 flex-1 space-y-2 overflow-y-auto text-xs">
              {recentJobs.length === 0 ? (
                <div className="rounded-xl border border-[var(--ove-border)] p-3 text-[var(--ove-text-muted)]">
                  No synthesis jobs recorded yet.
                </div>
              ) : (
                recentJobs.map((job) => (
                  <div
                    key={job.id}
                    className="flex items-center justify-between gap-2 rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] p-3"
                  >
                    <div>
                      <div className="font-mono text-[11px] font-medium text-[var(--ove-text-primary)]">
                        {job.model_slug}
                      </div>
                      <div className="text-[11px] text-[var(--ove-text-muted)]">
                        {new Date(job.created_at).toLocaleString()}
                      </div>
                    </div>
                    <div className="flex items-center gap-1.5">
                      {(job.status === "queued" || job.status === "running") ? (
                        <button
                          type="button"
                          onClick={async () => {
                            try {
                              const apiClient = new OVEApiClient(apiBaseUrl);
                              const updated = await apiClient.cancelJob(job.id);
                              setRecentJobs((prev) =>
                                prev.map((j) => (j.id === job.id ? updated : j)),
                              );
                              showToast("Job dibatalkan.", "info");
                            } catch (err) {
                              showToast(
                                err instanceof Error ? err.message : "Gagal membatalkan job",
                                "error",
                              );
                            }
                          }}
                          className="rounded-lg border border-rose-500/30 px-2 py-0.5 text-[10px] font-medium text-rose-400 hover:bg-rose-500/10"
                        >
                          Cancel
                        </button>
                      ) : null}
                      {(job.status === "failed" || job.status === "cancelled") ? (
                        <button
                          type="button"
                          onClick={async () => {
                            try {
                              const apiClient = new OVEApiClient(apiBaseUrl);
                              const updated = await apiClient.retryJob(job.id);
                              setRecentJobs((prev) =>
                                prev.map((j) => (j.id === job.id ? updated : j)),
                              );
                              showToast("Job diulang.", "info");
                            } catch (err) {
                              showToast(
                                err instanceof Error ? err.message : "Gagal mengulang job",
                                "error",
                              );
                            }
                          }}
                          className="rounded-lg border border-[var(--ove-accent)]/40 px-2 py-0.5 text-[10px] font-medium text-[var(--ove-accent)] hover:bg-[var(--ove-accent)]/10"
                        >
                          Retry
                        </button>
                      ) : null}
                      <StatusBadge
                        tone={
                          job.status === "completed"
                            ? "success"
                            : job.status === "failed"
                              ? "error"
                              : "warning"
                        }
                        label={`${job.status} (${job.progress_percent.toFixed(0)}%)`}
                      />
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export function StudioApp(props: StudioAppProps) {
  return (
    <ToastProvider>
      <StudioShell {...props} />
    </ToastProvider>
  );
}
