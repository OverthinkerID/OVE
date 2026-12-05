import { OVEApiClient } from "@ove/api-client";
import type { AudioAnalysis, GenerationJob, VoiceProfile } from "@ove/shared-types";
import { useEffect, useMemo, useRef, useState } from "react";

import { AppIcon } from "../components/AppIcon";
import { ReelsAudioPlayer, ReelsToggle } from "../components/ReelsControls";
import { StatusBadge } from "../components/StatusBadge";
import { useToast } from "../components/ToastContext";
import { useStudioStore } from "../store/useStudioStore";

export function VoiceCloningPage() {
  const { apiBaseUrl, createVoice, setActiveRoute } = useStudioStore();
  const { showToast } = useToast();
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [analysis, setAnalysis] = useState<AudioAnalysis | null>(null);
  const [analyzing, setAnalyzing] = useState(false);
  const [isDragging, setIsDragging] = useState(false);

  const [isRecording, setIsRecording] = useState(false);
  const [recordSeconds, setRecordSeconds] = useState(0);
  const recorderRef = useRef<MediaRecorder | null>(null);
  const recordTimerRef = useRef<ReturnType<typeof setInterval> | null>(null);

  const [name, setName] = useState("");
  const [category, setCategory] = useState("Narration");
  const [speakerName, setSpeakerName] = useState("");
  const [transcript, setTranscript] = useState("");
  const [enhanceAudio, setEnhanceAudio] = useState(false);
  const [authorized, setAuthorized] = useState(false);

  const [createdProfile, setCreatedProfile] = useState<VoiceProfile | null>(null);
  const [previewText, setPreviewText] = useState(
    "Halo, ini adalah pratinjau suara hasil kloning di Overthinker Voice Engine.",
  );
  const [previewJob, setPreviewJob] = useState<GenerationJob | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const client = useMemo(() => new OVEApiClient(apiBaseUrl), [apiBaseUrl]);

  useEffect(() => {
    if (!previewJob || (previewJob.status !== "queued" && previewJob.status !== "running")) return;
    let cancelled = false;
    let pollTimer: ReturnType<typeof setInterval> | null = null;
    let ws: WebSocket | null = null;

    const startPolling = () => {
      if (pollTimer || cancelled) return;
      pollTimer = setInterval(async () => {
        try {
          const updated = await client.getJob(previewJob.id);
          if (!cancelled) setPreviewJob(updated);
        } catch (err) {
          if (!cancelled) setError(err instanceof Error ? err.message : "Failed to poll preview job");
        }
      }, 1000);
    };

    try {
      const wsBase = apiBaseUrl.replace(/^http/i, "ws").replace(/\/+$/, "");
      ws = new WebSocket(`${wsBase}/ws/jobs/${previewJob.id}`);
      ws.onmessage = (ev) => {
        if (cancelled) return;
        try {
          setPreviewJob(JSON.parse(ev.data as string) as GenerationJob);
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
      ws?.close();
      if (pollTimer) clearInterval(pollTimer);
    };
  }, [previewJob?.id, previewJob?.status, apiBaseUrl, client]);

  useEffect(() => {
    return () => {
      if (recordTimerRef.current) clearInterval(recordTimerRef.current);
      if (recorderRef.current && recorderRef.current.state !== "inactive") {
        recorderRef.current.stop();
      }
    };
  }, []);

  const handleFileChange = async (file: File | null) => {
    setSelectedFile(file);
    setAnalysis(null);
    setError(null);
    setCreatedProfile(null);
    setPreviewJob(null);
    if (!file) return;

    setAnalyzing(true);
    try {
      const result = await client.analyzeVoiceAudio(file);
      setAnalysis(result);
      showToast("Analisis kualitas rekaman selesai.", "success");
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Audio analysis failed";
      setError(msg);
      showToast(msg, "error");
    } finally {
      setAnalyzing(false);
    }
  };

  const handleToggleRecording = async () => {
    if (isRecording) {
      recorderRef.current?.stop();
      if (recordTimerRef.current) clearInterval(recordTimerRef.current);
      setIsRecording(false);
      return;
    }

    if (!navigator.mediaDevices?.getUserMedia) {
      showToast("Perekam mikrofon tidak tersedia di browser ini.", "error");
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const chunks: BlobPart[] = [];
      const recorder = new MediaRecorder(stream);
      recorder.ondataavailable = (ev) => {
        if (ev.data.size > 0) chunks.push(ev.data);
      };
      recorder.onstop = async () => {
        stream.getTracks().forEach((t) => t.stop());
        const rawBlob = new Blob(chunks);
        try {
          const AudioCtx = window.AudioContext || (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
          const audioCtx = new AudioCtx();
          const decoded = await audioCtx.decodeAudioData(await rawBlob.arrayBuffer());
          const samples = decoded.getChannelData(0);
          const buf = new ArrayBuffer(44 + samples.length * 2);
          const view = new DataView(buf);
          const writeStr = (off: number, s: string) => {
            for (let i = 0; i < s.length; i++) view.setUint8(off + i, s.charCodeAt(i));
          };
          writeStr(0, "RIFF");
          view.setUint32(4, 36 + samples.length * 2, true);
          writeStr(8, "WAVEfmt ");
          view.setUint32(16, 16, true);
          view.setUint16(20, 1, true);
          view.setUint16(22, 1, true);
          view.setUint32(24, decoded.sampleRate, true);
          view.setUint32(28, decoded.sampleRate * 2, true);
          view.setUint16(32, 2, true);
          view.setUint16(34, 16, true);
          writeStr(36, "data");
          view.setUint32(40, samples.length * 2, true);
          for (let i = 0; i < samples.length; i++) {
            const s = Math.max(-1, Math.min(1, samples[i]));
            view.setInt16(44 + i * 2, s < 0 ? s * 0x8000 : s * 0x7fff, true);
          }
          await audioCtx.close();
          const wavFile = new File([buf], `mic-recording-${Date.now()}.wav`, { type: "audio/wav" });
          void handleFileChange(wavFile);
        } catch {
          const fallbackFile = new File([rawBlob], `mic-recording-${Date.now()}.webm`, { type: rawBlob.type || "audio/webm" });
          void handleFileChange(fallbackFile);
        }
      };
      recorderRef.current = recorder;
      setRecordSeconds(0);
      setIsRecording(true);
      recorder.start();
      recordTimerRef.current = setInterval(() => {
        setRecordSeconds((s) => s + 1);
      }, 1000);
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Izin mikrofon ditolak.", "error");
    }
  };

  const handleCreateProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedFile || !name.trim() || !authorized) return;

    setSubmitting(true);
    setError(null);
    try {
      const formData = new FormData();
      formData.append("file", selectedFile);
      formData.append("name", name.trim());
      formData.append("category", category.trim() || "Narration");
      formData.append("language", "id-ID");
      formData.append("model_slug", "voxcpm-2");
      formData.append("speaker_name", speakerName.trim() || name.trim());
      formData.append("consent_status", "authorized");
      formData.append("consent_scope", "local_synthesis");
      formData.append("enhance", enhanceAudio ? "true" : "false");
      if (transcript.trim()) {
        formData.append("transcript", transcript.trim());
      }

      const profile = await createVoice(formData);
      setCreatedProfile(profile);
      showToast(`Profil suara "${profile.name}" disimpan.`, "success");
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Failed to create voice profile";
      setError(msg);
      showToast(msg, "error");
    } finally {
      setSubmitting(false);
    }
  };

  const handleGeneratePreview = async () => {
    if (!createdProfile) return;
    setError(null);
    try {
      const job = await client.previewVoice(createdProfile.id, previewText.trim());
      setPreviewJob(job);
      showToast("Pratinjau kloning suara sedang diproses.", "info");
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Preview generation failed";
      setError(msg);
      showToast(msg, "error");
    }
  };

  return (
    <div className="space-y-6">
      <div className="rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface)] p-5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-sm font-medium text-[var(--ove-text-primary)]">
              1. Upload, Drop, or Record Reference Audio
            </h2>
            <p className="mt-1 text-xs text-[var(--ove-text-secondary)]">
              Supported formats: WAV, FLAC, MP3 (1.5s–120s). Recordings remain strictly local.
            </p>
          </div>
          <div className="flex items-center gap-2">
            {analyzing ? <StatusBadge tone="warning" label="Analyzing audio..." /> : null}
            <button
              type="button"
              onClick={() => void handleToggleRecording()}
              className={`inline-flex items-center gap-1.5 rounded-xl border px-3 py-1.5 text-xs font-medium transition-colors ${
                isRecording
                  ? "border-rose-500/40 bg-rose-500/15 text-rose-300"
                  : "border-[var(--ove-border)] bg-[var(--ove-surface-alt)] text-[var(--ove-text-primary)] hover:border-[var(--ove-accent)]"
              }`}
            >
              <AppIcon name="Mic" size={14} />
              <span>
                {isRecording
                  ? `Stop Recording (${String(Math.floor(recordSeconds / 60)).padStart(2, "0")}:${String(recordSeconds % 60).padStart(2, "0")})`
                  : "Record Microphone"}
              </span>
            </button>
          </div>
        </div>

        <div
          onDragOver={(e) => {
            e.preventDefault();
            setIsDragging(true);
          }}
          onDragLeave={() => setIsDragging(false)}
          onDrop={(e) => {
            e.preventDefault();
            setIsDragging(false);
            const dropped = e.dataTransfer.files?.[0] ?? null;
            if (dropped) void handleFileChange(dropped);
          }}
          className={`mt-4 rounded-xl border border-dashed p-4 transition-colors ${
            isDragging
              ? "border-[var(--ove-accent)] bg-[var(--ove-accent)]/10"
              : "border-[var(--ove-border)] bg-[var(--ove-surface-alt)]"
          }`}
        >
          <input
            type="file"
            accept=".wav,.flac,.mp3,audio/wav,audio/flac,audio/mpeg"
            onChange={(e) => void handleFileChange(e.target.files?.[0] ?? null)}
            className="block w-full cursor-pointer text-xs text-[var(--ove-text-secondary)] file:mr-4 file:rounded-lg file:border-0 file:bg-[var(--ove-accent)] file:px-3 file:py-1.5 file:text-xs file:font-medium file:text-white"
          />
          {selectedFile ? (
            <div className="mt-2 font-mono text-[11px] text-[var(--ove-text-muted)]">
              Selected: {selectedFile.name} ({(selectedFile.size / 1024).toFixed(1)} KB)
            </div>
          ) : null}
        </div>

        {analysis ? (
          <div className="mt-4 space-y-3">
            <dl className="grid gap-3 sm:grid-cols-3 lg:grid-cols-6">
              <div className="rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] p-3">
                <dt className="text-[11px] text-[var(--ove-text-muted)]">Format</dt>
                <dd className="mt-1 font-mono text-xs uppercase text-[var(--ove-text-primary)]">
                  {analysis.audio_format}
                </dd>
              </div>
              <div className="rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] p-3">
                <dt className="text-[11px] text-[var(--ove-text-muted)]">Sample Rate</dt>
                <dd className="mt-1 font-mono text-xs tabular-nums text-[var(--ove-text-primary)]">
                  {analysis.sample_rate} Hz
                </dd>
              </div>
              <div className="rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] p-3">
                <dt className="text-[11px] text-[var(--ove-text-muted)]">Duration</dt>
                <dd className="mt-1 font-mono text-xs tabular-nums text-[var(--ove-text-primary)]">
                  {analysis.duration_seconds}s
                </dd>
              </div>
              <div className="rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] p-3">
                <dt className="text-[11px] text-[var(--ove-text-muted)]">Est. SNR</dt>
                <dd className="mt-1 font-mono text-xs tabular-nums text-[var(--ove-text-primary)]">
                  {analysis.estimated_snr_db} dB
                </dd>
              </div>
              <div className="rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] p-3">
                <dt className="text-[11px] text-[var(--ove-text-muted)]">Clipping</dt>
                <dd className="mt-1 text-xs text-[var(--ove-text-primary)]">
                  {analysis.is_clipping ? "Detected" : "Clean"}
                </dd>
              </div>
              <div className="rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] p-3">
                <dt className="text-[11px] text-[var(--ove-text-muted)]">Silence Ratio</dt>
                <dd className="mt-1 font-mono text-xs tabular-nums text-[var(--ove-text-primary)]">
                  {(analysis.silence_ratio * 100).toFixed(0)}%
                </dd>
              </div>
            </dl>

            {analysis.warnings.length > 0 ? (
              <div className="space-y-1 rounded-lg border border-amber-500/25 bg-amber-500/10 p-3 text-xs text-amber-300">
                {analysis.warnings.map((w) => (
                  <div key={w}>{w}</div>
                ))}
              </div>
            ) : (
              <div className="rounded-lg border border-emerald-500/25 bg-emerald-500/10 p-2.5 text-xs text-emerald-300">
                Recording quality optimal for cloning (SNR &gt;= 15 dB, clean peak levels).
              </div>
            )}
          </div>
        ) : null}
      </div>

      <form
        onSubmit={handleCreateProfile}
        className="space-y-4 rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface)] p-5"
      >
        <h2 className="text-sm font-medium text-[var(--ove-text-primary)]">
          2. Voice Profile &amp; Speaker Consent
        </h2>

        <div className="grid gap-3 sm:grid-cols-3">
          <input
            type="text"
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="Voice profile name"
            className="rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-2 text-sm text-[var(--ove-text-primary)] focus:border-[var(--ove-accent)] focus:outline-none"
            required
          />
          <input
            type="text"
            value={speakerName}
            onChange={(e) => setSpeakerName(e.target.value)}
            placeholder="Speaker / talent name"
            className="rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-2 text-sm text-[var(--ove-text-primary)] focus:border-[var(--ove-accent)] focus:outline-none"
          />
          <input
            type="text"
            value={category}
            onChange={(e) => setCategory(e.target.value)}
            placeholder="Category (e.g. Narration)"
            className="rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-2 text-sm text-[var(--ove-text-primary)] focus:border-[var(--ove-accent)] focus:outline-none"
          />
        </div>

        <div>
          <label className="text-xs text-[var(--ove-text-secondary)]">
            Optional Reference Transcript (enables Ultimate Cloning continuation mode in VoxCPM 2)
          </label>
          <textarea
            rows={2}
            value={transcript}
            onChange={(e) => setTranscript(e.target.value)}
            placeholder="Exact words spoken in the reference recording (optional)"
            className="mt-1.5 w-full rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] p-3 text-sm text-[var(--ove-text-primary)] focus:border-[var(--ove-accent)] focus:outline-none"
          />
        </div>

        <div className="space-y-3 rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] p-4">
          <ReelsToggle
            checked={enhanceAudio}
            onChange={setEnhanceAudio}
            label="Apply Pre-Cloning Enhancer"
            description="80 Hz high-pass rumble filter & gentle noise gate"
          />
          <ReelsToggle
            checked={authorized}
            onChange={setAuthorized}
            label="Speaker Authorization & Local Consent"
            description="I confirm that I am the speaker or have explicit written authorization to clone and synthesize this voice locally."
          />
        </div>

        <div className="flex justify-end">
          <button
            type="submit"
            disabled={submitting || !selectedFile || !analysis || !name.trim() || !authorized}
            className="inline-flex items-center gap-2 rounded-xl bg-[var(--ove-accent)] px-4 py-2 text-xs font-medium text-white transition-colors hover:bg-[var(--ove-accent-hover)] disabled:opacity-50"
          >
            <AppIcon name="Mic" size={15} />
            {submitting ? "Saving Profile..." : "Create Voice Profile"}
          </button>
        </div>
      </form>

      {error ? (
        <div className="flex items-center gap-2 rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-xs text-rose-300">
          <AppIcon name="AlertCircle" size={16} />
          <span>{error}</span>
        </div>
      ) : null}

      {createdProfile ? (
        <div className="space-y-4 rounded-xl border border-emerald-500/30 bg-[var(--ove-surface)] p-5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h3 className="text-sm font-medium text-[var(--ove-text-primary)]">
                3. Profile Saved: {createdProfile.name}
              </h3>
              <p className="text-xs text-[var(--ove-text-secondary)]">
                Normalized reference audio saved locally. Generate a cloned preview or open Voice
                Library.
              </p>
            </div>
            <button
              type="button"
              onClick={() => setActiveRoute("voice-library")}
              className="rounded-xl border border-[var(--ove-border)] px-3 py-1.5 text-xs font-medium text-[var(--ove-text-primary)] hover:border-[var(--ove-accent)]"
            >
              View in Voice Library
            </button>
          </div>

          <div className="flex flex-wrap gap-2">
            <input
              type="text"
              value={previewText}
              onChange={(e) => setPreviewText(e.target.value)}
              className="min-w-[260px] flex-1 rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-2 text-xs text-[var(--ove-text-primary)]"
            />
            <button
              type="button"
              onClick={() => void handleGeneratePreview()}
              className="rounded-xl bg-[var(--ove-accent)] px-4 py-2 text-xs font-medium text-white hover:bg-[var(--ove-accent-hover)]"
            >
              Generate Cloned Preview
            </button>
          </div>

          {previewJob?.status === "completed" && previewJob.audio_asset_id ? (
            <ReelsAudioPlayer
              src={client.getAudioFileUrl(previewJob.audio_asset_id)}
              label={`Cloned Preview (${createdProfile.name})`}
            />
          ) : previewJob ? (
            <p className="text-xs text-[var(--ove-text-secondary)]">
              Preview job status: {previewJob.status}
              {previewJob.error_message ? ` — ${previewJob.error_message}` : ""}
            </p>
          ) : null}
        </div>
      ) : null}
    </div>
  );
}
