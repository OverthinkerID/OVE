import { OVEApiClient } from "@ove/api-client";
import type { GenerationJob, NLPNormalizeResult } from "@ove/shared-types";
import { useEffect, useMemo, useState } from "react";

import { AppIcon } from "../components/AppIcon";
import {
  ReelsAudioPlayer,
  ReelsSelect,
  ReelsToggle,
} from "../components/ReelsControls";
import { StatusBadge } from "../components/StatusBadge";
import { useToast } from "../components/ToastContext";
import { useStudioStore } from "../store/useStudioStore";

interface HistoryEntry {
  id: string;
  assetId: string;
  snippet: string;
  model: string;
  createdAt: string;
}

const HISTORY_STORAGE_KEY = "ove-tts-history";

function loadHistory(): HistoryEntry[] {
  try {
    const raw = localStorage.getItem(HISTORY_STORAGE_KEY);
    return raw ? (JSON.parse(raw) as HistoryEntry[]) : [];
  } catch {
    return [];
  }
}

export function TextToSpeechPage() {
  const { engines, voices, apiBaseUrl, setActiveRoute } = useStudioStore();
  const { showToast } = useToast();
  const [text, setText] = useState(
    "Di Gotham City, anggaran riset Wayne Enterprises sebesar Rp150.000 dibahas oleh JLA dan GCPD pukul 08.30 WIB.",
  );
  const [voiceProfileId, setVoiceProfileId] = useState("");
  const [voiceDesignPrompt, setVoiceDesignPrompt] = useState("");
  const [selectedSlug, setSelectedSlug] = useState("voxcpm-2");
  const [normalizeIndonesian, setNormalizeIndonesian] = useState(true);
  const [seedInput, setSeedInput] = useState("");
  const [nlpPreview, setNlpPreview] = useState<NLPNormalizeResult | null>(null);
  const [risks, setRisks] = useState<Array<{ token: string; category: string }>>([]);
  const [job, setJob] = useState<GenerationJob | null>(null);
  const [history, setHistory] = useState<HistoryEntry[]>(loadHistory);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const client = useMemo(() => new OVEApiClient(apiBaseUrl), [apiBaseUrl]);
  const activeEngine = engines.find((e) => e.slug === selectedSlug);
  const isEngineLoaded = activeEngine?.runtime_status === "loaded";

  // Live WebSocket progress with HTTP polling fallback
  useEffect(() => {
    if (!job || (job.status !== "queued" && job.status !== "running")) return;

    let cancelled = false;
    let pollTimer: ReturnType<typeof setInterval> | null = null;
    let ws: WebSocket | null = null;

    const startPolling = () => {
      if (pollTimer || cancelled) return;
      pollTimer = setInterval(async () => {
        try {
          const updated = await client.getJob(job.id);
          if (!cancelled) setJob(updated);
        } catch (err) {
          if (!cancelled) {
            setError(err instanceof Error ? err.message : "Failed to poll job status");
          }
        }
      }, 1000);
    };

    try {
      const wsBase = apiBaseUrl.replace(/^http/i, "ws").replace(/\/+$/, "");
      ws = new WebSocket(`${wsBase}/ws/jobs/${job.id}`);
      ws.onmessage = (ev) => {
        if (cancelled) return;
        try {
          const payload = JSON.parse(ev.data as string) as GenerationJob;
          setJob(payload);
        } catch {
          startPolling();
        }
      };
      ws.onerror = () => startPolling();
    } catch {
      startPolling();
    }

    return () => {
      cancelled = true;
      if (ws) ws.close();
      if (pollTimer) clearInterval(pollTimer);
    };
  }, [job?.id, job?.status, apiBaseUrl, client]);

  // Persist completed synthesis into local history
  useEffect(() => {
    if (job?.status === "completed" && job.audio_asset_id) {
      const assetId = job.audio_asset_id;
      setHistory((prev) => {
        if (prev.some((h) => h.id === job.id)) return prev;
        const entry: HistoryEntry = {
          id: job.id,
          assetId,
          snippet: text.trim().slice(0, 72),
          model: selectedSlug,
          createdAt: new Date().toLocaleTimeString(),
        };
        const next = [entry, ...prev].slice(0, 10);
        try {
          localStorage.setItem(HISTORY_STORAGE_KEY, JSON.stringify(next));
        } catch {
          // ignore storage quota
        }
        return next;
      });
      showToast("Sintesis suara 48 kHz selesai.", "success");
    }
  }, [job?.id, job?.status, job?.audio_asset_id, selectedSlug, showToast, text]);

  const handlePreviewNlp = async () => {
    if (!text.trim()) return;
    setError(null);
    try {
      const [result, riskResult] = await Promise.all([
        client.normalizeIndonesianText(text.trim()),
        client.analyzePronunciationRisks(text.trim()),
      ]);
      setNlpPreview(result);
      setRisks(riskResult.risks);
      showToast("Analisis NLP Indonesia selesai.", "info");
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Failed to normalize text";
      setError(msg);
      showToast(msg, "error");
    }
  };

  const submitGeneration = async () => {
    if (!text.trim() || submitting) return;
    setSubmitting(true);
    setError(null);
    try {
      const created = await client.createGeneration({
        model_slug: selectedSlug,
        text: text.trim(),
        voice_profile_id: voiceProfileId || undefined,
        voice_design_prompt: voiceDesignPrompt.trim() || undefined,
        seed: seedInput.trim() ? Number(seedInput) : undefined,
        normalize_indonesian: normalizeIndonesian,
      });
      setJob(created);
      showToast("Job sintesis dikirim ke backend.", "info");
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Generation request failed";
      setError(msg);
      showToast(msg, "error");
    } finally {
      setSubmitting(false);
    }
  };

  const handleGenerate = (e: React.FormEvent) => {
    e.preventDefault();
    void submitGeneration();
  };

  const origTokenSet = useMemo(() => {
    return new Set(text.toLowerCase().split(/\s+/).filter(Boolean));
  }, [text]);

  return (
    <div className="space-y-6">
      {!isEngineLoaded ? (
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-amber-500/30 bg-amber-500/10 px-4 py-3 text-xs text-amber-300">
          <div className="flex items-center gap-2">
            <AppIcon name="AlertCircle" size={16} />
            <span>
              Engine <span className="font-mono">{selectedSlug}</span> is currently{" "}
              <span className="font-mono">{activeEngine?.runtime_status ?? "unloaded"}</span>.
              Download and load the model before generating speech.
            </span>
          </div>
          <button
            type="button"
            onClick={() => setActiveRoute("ai-engines")}
            className="rounded-lg border border-amber-400/40 px-3 py-1 font-medium hover:bg-amber-500/20"
          >
            Open AI Engine Manager
          </button>
        </div>
      ) : null}

      <form
        onSubmit={handleGenerate}
        className="space-y-4 rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface)] p-5"
      >
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-sm font-medium text-[var(--ove-text-primary)]">
            Indonesian Speech Synthesis
          </h2>
          <div className="flex flex-wrap gap-2">
            <ReelsSelect
              ariaLabel="Voice Profile"
              value={voiceProfileId}
              onChange={setVoiceProfileId}
              className="min-w-[190px]"
              options={[
                { value: "", label: "Default / Voice Design" },
                ...voices.map((v) => ({
                  value: v.id,
                  label: `Cloned: ${v.name}`,
                  description: v.language,
                })),
              ]}
            />
            <ReelsSelect
              ariaLabel="AI Engine"
              value={selectedSlug}
              onChange={setSelectedSlug}
              className="min-w-[200px]"
              options={
                engines.length > 0
                  ? engines.map((e) => ({
                      value: e.slug,
                      label: `${e.name} (${e.runtime_status})`,
                    }))
                  : [{ value: "voxcpm-2", label: "VoxCPM 2 (default)" }]
              }
            />
          </div>
        </div>

        <div>
          <div className="flex flex-wrap items-center justify-between gap-2">
            <label className="text-xs text-[var(--ove-text-secondary)]">
              Indonesian Text (or supported language)
            </label>
            <div className="flex flex-wrap items-center gap-1.5">
              {[
                {
                  label: "Dokumenter",
                  value:
                    "Di Gotham City, anggaran riset Wayne Enterprises sebesar Rp150.000,- dibahas oleh JLA dan GCPD pukul 08.30 WIB.",
                },
                {
                  label: "Satuan & Pecahan",
                  value:
                    "Pada Bab IV Abad XXI, suhu 25°C, kecepatan 150 km/jam, dan campuran 1/2 liter air.",
                },
                {
                  label: "Jadwal & Email",
                  value:
                    "Rapat berlangsung pukul 08.00-10.00 WIB. Hubungi halo@overthinker.studio untuk info ke-1.",
                },
              ].map((sample) => (
                <button
                  key={sample.label}
                  type="button"
                  onClick={() => setText(sample.value)}
                  className="rounded-full border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-2.5 py-0.5 text-[10px] text-[var(--ove-text-secondary)] hover:border-[var(--ove-accent)] hover:text-[var(--ove-accent)]"
                >
                  {sample.label}
                </button>
              ))}
              <span className="font-mono text-[10px] text-[var(--ove-text-muted)]">
                ⌘/Ctrl + Enter
              </span>
            </div>
          </div>
          <textarea
            rows={4}
            value={text}
            onChange={(e) => setText(e.target.value)}
            onKeyDown={(e) => {
              if ((e.metaKey || e.ctrlKey) && e.key === "Enter") {
                e.preventDefault();
                void submitGeneration();
              }
            }}
            className="mt-1.5 w-full rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] p-3 text-sm text-[var(--ove-text-primary)] focus:border-[var(--ove-accent)] focus:outline-none"
            required
          />
          <div className="mt-1 flex flex-wrap items-center justify-between gap-2 text-[11px] text-[var(--ove-text-muted)]">
            <span className="font-mono tabular-nums">
              {text.trim().length} karakter · estimasi ~
              {Math.max(1, Math.round(text.trim().length / 13))} detik
            </span>
            {text.length > 0 ? (
              <button
                type="button"
                onClick={() => setText("")}
                className="text-xs text-[var(--ove-text-muted)] hover:text-rose-400"
              >
                Clear Text
              </button>
            ) : null}
          </div>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-3">
          <ReelsToggle
            checked={normalizeIndonesian}
            onChange={setNormalizeIndonesian}
            label="Apply Indonesian NLP normalization & custom dictionary"
          />
          <button
            type="button"
            onClick={() => void handlePreviewNlp()}
            className="rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-1.5 text-xs font-medium text-[var(--ove-text-primary)] hover:border-[var(--ove-accent)]"
          >
            Analyze Risks &amp; Preview NLP Diff
          </button>
        </div>

        {nlpPreview ? (
          <div className="space-y-2 rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] p-3 text-xs">
            <div className="flex items-center justify-between text-[var(--ove-text-muted)]">
              <span>Normalized Indonesian Diff ({nlpPreview.sentences.length} sentences)</span>
              <span className="font-mono">{nlpPreview.detected_language}</span>
            </div>
            <p className="text-sm leading-relaxed text-[var(--ove-text-primary)]">
              {nlpPreview.normalized_text.split(/(\s+)/).map((tok, i) =>
                /\S/.test(tok) && !origTokenSet.has(tok.toLowerCase()) ? (
                  <span
                    key={i}
                    className="rounded bg-[var(--ove-accent)]/15 px-1 font-medium text-[var(--ove-accent)]"
                  >
                    {tok}
                  </span>
                ) : (
                  <span key={i}>{tok}</span>
                ),
              )}
            </p>
            {risks.length > 0 ? (
              <div className="flex flex-wrap items-center gap-1.5 pt-1">
                <span className="text-[11px] text-[var(--ove-text-muted)]">Flagged tokens:</span>
                {risks.map((r, idx) => (
                  <span
                    key={`${r.token}-${idx}`}
                    className="rounded-md border border-amber-500/30 bg-amber-500/10 px-2 py-0.5 font-mono text-[11px] text-amber-300"
                  >
                    {r.token} ({r.category})
                  </span>
                ))}
              </div>
            ) : null}
          </div>
        ) : null}

        <div className="grid gap-3 sm:grid-cols-3">
          <div className="sm:col-span-2">
            <label className="text-xs text-[var(--ove-text-secondary)]">
              Optional Style / Voice Design Description (VoxCPM 2)
            </label>
            <input
              type="text"
              value={voiceDesignPrompt}
              onChange={(e) => setVoiceDesignPrompt(e.target.value)}
              placeholder="e.g. A warm, clear Indonesian documentary narrator"
              className="mt-1.5 w-full rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-2 text-sm text-[var(--ove-text-primary)] focus:border-[var(--ove-accent)] focus:outline-none"
            />
          </div>
          <div>
            <label className="text-xs text-[var(--ove-text-secondary)]">
              Seed (Optional, Reproducible)
            </label>
            <div className="mt-1.5 flex gap-2">
              <input
                type="number"
                min={0}
                value={seedInput}
                onChange={(e) => setSeedInput(e.target.value)}
                placeholder="Auto"
                className="w-full rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-2 font-mono text-sm text-[var(--ove-text-primary)] focus:border-[var(--ove-accent)] focus:outline-none"
              />
              <button
                type="button"
                onClick={() => setSeedInput(String(Math.floor(Math.random() * 999999) + 1))}
                className="shrink-0 rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-2 text-xs font-medium text-[var(--ove-text-secondary)] hover:border-[var(--ove-accent)]"
                title="Generate random seed"
              >
                Random
              </button>
            </div>
          </div>
        </div>

        <div className="flex items-center justify-between pt-2">
          <span className="text-xs text-[var(--ove-text-muted)]">
            Output: 48 kHz WAV saved to local storage
          </span>
          <button
            type="submit"
            disabled={submitting || !text.trim()}
            className="inline-flex items-center gap-2 rounded-xl bg-[var(--ove-accent)] px-4 py-2 text-xs font-medium text-white transition-colors hover:bg-[var(--ove-accent-hover)] disabled:opacity-50"
          >
            <AppIcon name="AudioLines" size={15} />
            {submitting ? "Submitting..." : "Generate Speech"}
          </button>
        </div>

        {error ? <p className="text-xs text-rose-400">{error}</p> : null}
      </form>

      {job ? (
        <div className="rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface)] p-5">
          <div className="flex items-center justify-between">
            <span className="text-sm font-medium text-[var(--ove-text-primary)]">
              Generation Job
            </span>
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

          {job.error_message ? (
            <p className="mt-3 text-xs text-rose-400">{job.error_message}</p>
          ) : null}

          {job.status === "completed" && job.audio_asset_id ? (
            <div className="mt-4 space-y-2">
              <ReelsAudioPlayer
                src={client.getAudioFileUrl(job.audio_asset_id)}
                label={`Synthesized Output (${selectedSlug} • 48 kHz)`}
              />
              <div className="flex justify-end">
                <a
                  href={client.getAudioFileUrl(job.audio_asset_id)}
                  download
                  className="inline-flex items-center gap-1.5 rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-1.5 text-xs font-medium text-[var(--ove-text-primary)] hover:border-[var(--ove-accent)]"
                >
                  <AppIcon name="Download" size={13} />
                  Download WAV
                </a>
              </div>
            </div>
          ) : null}
        </div>
      ) : null}

      {history.length > 0 ? (
        <div className="space-y-3 rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface)] p-5">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-medium text-[var(--ove-text-primary)]">
              Recent Synthesis History ({history.length})
            </h3>
            <button
              type="button"
              onClick={() => {
                setHistory([]);
                localStorage.removeItem(HISTORY_STORAGE_KEY);
              }}
              className="text-xs text-[var(--ove-text-muted)] hover:text-rose-400"
            >
              Clear History
            </button>
          </div>
          <div className="grid gap-3 md:grid-cols-2">
            {history.map((item) => (
              <ReelsAudioPlayer
                key={item.id}
                src={client.getAudioFileUrl(item.assetId)}
                label={`${item.createdAt} • ${item.snippet}`}
              />
            ))}
          </div>
        </div>
      ) : null}
    </div>
  );
}
