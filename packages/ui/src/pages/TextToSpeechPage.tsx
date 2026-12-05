import { OVEApiClient } from "@ove/api-client";
import type { GenerationJob, NLPNormalizeResult } from "@ove/shared-types";
import { useEffect, useState } from "react";

import { AppIcon } from "../components/AppIcon";
import { StatusBadge } from "../components/StatusBadge";
import { useStudioStore } from "../store/useStudioStore";

export function TextToSpeechPage() {
  const { engines, voices, apiBaseUrl, setActiveRoute } = useStudioStore();
  const [text, setText] = useState(
    "Di Gotham City, anggaran riset Wayne Enterprises sebesar Rp150.000 dibahas oleh JLA dan GCPD pukul 08.30 WIB.",
  );
  const [voiceProfileId, setVoiceProfileId] = useState("");
  const [voiceDesignPrompt, setVoiceDesignPrompt] = useState("");
  const [selectedSlug, setSelectedSlug] = useState("voxcpm-2");
  const [normalizeIndonesian, setNormalizeIndonesian] = useState(true);
  const [nlpPreview, setNlpPreview] = useState<NLPNormalizeResult | null>(null);
  const [risks, setRisks] = useState<Array<{ token: string; category: string }>>([]);
  const [job, setJob] = useState<GenerationJob | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const client = new OVEApiClient(apiBaseUrl);
  const activeEngine = engines.find((e) => e.slug === selectedSlug);
  const isEngineLoaded = activeEngine?.runtime_status === "loaded";

  useEffect(() => {
    if (!job || (job.status !== "queued" && job.status !== "running")) return;
    const timer = setInterval(async () => {
      try {
        const updated = await client.getJob(job.id);
        setJob(updated);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to poll job status");
      }
    }, 1000);
    return () => clearInterval(timer);
  }, [job, apiBaseUrl]);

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
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to normalize text");
    }
  };

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!text.trim()) return;
    setSubmitting(true);
    setError(null);
    try {
      const created = await client.createGeneration({
        model_slug: selectedSlug,
        text: text.trim(),
        voice_profile_id: voiceProfileId || undefined,
        voice_design_prompt: voiceDesignPrompt.trim() || undefined,
      });
      setJob(created);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Generation request failed");
    } finally {
      setSubmitting(false);
    }
  };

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
            <select
              value={voiceProfileId}
              onChange={(e) => setVoiceProfileId(e.target.value)}
              className="rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-1.5 text-xs text-[var(--ove-text-primary)]"
            >
              <option value="">Default / Voice Design</option>
              {voices.map((v) => (
                <option key={v.id} value={v.id}>
                  Cloned: {v.name}
                </option>
              ))}
            </select>
            <select
              value={selectedSlug}
              onChange={(e) => setSelectedSlug(e.target.value)}
              className="rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-1.5 text-xs text-[var(--ove-text-primary)]"
            >
              {engines.map((e) => (
                <option key={e.slug} value={e.slug}>
                  {e.name} ({e.runtime_status})
                </option>
              ))}
            </select>
          </div>
        </div>

        <div>
          <label className="text-xs text-[var(--ove-text-secondary)]">
            Indonesian Text (or supported language)
          </label>
          <textarea
            rows={4}
            value={text}
            onChange={(e) => setText(e.target.value)}
            className="mt-1.5 w-full rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] p-3 text-sm text-[var(--ove-text-primary)] focus:border-[var(--ove-accent)] focus:outline-none"
            required
          />
        </div>

        <div className="flex flex-wrap items-center justify-between gap-3">
          <label className="flex items-center gap-2 text-xs text-[var(--ove-text-secondary)]">
            <input
              type="checkbox"
              checked={normalizeIndonesian}
              onChange={(e) => setNormalizeIndonesian(e.target.checked)}
              className="h-4 w-4 accent-[var(--ove-accent)]"
            />
            Apply Indonesian NLP normalization & custom dictionary
          </label>
          <button
            type="button"
            onClick={() => void handlePreviewNlp()}
            className="rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-1.5 text-xs font-medium text-[var(--ove-text-primary)] hover:border-[var(--ove-accent)]"
          >
            Analyze Risks &amp; Preview NLP
          </button>
        </div>

        {nlpPreview ? (
          <div className="space-y-2 rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] p-3 text-xs">
            <div className="flex items-center justify-between text-[var(--ove-text-muted)]">
              <span>Normalized Indonesian Output ({nlpPreview.sentences.length} sentences)</span>
              <span className="font-mono">{nlpPreview.detected_language}</span>
            </div>
            <p className="text-sm text-[var(--ove-text-primary)]">{nlpPreview.normalized_text}</p>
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

        <div>
          <label className="text-xs text-[var(--ove-text-secondary)]">
            Optional Style / Voice Design Description (VoxCPM 2)
          </label>
          <input
            type="text"
            value={voiceDesignPrompt}
            onChange={(e) => setVoiceDesignPrompt(e.target.value)}
            placeholder="e.g. A warm, clear Indonesian documentary narrator"
            className="mt-1.5 w-full rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-2 text-sm text-[var(--ove-text-primary)] focus:border-[var(--ove-accent)] focus:outline-none"
          />
        </div>

        <div className="flex items-center justify-between pt-2">
          <span className="text-xs text-[var(--ove-text-muted)]">
            Output: 48 kHz WAV saved to local storage
          </span>
          <button
            type="submit"
            disabled={submitting || !text.trim()}
            className="inline-flex items-center gap-2 rounded-lg bg-[var(--ove-accent)] px-4 py-2 text-xs font-medium text-white transition-colors hover:bg-[var(--ove-accent-hover)] disabled:opacity-50"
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
            <div className="mt-4">
              <audio controls src={client.getAudioFileUrl(job.audio_asset_id)} className="w-full" />
            </div>
          ) : null}
        </div>
      ) : null}
    </div>
  );
}
