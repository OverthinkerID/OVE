import { OVEApiClient } from "@ove/api-client";
import { formatBytes } from "@ove/configuration";
import { useEffect, useMemo, useState } from "react";

import { AppIcon } from "../components/AppIcon";
import { StatusBadge } from "../components/StatusBadge";
import { useToast } from "../components/ToastContext";
import { useStudioStore } from "../store/useStudioStore";

export function EnginesPage() {
  const { engines, apiBaseUrl, refreshAll } = useStudioStore();
  const { showToast } = useToast();
  const [busySlug, setBusySlug] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [storage, setStorage] = useState<{
    models_bytes: number;
    cache_bytes: number;
    voices_bytes: number;
    projects_bytes: number;
    backups_bytes: number;
    database_bytes: number;
  } | null>(null);
  const [clearingCache, setClearingCache] = useState(false);

  const client = useMemo(() => new OVEApiClient(apiBaseUrl), [apiBaseUrl]);
  const hasDownloading = engines.some((e) => e.installation_status === "downloading");

  const loadStorage = async () => {
    try {
      const usage = await client.getStorageUsage();
      setStorage(usage);
    } catch {
      // ignore offline
    }
  };

  useEffect(() => {
    void loadStorage();
  }, [client]);

  useEffect(() => {
    if (!hasDownloading) return;
    const timer = setInterval(() => {
      void refreshAll();
    }, 2500);
    return () => clearInterval(timer);
  }, [hasDownloading, refreshAll]);

  const handleInstall = async (slug: string) => {
    setBusySlug(slug);
    setActionError(null);
    try {
      await client.installEngine(slug);
      await refreshAll();
      await loadStorage();
      showToast(`Unduhan engine ${slug} dimulai.`, "info");
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Failed to start model download";
      setActionError(msg);
      showToast(msg, "error");
    } finally {
      setBusySlug(null);
    }
  };

  const handleLoad = async (slug: string) => {
    setBusySlug(slug);
    setActionError(null);
    try {
      await client.loadEngine(slug, "auto");
      await refreshAll();
      showToast(`Model ${slug} aktif dan siap digunakan.`, "success");
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Failed to load model";
      setActionError(msg);
      showToast(msg, "error");
    } finally {
      setBusySlug(null);
    }
  };

  const handleUnload = async (slug: string) => {
    setBusySlug(slug);
    setActionError(null);
    try {
      await client.unloadEngine(slug);
      await refreshAll();
      showToast(`Model ${slug} dilepas dari memori.`, "info");
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Failed to unload model";
      setActionError(msg);
      showToast(msg, "error");
    } finally {
      setBusySlug(null);
    }
  };

  const handleClearCache = async () => {
    setClearingCache(true);
    try {
      const res = await client.clearCache();
      await loadStorage();
      showToast(
        `Cache dibersihkan (${res.removed_files} file, ${formatBytes(res.reclaimed_bytes)}).`,
        "success",
      );
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Gagal membersihkan cache", "error");
    } finally {
      setClearingCache(false);
    }
  };

  return (
    <div className="space-y-4">
      <div className="rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface)] p-5">
        <h2 className="text-sm font-medium text-[var(--ove-text-primary)]">
          Model-Independent Adapter Registry
        </h2>
        <p className="mt-1 text-xs text-[var(--ove-text-secondary)]">
          Download, verify, load, and unload AI speech engines locally. Models are never loaded
          automatically at startup without your action.
        </p>
      </div>

      {actionError ? (
        <div className="flex items-center gap-2 rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-xs text-rose-300">
          <AppIcon name="AlertCircle" size={16} />
          <span>{actionError}</span>
        </div>
      ) : null}

      <div className="grid gap-4 md:grid-cols-2">
        {engines.map((engine) => {
          const isInstalled = engine.installation_status === "installed";
          const isDownloading = engine.installation_status === "downloading";
          const isLoaded = engine.runtime_status === "loaded";
          const isBusy = busySlug === engine.slug;

          return (
            <div
              key={engine.id}
              className="flex flex-col justify-between rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface)] p-5"
            >
              <div>
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <h3 className="text-sm font-medium text-[var(--ove-text-primary)]">
                      {engine.name}
                    </h3>
                    <p className="font-mono text-xs text-[var(--ove-text-muted)]">
                      {engine.slug} · v{engine.version}
                    </p>
                  </div>
                  <div className="flex flex-wrap gap-1.5">
                    <StatusBadge
                      tone={isInstalled ? "success" : isDownloading ? "warning" : "neutral"}
                      label={engine.installation_status.replace("_", " ")}
                    />
                    <StatusBadge
                      tone={isLoaded ? "success" : engine.runtime_status === "error" ? "error" : "neutral"}
                      label={
                        isLoaded && engine.active_device
                          ? `loaded (${engine.active_device})`
                          : engine.runtime_status
                      }
                    />
                  </div>
                </div>

                <div className="mt-4 space-y-2 text-xs text-[var(--ove-text-secondary)]">
                  <div>
                    <span className="text-[var(--ove-text-muted)]">License: </span>
                    {engine.license_name}
                  </div>
                  <div>
                    <span className="text-[var(--ove-text-muted)]">Languages: </span>
                    {engine.supported_languages.join(", ")}
                  </div>
                </div>

                {engine.compatibility_warnings.length > 0 ? (
                  <div className="mt-3 space-y-1 rounded-lg border border-amber-500/25 bg-amber-500/10 p-2.5 text-xs text-amber-300">
                    {engine.compatibility_warnings.map((warn) => (
                      <div key={warn}>{warn}</div>
                    ))}
                  </div>
                ) : null}

                {engine.error_message ? (
                  <div className="mt-3 rounded-lg border border-rose-500/25 bg-rose-500/10 p-2.5 text-xs text-rose-300">
                    {engine.error_message}
                  </div>
                ) : null}
              </div>

              <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-[var(--ove-border)] pt-3">
                <span className="text-xs text-[var(--ove-text-muted)]">
                  Adapter: <span className="font-mono">{engine.adapter_type}</span>
                </span>
                <div className="flex gap-2">
                  {!isInstalled ? (
                    <button
                      type="button"
                      disabled={isBusy || isDownloading}
                      onClick={() => void handleInstall(engine.slug)}
                      className="rounded-xl bg-[var(--ove-accent)] px-3 py-1.5 text-xs font-medium text-white transition-colors hover:bg-[var(--ove-accent-hover)] disabled:opacity-50"
                    >
                      {isDownloading ? "Downloading..." : "Download & Verify"}
                    </button>
                  ) : isLoaded ? (
                    <button
                      type="button"
                      disabled={isBusy}
                      onClick={() => void handleUnload(engine.slug)}
                      className="rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-1.5 text-xs font-medium text-[var(--ove-text-primary)] transition-colors hover:border-rose-400 disabled:opacity-50"
                    >
                      {isBusy ? "Unloading..." : "Unload Model"}
                    </button>
                  ) : (
                    <button
                      type="button"
                      disabled={isBusy}
                      onClick={() => void handleLoad(engine.slug)}
                      className="rounded-xl bg-[var(--ove-accent)] px-3 py-1.5 text-xs font-medium text-white transition-colors hover:bg-[var(--ove-accent-hover)] disabled:opacity-50"
                    >
                      {isBusy ? "Loading..." : "Load Model"}
                    </button>
                  )}
                </div>
              </div>
            </div>
          );
        })}
      </div>

      {storage ? (
        <div className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface)] p-5">
          <div className="flex flex-wrap gap-5 text-xs">
            <div>
              <span className="text-[var(--ove-text-muted)]">Models: </span>
              <span className="font-mono font-medium text-[var(--ove-text-primary)]">
                {formatBytes(storage.models_bytes)}
              </span>
            </div>
            <div>
              <span className="text-[var(--ove-text-muted)]">Voices: </span>
              <span className="font-mono font-medium text-[var(--ove-text-primary)]">
                {formatBytes(storage.voices_bytes)}
              </span>
            </div>
            <div>
              <span className="text-[var(--ove-text-muted)]">Projects: </span>
              <span className="font-mono font-medium text-[var(--ove-text-primary)]">
                {formatBytes(storage.projects_bytes)}
              </span>
            </div>
            <div>
              <span className="text-[var(--ove-text-muted)]">Backups: </span>
              <span className="font-mono font-medium text-[var(--ove-text-primary)]">
                {formatBytes(storage.backups_bytes)}
              </span>
            </div>
            <div>
              <span className="text-[var(--ove-text-muted)]">Database: </span>
              <span className="font-mono font-medium text-[var(--ove-text-primary)]">
                {formatBytes(storage.database_bytes)}
              </span>
            </div>
            <div>
              <span className="text-[var(--ove-text-muted)]">Temp Cache: </span>
              <span className="font-mono font-medium text-[var(--ove-text-primary)]">
                {formatBytes(storage.cache_bytes)}
              </span>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => void loadStorage()}
              className="inline-flex items-center gap-1.5 rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-1.5 text-xs font-medium text-[var(--ove-text-secondary)] hover:border-[var(--ove-accent)]"
            >
              <AppIcon name="RefreshCw" size={13} />
              Refresh
            </button>
            <button
              type="button"
              disabled={clearingCache}
              onClick={() => void handleClearCache()}
              className="inline-flex items-center gap-1.5 rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-1.5 text-xs font-medium text-[var(--ove-text-primary)] hover:border-[var(--ove-accent)] disabled:opacity-50"
            >
              <AppIcon name="Trash2" size={14} />
              {clearingCache ? "Clearing..." : "Clear Cache"}
            </button>
          </div>
        </div>
      ) : null}
    </div>
  );
}
