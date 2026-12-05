import { OVEApiClient } from "@ove/api-client";
import type { AudioAssetItem, AudioEditPayload } from "@ove/shared-types";
import { useEffect, useRef, useState } from "react";
import WaveSurfer from "wavesurfer.js";

import { AppIcon } from "../components/AppIcon";
import { EmptyState } from "../components/EmptyState";
import { StatusBadge } from "../components/StatusBadge";
import { useStudioStore } from "../store/useStudioStore";

export function AudioEditorPage() {
  const { projects, apiBaseUrl } = useStudioStore();
  const [projectId, setProjectId] = useState("");
  const [assets, setAssets] = useState<AudioAssetItem[]>([]);
  const [selectedAsset, setSelectedAsset] = useState<AudioAssetItem | null>(null);
  const [selectedForMerge, setSelectedForMerge] = useState<string[]>([]);
  const [isPlaying, setIsPlaying] = useState(false);
  const [zoomPxPerSec, setZoomPxPerSec] = useState(40);
  const [editParams, setEditParams] = useState<AudioEditPayload>({
    output_format: "wav",
    trim_start_ms: 0,
    trim_end_ms: null,
    gain_db: 0,
    fade_in_ms: 0,
    fade_out_ms: 0,
    leading_silence_ms: 0,
    trailing_silence_ms: 0,
    normalize_loudness: false,
  });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const waveformRef = useRef<HTMLDivElement | null>(null);
  const wsRef = useRef<WaveSurfer | null>(null);
  const client = new OVEApiClient(apiBaseUrl);

  const loadAssets = async () => {
    try {
      const list = await client.listAudioAssets(projectId || undefined);
      setAssets(list);
      if (list.length > 0 && !selectedAsset) {
        setSelectedAsset(list[0]);
      }
    } catch {
      // offline in unit tests
    }
  };

  useEffect(() => {
    void loadAssets();
  }, [projectId, apiBaseUrl]);

  useEffect(() => {
    if (!waveformRef.current || !selectedAsset) return;
    let ws: WaveSurfer | null = null;
    try {
      ws = WaveSurfer.create({
        container: waveformRef.current,
        waveColor: "#6b7280",
        progressColor: "#10b981",
        cursorColor: "#10b981",
        height: 88,
        barWidth: 2,
        barGap: 1,
        url: client.getAudioFileUrl(selectedAsset.id),
      });
      ws.on("play", () => setIsPlaying(true));
      ws.on("pause", () => setIsPlaying(false));
      ws.on("finish", () => setIsPlaying(false));
      wsRef.current = ws;
    } catch {
      wsRef.current = null;
    }
    return () => {
      ws?.destroy();
      wsRef.current = null;
      setIsPlaying(false);
    };
  }, [selectedAsset?.id, apiBaseUrl]);

  const handleTogglePlay = () => {
    void wsRef.current?.playPause();
  };

  const handleApplyEdit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedAsset) return;
    setBusy(true);
    setError(null);
    try {
      const created = await client.editAudioAsset(selectedAsset.id, editParams);
      setAssets((prev) => [created, ...prev]);
      setSelectedAsset(created);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to export edited audio");
    } finally {
      setBusy(false);
    }
  };

  const handleMergeSelected = async () => {
    if (selectedForMerge.length < 2) return;
    setBusy(true);
    setError(null);
    try {
      const merged = await client.mergeAudioAssets({
        project_id: projectId || undefined,
        asset_ids: selectedForMerge,
        pause_ms: 150,
        output_format: editParams.output_format,
      });
      setAssets((prev) => [merged, ...prev]);
      setSelectedAsset(merged);
      setSelectedForMerge([]);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to merge audio assets");
    } finally {
      setBusy(false);
    }
  };

  const toggleMergeSelection = (id: string) => {
    setSelectedForMerge((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id],
    );
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface)] p-5">
        <div>
          <h2 className="text-sm font-medium text-[var(--ove-text-primary)]">
            Non-Destructive Audio Production Studio
          </h2>
          <p className="mt-1 text-xs text-[var(--ove-text-secondary)]">
            Source recordings are always preserved. Edits and exports create versioned assets.
          </p>
        </div>
        <select
          value={projectId}
          onChange={(e) => setProjectId(e.target.value)}
          className="rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-1.5 text-xs text-[var(--ove-text-primary)]"
        >
          <option value="">All Audio Assets</option>
          {projects.map((p) => (
            <option key={p.id} value={p.id}>
              Project: {p.title}
            </option>
          ))}
        </select>
      </div>

      {error ? <p className="text-xs text-rose-400">{error}</p> : null}

      {assets.length === 0 ? (
        <EmptyState
          icon="Waves"
          title="No audio assets yet"
          description="Generate speech in Text to Speech or Projects to inspect waveforms, trim, normalize, merge, and export WAV/FLAC/MP3."
        />
      ) : (
        <div className="grid gap-6 lg:grid-cols-3">
          <div className="space-y-6 lg:col-span-2">
            {selectedAsset ? (
              <div className="space-y-4 rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface)] p-5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <div className="text-sm font-medium text-[var(--ove-text-primary)]">
                      {selectedAsset.asset_type} ({selectedAsset.audio_format.toUpperCase()})
                    </div>
                    <div className="font-mono text-xs tabular-nums text-[var(--ove-text-muted)]">
                      {selectedAsset.duration_seconds}s · {selectedAsset.sample_rate} Hz
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      onClick={handleTogglePlay}
                      className="inline-flex items-center gap-1.5 rounded-lg bg-[var(--ove-accent)] px-3.5 py-1.5 text-xs font-medium text-white hover:bg-[var(--ove-accent-hover)]"
                    >
                      <AppIcon name="AudioLines" size={14} />
                      {isPlaying ? "Pause" : "Play Waveform"}
                    </button>
                    <a
                      href={client.getAudioFileUrl(selectedAsset.id)}
                      download
                      className="rounded-lg border border-[var(--ove-border)] px-3 py-1.5 text-xs text-[var(--ove-text-primary)] hover:border-[var(--ove-accent)]"
                    >
                      Download
                    </a>
                  </div>
                </div>

                <div
                  ref={waveformRef}
                  className="rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] p-3"
                />
                <div className="flex items-center justify-between gap-3 text-xs text-[var(--ove-text-secondary)]">
                  <span>Timeline Zoom ({zoomPxPerSec} px/s)</span>
                  <input
                    type="range"
                    min={20}
                    max={200}
                    step={10}
                    value={zoomPxPerSec}
                    onChange={(e) => {
                      const val = Number(e.target.value);
                      setZoomPxPerSec(val);
                      wsRef.current?.zoom(val);
                    }}
                    className="w-40 accent-[var(--ove-accent)]"
                  />
                </div>
              </div>
            ) : null}

            <form
              onSubmit={handleApplyEdit}
              className="space-y-4 rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface)] p-5"
            >
              <h3 className="text-sm font-medium text-[var(--ove-text-primary)]">
                Non-Destructive Edit & Studio Export
              </h3>
              <div className="grid gap-3 sm:grid-cols-3">
                <div>
                  <label className="text-xs text-[var(--ove-text-secondary)]">Trim Start (ms)</label>
                  <input
                    type="number"
                    min={0}
                    value={editParams.trim_start_ms}
                    onChange={(e) =>
                      setEditParams({ ...editParams, trim_start_ms: Number(e.target.value) })
                    }
                    className="mt-1 w-full rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-1.5 font-mono text-xs text-[var(--ove-text-primary)]"
                  />
                </div>
                <div>
                  <label className="text-xs text-[var(--ove-text-secondary)]">
                    Trim End (ms, blank = full)
                  </label>
                  <input
                    type="number"
                    min={0}
                    value={editParams.trim_end_ms ?? ""}
                    onChange={(e) =>
                      setEditParams({
                        ...editParams,
                        trim_end_ms: e.target.value ? Number(e.target.value) : null,
                      })
                    }
                    className="mt-1 w-full rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-1.5 font-mono text-xs text-[var(--ove-text-primary)]"
                  />
                </div>
                <div>
                  <label className="text-xs text-[var(--ove-text-secondary)]">Gain (dB)</label>
                  <input
                    type="number"
                    min={-24}
                    max={12}
                    step={0.5}
                    value={editParams.gain_db}
                    onChange={(e) =>
                      setEditParams({ ...editParams, gain_db: Number(e.target.value) })
                    }
                    className="mt-1 w-full rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-1.5 font-mono text-xs text-[var(--ove-text-primary)]"
                  />
                </div>
                <div>
                  <label className="text-xs text-[var(--ove-text-secondary)]">Fade In (ms)</label>
                  <input
                    type="number"
                    min={0}
                    value={editParams.fade_in_ms}
                    onChange={(e) =>
                      setEditParams({ ...editParams, fade_in_ms: Number(e.target.value) })
                    }
                    className="mt-1 w-full rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-1.5 font-mono text-xs text-[var(--ove-text-primary)]"
                  />
                </div>
                <div>
                  <label className="text-xs text-[var(--ove-text-secondary)]">Fade Out (ms)</label>
                  <input
                    type="number"
                    min={0}
                    value={editParams.fade_out_ms}
                    onChange={(e) =>
                      setEditParams({ ...editParams, fade_out_ms: Number(e.target.value) })
                    }
                    className="mt-1 w-full rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-1.5 font-mono text-xs text-[var(--ove-text-primary)]"
                  />
                </div>
                <div>
                  <label className="text-xs text-[var(--ove-text-secondary)]">Export Format</label>
                  <select
                    value={editParams.output_format}
                    onChange={(e) =>
                      setEditParams({
                        ...editParams,
                        output_format: e.target.value as "wav" | "flac" | "mp3",
                      })
                    }
                    className="mt-1 w-full rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-1.5 text-xs text-[var(--ove-text-primary)]"
                  >
                    <option value="wav">WAV (48 kHz PCM)</option>
                    <option value="flac">FLAC (48 kHz Lossless)</option>
                    <option value="mp3">MP3 (48 kHz)</option>
                  </select>
                </div>
              </div>

              <div className="flex flex-wrap items-center justify-between gap-3 pt-2">
                <label className="flex items-center gap-2 text-xs text-[var(--ove-text-secondary)]">
                  <input
                    type="checkbox"
                    checked={editParams.normalize_loudness}
                    onChange={(e) =>
                      setEditParams({ ...editParams, normalize_loudness: e.target.checked })
                    }
                    className="h-4 w-4 accent-[var(--ove-accent)]"
                  />
                  Loudness normalize (-16 dBFS RMS, peak limited)
                </label>
                <button
                  type="submit"
                  disabled={busy || !selectedAsset}
                  className="rounded-lg bg-[var(--ove-accent)] px-4 py-2 text-xs font-medium text-white hover:bg-[var(--ove-accent-hover)] disabled:opacity-50"
                >
                  {busy ? "Processing..." : "Create Edited Export"}
                </button>
              </div>
            </form>
          </div>

          <div className="space-y-3 rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface)] p-5">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-medium text-[var(--ove-text-primary)]">
                Audio Versions ({assets.length})
              </h3>
              {selectedForMerge.length >= 2 ? (
                <button
                  type="button"
                  disabled={busy}
                  onClick={() => void handleMergeSelected()}
                  className="rounded-lg bg-[var(--ove-accent)] px-2.5 py-1 text-[11px] font-medium text-white"
                >
                  Merge ({selectedForMerge.length})
                </button>
              ) : null}
            </div>

            <div className="space-y-2">
              {assets.map((asset) => {
                const isSelected = selectedAsset?.id === asset.id;
                return (
                  <div
                    key={asset.id}
                    className={`flex items-center justify-between gap-2 rounded-lg border p-3 text-xs ${
                      isSelected
                        ? "border-[var(--ove-accent)] bg-[var(--ove-accent)]/10"
                        : "border-[var(--ove-border)] bg-[var(--ove-surface-alt)]"
                    }`}
                  >
                    <div className="flex items-center gap-2">
                      <input
                        type="checkbox"
                        checked={selectedForMerge.includes(asset.id)}
                        onChange={() => toggleMergeSelection(asset.id)}
                        aria-label={`Select ${asset.id} for merge`}
                      />
                      <button
                        type="button"
                        onClick={() => setSelectedAsset(asset)}
                        className="text-left"
                      >
                        <div className="font-medium text-[var(--ove-text-primary)]">
                          {asset.asset_type}
                        </div>
                        <div className="font-mono text-[11px] tabular-nums text-[var(--ove-text-muted)]">
                          {asset.duration_seconds}s · {asset.audio_format.toUpperCase()}
                        </div>
                      </button>
                    </div>
                    <StatusBadge tone="neutral" label={asset.audio_format.toUpperCase()} />
                  </div>
                );
              })}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
