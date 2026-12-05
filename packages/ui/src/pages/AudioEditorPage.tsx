import { OVEApiClient } from "@ove/api-client";
import type { AudioAssetItem, AudioEditPayload } from "@ove/shared-types";
import { useEffect, useMemo, useRef, useState } from "react";
import WaveSurfer from "wavesurfer.js";

import { AppIcon } from "../components/AppIcon";
import { EmptyState } from "../components/EmptyState";
import { MultitrackComposerPanel } from "../components/MultitrackComposerPanel";
import { ReelsSelect, ReelsSlider, ReelsToggle } from "../components/ReelsControls";
import { StatusBadge } from "../components/StatusBadge";
import { useToast } from "../components/ToastContext";
import { useStudioStore } from "../store/useStudioStore";

export function AudioEditorPage() {
  const { projects, apiBaseUrl } = useStudioStore();
  const { showToast } = useToast();
  const [projectId, setProjectId] = useState("");
  const [assets, setAssets] = useState<AudioAssetItem[]>([]);
  const [selectedAsset, setSelectedAsset] = useState<AudioAssetItem | null>(null);
  const [compareSourceId, setCompareSourceId] = useState<string | null>(null);
  const [selectedForMerge, setSelectedForMerge] = useState<string[]>([]);
  const [isPlaying, setIsPlaying] = useState(false);
  const [playheadSec, setPlayheadSec] = useState(0);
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
  const [bgmFile, setBgmFile] = useState<File | null>(null);
  const [bgmGainDb, setBgmGainDb] = useState(-14);
  const [duckingDb, setDuckingDb] = useState(-8);

  const waveformRef = useRef<HTMLDivElement | null>(null);
  const wsRef = useRef<WaveSurfer | null>(null);
  const client = useMemo(() => new OVEApiClient(apiBaseUrl), [apiBaseUrl]);

  useEffect(() => {
    const loadAssets = async () => {
      try {
        const list = await client.listAudioAssets(projectId || undefined);
        setAssets(list);
        setSelectedAsset((prev) =>
          prev && list.some((item) => item.id === prev.id) ? prev : (list[0] ?? null),
        );
      } catch {
        // offline in unit tests
      }
    };
    void loadAssets();
  }, [projectId, client]);

  useEffect(() => {
    if (!waveformRef.current || !selectedAsset) return;
    let ws: WaveSurfer | null = null;
    try {
      ws = WaveSurfer.create({
        container: waveformRef.current,
        waveColor: "#64748B",
        progressColor: "#10B981",
        cursorColor: "#F59E0B",
        height: 92,
        barWidth: 3,
        barGap: 2,
        barRadius: 3,
        url: client.getAudioFileUrl(selectedAsset.id),
      });
      ws.on("play", () => setIsPlaying(true));
      ws.on("pause", () => setIsPlaying(false));
      ws.on("finish", () => setIsPlaying(false));
      ws.on("timeupdate", (t) => setPlayheadSec(t));
      wsRef.current = ws;
    } catch {
      wsRef.current = null;
    }
    return () => {
      ws?.destroy();
      wsRef.current = null;
      setIsPlaying(false);
      setPlayheadSec(0);
    };
  }, [selectedAsset?.id, client]);

  const handleTogglePlay = () => {
    void wsRef.current?.playPause();
  };

  const handleApplyEdit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedAsset) return;
    setBusy(true);
    setError(null);
    try {
      const sourceId = selectedAsset.id;
      const created = await client.editAudioAsset(sourceId, editParams);
      setAssets((prev) => [created, ...prev]);
      setCompareSourceId(sourceId);
      setSelectedAsset(created);
      showToast(`Ekspor ${created.audio_format.toUpperCase()} selesai dibuat.`, "success");
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Failed to export edited audio";
      setError(msg);
      showToast(msg, "error");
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
      showToast("Penggabungan multi-track selesai.", "success");
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Failed to merge audio assets";
      setError(msg);
      showToast(msg, "error");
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
        <ReelsSelect
          ariaLabel="Filter Assets by Project"
          value={projectId}
          onChange={setProjectId}
          className="min-w-[200px]"
          options={[
            { value: "", label: "All Audio Assets" },
            ...projects.map((p) => ({ value: p.id, label: `Project: ${p.title}` })),
          ]}
        />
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
                      Playhead: {playheadSec.toFixed(2)}s / {selectedAsset.duration_seconds}s ·{" "}
                      {selectedAsset.sample_rate} Hz
                    </div>
                  </div>
                  <div className="flex flex-wrap items-center gap-2">
                    <button
                      type="button"
                      onClick={() =>
                        setEditParams((p) => ({ ...p, trim_start_ms: Math.round(playheadSec * 1000) }))
                      }
                      className="rounded-xl border border-[var(--ove-border)] px-2.5 py-1.5 text-[11px] text-[var(--ove-text-secondary)] hover:border-[var(--ove-accent)]"
                    >
                      Mark Start ({Math.round(playheadSec * 1000)}ms)
                    </button>
                    <button
                      type="button"
                      onClick={() =>
                        setEditParams((p) => ({ ...p, trim_end_ms: Math.round(playheadSec * 1000) }))
                      }
                      className="rounded-xl border border-[var(--ove-border)] px-2.5 py-1.5 text-[11px] text-[var(--ove-text-secondary)] hover:border-[var(--ove-accent)]"
                    >
                      Mark End ({Math.round(playheadSec * 1000)}ms)
                    </button>
                    {compareSourceId ? (
                      <button
                        type="button"
                        onClick={() => {
                          const target = assets.find((a) => a.id === compareSourceId);
                          if (target && selectedAsset) {
                            setCompareSourceId(selectedAsset.id);
                            setSelectedAsset(target);
                          }
                        }}
                        className="rounded-xl border border-[var(--ove-accent)]/50 bg-[var(--ove-accent)]/10 px-2.5 py-1.5 text-[11px] font-medium text-[var(--ove-accent)]"
                      >
                        A/B Compare
                      </button>
                    ) : null}
                    <button
                      type="button"
                      onClick={handleTogglePlay}
                      className="inline-flex items-center gap-1.5 rounded-xl bg-[var(--ove-accent)] px-3.5 py-1.5 text-xs font-medium text-white hover:bg-[var(--ove-accent-hover)]"
                    >
                      <AppIcon name={isPlaying ? "Pause" : "Play"} size={14} />
                      {isPlaying ? "Pause" : "Play Waveform"}
                    </button>
                    <a
                      href={client.getAudioFileUrl(selectedAsset.id)}
                      download
                      className="rounded-xl border border-[var(--ove-border)] px-3 py-1.5 text-xs text-[var(--ove-text-primary)] hover:border-[var(--ove-accent)]"
                    >
                      Download
                    </a>
                  </div>
                </div>

                <div
                  ref={waveformRef}
                  className="rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] p-3"
                />

                <ReelsSlider
                  label="Timeline Zoom"
                  value={zoomPxPerSec}
                  min={20}
                  max={200}
                  step={10}
                  unit=" px/s"
                  onChange={(val) => {
                    setZoomPxPerSec(val);
                    wsRef.current?.zoom(val);
                  }}
                />
              </div>
            ) : null}

            <form
              onSubmit={handleApplyEdit}
              className="space-y-4 rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface)] p-5"
            >
              <h3 className="text-sm font-medium text-[var(--ove-text-primary)]">
                Non-Destructive Edit &amp; Studio Export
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
                    className="mt-1 w-full rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-1.5 font-mono text-xs text-[var(--ove-text-primary)]"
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
                    className="mt-1 w-full rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-1.5 font-mono text-xs text-[var(--ove-text-primary)]"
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
                    className="mt-1 w-full rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-1.5 font-mono text-xs text-[var(--ove-text-primary)]"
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
                    className="mt-1 w-full rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-1.5 font-mono text-xs text-[var(--ove-text-primary)]"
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
                    className="mt-1 w-full rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-1.5 font-mono text-xs text-[var(--ove-text-primary)]"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs text-[var(--ove-text-secondary)]">
                    Export Format
                  </label>
                  <ReelsSelect
                    ariaLabel="Export Format"
                    value={editParams.output_format}
                    onChange={(fmt) =>
                      setEditParams({
                        ...editParams,
                        output_format: fmt as "wav" | "flac" | "mp3",
                      })
                    }
                    options={[
                      { value: "wav", label: "WAV (48 kHz PCM)" },
                      { value: "flac", label: "FLAC (48 kHz Lossless)" },
                      { value: "mp3", label: "MP3 (48 kHz)" },
                    ]}
                  />
                </div>
                <div>
                  <label className="text-xs text-[var(--ove-text-secondary)]">
                    Leading Silence (ms)
                  </label>
                  <input
                    type="number"
                    min={0}
                    max={10000}
                    step={50}
                    value={editParams.leading_silence_ms}
                    onChange={(e) =>
                      setEditParams({ ...editParams, leading_silence_ms: Number(e.target.value) })
                    }
                    className="mt-1 w-full rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-1.5 font-mono text-xs text-[var(--ove-text-primary)]"
                  />
                </div>
                <div>
                  <label className="text-xs text-[var(--ove-text-secondary)]">
                    Trailing Silence (ms)
                  </label>
                  <input
                    type="number"
                    min={0}
                    max={10000}
                    step={50}
                    value={editParams.trailing_silence_ms}
                    onChange={(e) =>
                      setEditParams({ ...editParams, trailing_silence_ms: Number(e.target.value) })
                    }
                    className="mt-1 w-full rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-1.5 font-mono text-xs text-[var(--ove-text-primary)]"
                  />
                </div>
              </div>

              <div className="flex flex-wrap items-center justify-between gap-3 pt-2">
                <ReelsToggle
                  checked={Boolean(editParams.normalize_loudness)}
                  onChange={(val) => setEditParams({ ...editParams, normalize_loudness: val })}
                  label="Loudness normalize (-16 dBFS RMS, peak limited)"
                />
                <button
                  type="submit"
                  disabled={busy || !selectedAsset}
                  className="rounded-xl bg-[var(--ove-accent)] px-4 py-2 text-xs font-medium text-white hover:bg-[var(--ove-accent-hover)] disabled:opacity-50"
                >
                  {busy ? "Processing..." : "Create Edited Export"}
                </button>
              </div>
            </form>

            <form
              onSubmit={async (e) => {
                e.preventDefault();
                if (!selectedAsset || !bgmFile) return;
                setBusy(true);
                setError(null);
                try {
                  const fd = new FormData();
                  fd.append("bgm_file", bgmFile);
                  fd.append("bgm_gain_db", String(bgmGainDb));
                  fd.append("ducking_db", String(duckingDb));
                  fd.append("output_format", editParams.output_format);
                  const mixed = await client.mixAudioWithBgm(selectedAsset.id, fd);
                  setAssets((prev) => [mixed, ...prev]);
                  setCompareSourceId(selectedAsset.id);
                  setSelectedAsset(mixed);
                  showToast("Mixing BGM Auto-Ducking selesai.", "success");
                } catch (err) {
                  const msg = err instanceof Error ? err.message : "Failed to mix BGM";
                  setError(msg);
                  showToast(msg, "error");
                } finally {
                  setBusy(false);
                }
              }}
              className="space-y-4 rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface)] p-5"
            >
              <div>
                <h3 className="text-sm font-medium text-[var(--ove-text-primary)]">
                  Mix Background Music (Auto-Ducking)
                </h3>
                <p className="mt-1 text-xs text-[var(--ove-text-secondary)]">
                  Automatically lowers BGM volume while voice narration is active.
                </p>
              </div>
              <div className="grid gap-3 sm:grid-cols-3">
                <div>
                  <label className="text-xs text-[var(--ove-text-secondary)]">
                    BGM Audio (.wav/.mp3/.flac)
                  </label>
                  <input
                    type="file"
                    accept=".wav,.mp3,.flac"
                    onChange={(e) => setBgmFile(e.target.files?.[0] ?? null)}
                    className="mt-1 w-full rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-2.5 py-1.5 text-xs text-[var(--ove-text-primary)]"
                  />
                </div>
                <ReelsSlider
                  label="BGM Gain"
                  value={bgmGainDb}
                  min={-30}
                  max={0}
                  step={1}
                  unit=" dB"
                  onChange={setBgmGainDb}
                />
                <ReelsSlider
                  label="Ducking Depth"
                  value={duckingDb}
                  min={-20}
                  max={0}
                  step={1}
                  unit=" dB"
                  onChange={setDuckingDb}
                />
              </div>
              <div className="flex justify-end">
                <button
                  type="submit"
                  disabled={busy || !selectedAsset || !bgmFile}
                  className="rounded-xl border border-[var(--ove-accent)] bg-[var(--ove-accent)]/15 px-4 py-2 text-xs font-medium text-[var(--ove-accent)] hover:bg-[var(--ove-accent)] hover:text-white disabled:opacity-50"
                >
                  {busy ? "Mixing..." : "Mix Narration + BGM"}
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
                  className="rounded-xl bg-[var(--ove-accent)] px-2.5 py-1 text-[11px] font-medium text-white"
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
                    className={`flex items-center justify-between gap-2 rounded-xl border p-3 text-xs ${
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
                    <div className="flex items-center gap-1.5">
                      <StatusBadge tone="neutral" label={asset.audio_format.toUpperCase()} />
                      <button
                        type="button"
                        onClick={async () => {
                          try {
                            await client.deleteAudioAsset(asset.id);
                            setAssets((prev) => prev.filter((a) => a.id !== asset.id));
                            if (selectedAsset?.id === asset.id) {
                              setSelectedAsset(null);
                            }
                            showToast("Versi audio dihapus.", "info");
                          } catch (err) {
                            showToast(
                              err instanceof Error ? err.message : "Gagal menghapus aset audio",
                              "error",
                            );
                          }
                        }}
                        aria-label={`Delete ${asset.id}`}
                        className="rounded-lg p-1 text-[var(--ove-text-muted)] hover:bg-rose-500/10 hover:text-rose-400"
                      >
                        <AppIcon name="Trash2" size={13} />
                      </button>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        </div>
      )}

      <MultitrackComposerPanel apiBaseUrl={apiBaseUrl} projectId={projectId} assets={assets} />
    </div>
  );
}
