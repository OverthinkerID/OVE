import { OVEApiClient } from "@ove/api-client";
import type { AudioAssetItem, ComposerProject, ExportJob } from "@ove/shared-types";
import { useEffect, useState } from "react";

import { StatusBadge } from "./StatusBadge";
import { useToast } from "./ToastContext";

interface MultitrackComposerPanelProps {
  apiBaseUrl: string;
  projectId: string;
  assets: AudioAssetItem[];
}

export function MultitrackComposerPanel({
  apiBaseUrl,
  projectId,
  assets,
}: MultitrackComposerPanelProps) {
  const { showToast } = useToast();
  const api = new OVEApiClient(apiBaseUrl);

  const [composers, setComposers] = useState<ComposerProject[]>([]);
  const [active, setActive] = useState<ComposerProject | null>(null);
  const [newTitle, setNewTitle] = useState("Timeline Studio");
  const [silenceGapMs, setSilenceGapMs] = useState(150);
  const [meter, setMeter] = useState<{
    peak_dbfs: number;
    rms_dbfs: number;
    estimated_lufs: number;
    dynamic_range_db: number;
  } | null>(null);
  const [exportJob, setExportJob] = useState<ExportJob | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    const load = async () => {
      try {
        const list = await api.listComposerProjects(projectId || undefined);
        setComposers(list);
        setActive((prev) => (prev && list.some((c) => c.id === prev.id) ? prev : (list[0] ?? null)));
      } catch {
        // offline in unit tests
      }
    };
    void load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [projectId, apiBaseUrl]);

  const handleCreate = async () => {
    if (!newTitle.trim()) return;
    setBusy(true);
    try {
      const created = await api.createComposerProject({
        project_id: projectId || undefined,
        title: newTitle.trim(),
        mode: "basic",
      });
      setComposers((prev) => [created, ...prev]);
      setActive(created);
      showToast("Composer timeline dibuat.", "success");
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Gagal membuat composer", "error");
    } finally {
      setBusy(false);
    }
  };

  const handleToggleMode = async (mode: "basic" | "advanced") => {
    if (!active || active.mode === mode) return;
    setBusy(true);
    try {
      const updated = await api.updateComposerProject(active.id, { mode });
      setActive(updated);
      showToast(`Mode berpindah ke ${mode.toUpperCase()} tanpa kehilangan data.`, "info");
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Gagal mengganti mode", "error");
    } finally {
      setBusy(false);
    }
  };

  const handleAddTrack = async (trackType: "music" | "sfx") => {
    if (!active) return;
    setBusy(true);
    try {
      await api.addComposerTrack(active.id, {
        name: trackType === "music" ? "Music" : "SFX",
        track_type: trackType,
        volume_db: trackType === "music" ? -10 : -3,
      });
      setActive(await api.getComposerProject(active.id));
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Gagal menambah track", "error");
    } finally {
      setBusy(false);
    }
  };

  const handleAddClipToTrack = async (trackId: string, assetId: string) => {
    if (!active || !assetId) return;
    setBusy(true);
    try {
      await api.addComposerClip(trackId, { audio_asset_id: assetId });
      setActive(await api.getComposerProject(active.id));
      showToast("Klip ditambahkan ke track.", "success");
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Gagal menambah klip", "error");
    } finally {
      setBusy(false);
    }
  };

  const handleStitch = async () => {
    if (!active) return;
    setBusy(true);
    try {
      const updated = await api.stitchComposerClips(active.id, { silence_gap_ms: silenceGapMs });
      setActive(updated);
      showToast("Klip disusun berurutan.", "success");
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Gagal stitch klip", "error");
    } finally {
      setBusy(false);
    }
  };

  const handleMeter = async () => {
    if (!active) return;
    setBusy(true);
    try {
      setMeter(await api.meterComposerProject(active.id));
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Gagal mengukur loudness", "error");
    } finally {
      setBusy(false);
    }
  };

  const handleExport = async (scope: "full_mix" | "per_track", fmt: "wav" | "mp3") => {
    if (!active) return;
    setBusy(true);
    try {
      const job = await api.exportComposerProject(active.id, {
        export_scope: scope,
        output_format: fmt,
        normalize_loudness: true,
      });
      setExportJob(job);
      showToast(`Ekspor ${scope} (${fmt.toUpperCase()}) selesai.`, "success");
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Gagal mengekspor komposisi", "error");
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="space-y-4 rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface)] p-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h3 className="text-sm font-semibold text-[var(--ove-text-primary)]">
            Multitrack Audio Composer Studio (Basic &amp; Advanced)
          </h3>
          <p className="text-xs text-[var(--ove-text-secondary)]">
            Mesin komposisi bersama: proyek Basic dapat dibuka di Advanced tanpa kehilangan data.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <input
            value={newTitle}
            onChange={(e) => setNewTitle(e.target.value)}
            className="rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-2.5 py-1.5 text-xs"
            placeholder="Judul timeline..."
          />
          <button
            type="button"
            disabled={busy}
            onClick={() => void handleCreate()}
            className="rounded-lg bg-[var(--ove-accent)] px-3 py-1.5 text-xs font-medium text-slate-950"
          >
            New Timeline
          </button>
        </div>
      </div>

      {composers.length > 0 ? (
        <div className="flex flex-wrap items-center justify-between gap-2">
          <select
            value={active?.id ?? ""}
            onChange={(e) => {
              const found = composers.find((c) => c.id === e.target.value) ?? null;
              setActive(found);
            }}
            className="rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-1.5 text-xs"
          >
            {composers.map((c) => (
              <option key={c.id} value={c.id}>
                {c.title} ({c.mode.toUpperCase()})
              </option>
            ))}
          </select>
          {active ? (
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={() => void handleToggleMode("basic")}
                className={`rounded-lg px-2.5 py-1 text-xs font-medium ${
                  active.mode === "basic"
                    ? "bg-[var(--ove-accent)] text-slate-950"
                    : "border border-[var(--ove-border)]"
                }`}
              >
                Basic
              </button>
              <button
                type="button"
                onClick={() => void handleToggleMode("advanced")}
                className={`rounded-lg px-2.5 py-1 text-xs font-medium ${
                  active.mode === "advanced"
                    ? "bg-[var(--ove-accent)] text-slate-950"
                    : "border border-[var(--ove-border)]"
                }`}
              >
                Advanced
              </button>
            </div>
          ) : null}
        </div>
      ) : null}

      {active ? (
        <div className="space-y-3">
          <div className="flex flex-wrap items-center gap-2 text-xs">
            <label className="flex items-center gap-1.5">
              <span>Silence Gap (ms):</span>
              <input
                type="number"
                min={0}
                max={5000}
                value={silenceGapMs}
                onChange={(e) => setSilenceGapMs(Number(e.target.value))}
                className="w-20 rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-2 py-1 font-mono"
              />
            </label>
            <button
              type="button"
              disabled={busy}
              onClick={() => void handleStitch()}
              className="rounded-lg border border-[var(--ove-border)] px-2.5 py-1 hover:border-[var(--ove-accent)]"
            >
              Stitch Clips
            </button>
            {active.mode === "advanced" ? (
              <>
                <button
                  type="button"
                  disabled={busy}
                  onClick={() => void handleAddTrack("music")}
                  className="rounded-lg border border-[var(--ove-border)] px-2.5 py-1 hover:border-[var(--ove-accent)]"
                >
                  + Music Track
                </button>
                <button
                  type="button"
                  disabled={busy}
                  onClick={() => void handleAddTrack("sfx")}
                  className="rounded-lg border border-[var(--ove-border)] px-2.5 py-1 hover:border-[var(--ove-accent)]"
                >
                  + SFX Track
                </button>
                <button
                  type="button"
                  disabled={busy}
                  onClick={() => void handleMeter()}
                  className="rounded-lg border border-[var(--ove-accent)]/40 px-2.5 py-1 text-[var(--ove-accent)]"
                >
                  Meter Loudness
                </button>
              </>
            ) : null}
          </div>

          <div className="space-y-2">
            {active.tracks.map((track) => (
              <div
                key={track.id}
                className="rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] p-3 text-xs"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <span className="font-semibold text-[var(--ove-text-primary)]">
                      {track.name}
                    </span>
                    <StatusBadge tone="neutral" label={track.track_type} />
                    <span className="font-mono text-[11px] text-[var(--ove-text-muted)]">
                      {track.volume_db} dB · {track.clips.length} clip(s)
                    </span>
                  </div>
                  {assets.length > 0 ? (
                    <select
                      defaultValue=""
                      onChange={(e) => {
                        if (e.target.value) {
                          void handleAddClipToTrack(track.id, e.target.value);
                          e.target.value = "";
                        }
                      }}
                      className="rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface)] px-2 py-1 text-[11px]"
                    >
                      <option value="">+ Add Clip...</option>
                      {assets.map((a) => (
                        <option key={a.id} value={a.id}>
                          {a.asset_type} ({a.duration_seconds}s)
                        </option>
                      ))}
                    </select>
                  ) : null}
                </div>
              </div>
            ))}
          </div>

          {meter ? (
            <div className="rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] p-3 font-mono text-[11px] text-[var(--ove-text-secondary)]">
              Peak: {meter.peak_dbfs} dBFS · RMS: {meter.rms_dbfs} dBFS · Est. LUFS:{" "}
              {meter.estimated_lufs} · DR: {meter.dynamic_range_db} dB
            </div>
          ) : null}

          <div className="flex flex-wrap items-center gap-2 pt-1">
            <button
              type="button"
              disabled={busy}
              onClick={() => void handleExport("full_mix", "wav")}
              className="rounded-lg bg-[var(--ove-accent)] px-3 py-1.5 text-xs font-medium text-slate-950"
            >
              Export Full Mix (WAV)
            </button>
            <button
              type="button"
              disabled={busy}
              onClick={() => void handleExport("full_mix", "mp3")}
              className="rounded-lg border border-[var(--ove-border)] px-3 py-1.5 text-xs"
            >
              Export Full Mix (MP3)
            </button>
            {active.mode === "advanced" ? (
              <button
                type="button"
                disabled={busy}
                onClick={() => void handleExport("per_track", "wav")}
                className="rounded-lg border border-[var(--ove-accent)]/50 px-3 py-1.5 text-xs text-[var(--ove-accent)]"
              >
                Export Per Track + Mix
              </button>
            ) : null}
          </div>

          {exportJob && exportJob.output_asset_ids.length > 0 ? (
            <div className="text-xs text-emerald-400">
              Export selesai: {exportJob.output_asset_ids.length} aset ({exportJob.export_scope}).
            </div>
          ) : null}
        </div>
      ) : null}
    </section>
  );
}
