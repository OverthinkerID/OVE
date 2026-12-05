import { OVEApiClient } from "@ove/api-client";
import { formatBytes } from "@ove/configuration";
import { useState } from "react";

import { AppIcon } from "../components/AppIcon";
import { StatusBadge } from "../components/StatusBadge";
import { useStudioStore } from "../store/useStudioStore";

export function DashboardPage() {
  const {
    apiBaseUrl,
    systemStatus,
    engines,
    voices,
    projects,
    isLoading,
    errorMessage,
    setActiveRoute,
  } = useStudioStore();
  const [backupMsg, setBackupMsg] = useState<string | null>(null);

  const handleBackup = async () => {
    try {
      const apiClient = new OVEApiClient(apiBaseUrl);
      const res = await apiClient.createWorkspaceBackup();
      setBackupMsg(`Backup saved: ${res.filename} (${formatBytes(res.size_bytes)})`);
    } catch (err) {
      setBackupMsg(err instanceof Error ? err.message : "Backup failed");
    }
  };

  const handleExportDiagnostics = async () => {
    try {
      const apiClient = new OVEApiClient(apiBaseUrl);
      const diag = await apiClient.getDiagnostics();
      const blob = new Blob([JSON.stringify(diag, null, 2)], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `ove-diagnostics-${new Date().toISOString().slice(0, 10)}.json`;
      a.click();
      URL.revokeObjectURL(url);
      setBackupMsg("Diagnostics JSON exported.");
    } catch (err) {
      setBackupMsg(err instanceof Error ? err.message : "Diagnostics export failed");
    }
  };

  const installedCount = engines.filter((e) => e.installation_status === "installed").length;

  return (
    <div className="space-y-6">
      {errorMessage ? (
        <div className="flex items-center gap-3 rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-sm text-rose-300">
          <AppIcon name="AlertCircle" size={18} />
          <span>{errorMessage}</span>
        </div>
      ) : null}

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div className="flex flex-col justify-between rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface)] p-5">
          <div className="flex items-center justify-between">
            <span className="text-xs text-[var(--ove-text-secondary)]">Backend API</span>
            <StatusBadge
              tone={systemStatus?.database_connected ? "success" : isLoading ? "neutral" : "error"}
              label={
                systemStatus?.database_connected
                  ? "Connected"
                  : isLoading
                    ? "Checking"
                    : "Offline"
              }
            />
          </div>
          <div className="mt-4 font-mono text-lg font-medium tabular-nums text-[var(--ove-text-primary)]">
            {systemStatus ? `v${systemStatus.version}` : "—"}
          </div>
          <p className="mt-1 text-xs text-[var(--ove-text-muted)]">
            {systemStatus?.local_only ? "Local-first privacy active" : "Hybrid mode"}
          </p>
        </div>

        <div className="flex flex-col justify-between rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface)] p-5">
          <div className="flex items-center justify-between">
            <span className="text-xs text-[var(--ove-text-secondary)]">AI Engines</span>
            <AppIcon name="Cpu" size={16} className="text-[var(--ove-text-muted)]" />
          </div>
          <div className="mt-4 font-mono text-lg font-medium tabular-nums text-[var(--ove-text-primary)]">
            {installedCount} / {engines.length}
          </div>
          <button
            type="button"
            onClick={() => setActiveRoute("ai-engines")}
            className="mt-1 text-left text-xs text-[var(--ove-accent)] hover:underline"
          >
            Manage model adapters
          </button>
        </div>

        <div className="flex flex-col justify-between rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface)] p-5">
          <div className="flex items-center justify-between">
            <span className="text-xs text-[var(--ove-text-secondary)]">Voice Profiles</span>
            <AppIcon name="Users" size={16} className="text-[var(--ove-text-muted)]" />
          </div>
          <div className="mt-4 font-mono text-lg font-medium tabular-nums text-[var(--ove-text-primary)]">
            {voices.length}
          </div>
          <button
            type="button"
            onClick={() => setActiveRoute("voice-library")}
            className="mt-1 text-left text-xs text-[var(--ove-accent)] hover:underline"
          >
            Open Voice Library
          </button>
        </div>

        <div className="flex flex-col justify-between rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface)] p-5">
          <div className="flex items-center justify-between">
            <span className="text-xs text-[var(--ove-text-secondary)]">Projects</span>
            <AppIcon name="FolderKanban" size={16} className="text-[var(--ove-text-muted)]" />
          </div>
          <div className="mt-4 font-mono text-lg font-medium tabular-nums text-[var(--ove-text-primary)]">
            {projects.length}
          </div>
          <button
            type="button"
            onClick={() => setActiveRoute("projects")}
            className="mt-1 text-left text-xs text-[var(--ove-accent)] hover:underline"
          >
            Manage narration projects
          </button>
        </div>
      </div>

      <div className="grid gap-4 lg:grid-cols-3">
        <div className="rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface)] p-6 lg:col-span-2">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-medium text-[var(--ove-text-primary)]">
              Hardware & Compute Profile
            </h2>
            <StatusBadge
              tone={systemStatus?.hardware.cuda_available || systemStatus?.hardware.mps_available ? "success" : "neutral"}
              label={systemStatus?.hardware.gpu_backend ?? "Unknown"}
            />
          </div>

          {systemStatus ? (
            <dl className="mt-4 grid gap-3 sm:grid-cols-2">
              <div className="rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] p-3">
                <dt className="text-xs text-[var(--ove-text-muted)]">Operating System</dt>
                <dd className="mt-1 text-sm font-medium text-[var(--ove-text-primary)]">
                  {systemStatus.hardware.os_name} ({systemStatus.hardware.architecture})
                </dd>
              </div>
              <div className="rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] p-3">
                <dt className="text-xs text-[var(--ove-text-muted)]">Processor</dt>
                <dd className="mt-1 text-sm font-medium text-[var(--ove-text-primary)]">
                  {systemStatus.hardware.cpu_model} ({systemStatus.hardware.cpu_cores} cores)
                </dd>
              </div>
              <div className="rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] p-3">
                <dt className="text-xs text-[var(--ove-text-muted)]">System Memory</dt>
                <dd className="mt-1 font-mono text-sm font-medium tabular-nums text-[var(--ove-text-primary)]">
                  {formatBytes(systemStatus.hardware.total_ram_bytes)}
                </dd>
              </div>
              <div className="rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] p-3">
                <dt className="text-xs text-[var(--ove-text-muted)]">Accelerator</dt>
                <dd className="mt-1 text-sm font-medium text-[var(--ove-text-primary)]">
                  {systemStatus.hardware.gpu_name ?? "CPU Fallback"}
                </dd>
              </div>
            </dl>
          ) : (
            <p className="mt-4 text-xs text-[var(--ove-text-secondary)]">
              Waiting for local backend telemetry.
            </p>
          )}
        </div>

        <div className="rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface)] p-6">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-medium text-[var(--ove-text-primary)]">Local Storage</h2>
            <AppIcon name="HardDrive" size={16} className="text-[var(--ove-text-muted)]" />
          </div>
          {systemStatus ? (
            <div className="mt-4 space-y-3">
              <div>
                <p className="text-xs text-[var(--ove-text-muted)]">Free Disk Space</p>
                <p className="mt-1 font-mono text-lg font-medium tabular-nums text-[var(--ove-text-primary)]">
                  {formatBytes(systemStatus.hardware.disk_free_bytes)}
                </p>
                <p className="text-xs text-[var(--ove-text-secondary)]">
                  of {formatBytes(systemStatus.hardware.disk_total_bytes)} total
                </p>
              </div>
              <div className="border-t border-[var(--ove-border)] pt-3">
                <p className="text-xs text-[var(--ove-text-muted)]">Data Directory</p>
                <p className="mt-1 break-all font-mono text-xs text-[var(--ove-text-secondary)]">
                  {systemStatus.storage_root}
                </p>
                <button
                  type="button"
                  onClick={() => void handleBackup()}
                  className="mt-3 inline-flex w-full items-center justify-center gap-1.5 rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-2 text-xs font-medium text-[var(--ove-text-primary)] hover:border-[var(--ove-accent)]"
                >
                  <AppIcon name="Archive" size={14} />
                  Create Workspace Backup (.zip)
                </button>
                <button
                  type="button"
                  onClick={() => void handleExportDiagnostics()}
                  className="mt-2 inline-flex w-full items-center justify-center gap-1.5 rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-2 text-xs font-medium text-[var(--ove-accent)] hover:border-[var(--ove-accent)]"
                >
                  <AppIcon name="Download" size={14} />
                  Export Diagnostics (.json)
                </button>
                {backupMsg ? (
                  <p className="mt-2 text-[11px] text-[var(--ove-text-secondary)]">{backupMsg}</p>
                ) : null}
              </div>
            </div>
          ) : null}
        </div>
      </div>
    </div>
  );
}
