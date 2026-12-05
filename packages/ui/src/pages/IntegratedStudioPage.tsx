import { OVEApiClient } from "@ove/api-client";
import type {
  ComposerProject,
  DirectionSettings,
  ExportJob,
  Project,
  ScriptDetail,
} from "@ove/shared-types";
import { useEffect, useState } from "react";

import { AppIcon } from "../components/AppIcon";
import { StatusBadge } from "../components/StatusBadge";
import { useToast } from "../components/ToastContext";
import { useStudioStore } from "../store/useStudioStore";

export function IntegratedStudioPage() {
  const { apiBaseUrl, voices, projects, engines, refreshAll } = useStudioStore();
  const { showToast } = useToast();
  const api = new OVEApiClient(apiBaseUrl);

  const [selectedProjectId, setSelectedProjectId] = useState<string>("");
  const [newProjectTitle, setNewProjectTitle] = useState("");
  const [selectedVoiceId, setSelectedVoiceId] = useState<string>("");
  const [selectedModelSlug, setSelectedModelSlug] = useState("voxcpm-2");
  const [direction, setDirection] = useState<DirectionSettings>({
    style: "documentary",
    emotion: "calm",
    pace: 1.0,
    intensity: 0.6,
    pause_ms: 250,
    emphasis: "moderate",
  });
  const [nlpProfileId, setNlpProfileId] = useState("documentary");
  const [scriptTitle, setScriptTitle] = useState("Naskah Utama");
  const [rawScript, setRawScript] = useState(
    "Pada tanggal 17 Agustus 1945 pukul 10.00 WIB, sejarah baru dimulai dengan semangat juang yang tinggi.",
  );
  const [nlpPreview, setNlpPreview] = useState<{
    final_tts_text: string;
    g2p_ipa: string;
  } | null>(null);
  const [activeScript, setActiveScript] = useState<ScriptDetail | null>(null);
  const [composerMode, setComposerMode] = useState<"basic" | "advanced">("basic");
  const [composerProject, setComposerProject] = useState<ComposerProject | null>(null);
  const [exportFormat, setExportFormat] = useState<"wav" | "mp3" | "flac">("wav");
  const [exportResult, setExportResult] = useState<ExportJob | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!selectedProjectId && projects.length > 0) {
      setSelectedProjectId(projects[0].id);
    }
  }, [projects, selectedProjectId]);

  useEffect(() => {
    if (!selectedVoiceId && voices.length > 0) {
      setSelectedVoiceId(voices[0].id);
    }
  }, [voices, selectedVoiceId]);

  useEffect(() => {
    if (!selectedProjectId) return;
    const loadScripts = async () => {
      try {
        const list = await api.listProjectScripts(selectedProjectId);
        setActiveScript(list[0] ?? null);
      } catch {
        setActiveScript(null);
      }
    };
    void loadScripts();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selectedProjectId]);

  const handleCreateProject = async () => {
    if (!newProjectTitle.trim()) return;
    setBusy(true);
    try {
      const created: Project = await api.createProject({ title: newProjectTitle.trim() });
      setNewProjectTitle("");
      await refreshAll();
      setSelectedProjectId(created.id);
      showToast("Proyek baru dibuat.", "success");
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Gagal membuat proyek", "error");
    } finally {
      setBusy(false);
    }
  };

  const handleInspectNlp = async () => {
    if (!rawScript.trim()) return;
    setBusy(true);
    try {
      const res = await api.inspectIndonesianText({
        text: rawScript,
        profile_id: nlpProfileId,
        model_slug: selectedModelSlug,
        project_id: selectedProjectId || undefined,
      });
      setNlpPreview({ final_tts_text: res.final_tts_text, g2p_ipa: res.g2p_ipa });
      showToast("Pra-pemrosesan Indonesian NLP selesai.", "success");
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Gagal inspeksi NLP", "error");
    } finally {
      setBusy(false);
    }
  };

  const handleCreateScriptAndGenerate = async () => {
    if (!selectedProjectId || !rawScript.trim()) {
      showToast("Pilih proyek dan isi naskah terlebih dahulu.", "error");
      return;
    }
    setBusy(true);
    try {
      const created = await api.createScript(selectedProjectId, {
        title: scriptTitle.trim() || "Naskah Utama",
        raw_text: rawScript,
        voice_profile_id: selectedVoiceId || undefined,
      });
      setActiveScript(created);
      await api.generateScriptSegments(created.id);
      const refreshed = await api.getScript(created.id);
      setActiveScript(refreshed);
      showToast("Naskah dipecah dan antrean sintesis segmen dimulai.", "success");
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Gagal memproses naskah/TTS", "error");
    } finally {
      setBusy(false);
    }
  };

  const handleSendToComposer = async () => {
    if (!selectedProjectId || !activeScript) return;
    setBusy(true);
    try {
      const cp = await api.integratedComposeProject(selectedProjectId, {
        script_id: activeScript.id,
        mode: composerMode,
        silence_gap_ms: direction.pause_ms,
      });
      setComposerProject(cp);
      showToast("Segmen berhasil disusun ke Audio Composer.", "success");
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Gagal menyusun Audio Composer", "error");
    } finally {
      setBusy(false);
    }
  };

  const handleExportFinal = async () => {
    if (!composerProject) return;
    setBusy(true);
    try {
      const job = await api.exportComposerProject(composerProject.id, {
        output_format: exportFormat,
        export_scope: composerMode === "advanced" ? "per_track" : "full_mix",
        normalize_loudness: true,
      });
      setExportResult(job);
      showToast("Ekspor audio final selesai.", "success");
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Gagal ekspor final", "error");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-5">
      <section className="rounded-2xl border border-[var(--ove-border)] bg-[var(--ove-surface)] p-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-sm font-semibold text-[var(--ove-text-primary)]">
              Integrated Production Pipeline
            </h2>
            <p className="text-xs text-[var(--ove-text-secondary)]">
              Project → Script → Voice Profile → Voice Direction → Indonesian NLP → TTS → Audio
              Composer → Final Export
            </p>
          </div>
          <div className="flex items-center gap-2">
            <StatusBadge
              tone={composerMode === "advanced" ? "warning" : "success"}
              label={`Composer: ${composerMode.toUpperCase()}`}
            />
          </div>
        </div>
      </section>

      <div className="grid gap-5 lg:grid-cols-2">
        <section className="space-y-3 rounded-2xl border border-[var(--ove-border)] bg-[var(--ove-surface)] p-5">
          <h3 className="text-xs font-semibold uppercase tracking-wider text-[var(--ove-accent)]">
            1. Project, Voice &amp; Direction
          </h3>
          <div className="flex gap-2">
            <select
              value={selectedProjectId}
              onChange={(e) => setSelectedProjectId(e.target.value)}
              className="flex-1 rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-2 text-xs text-[var(--ove-text-primary)]"
            >
              <option value="">-- Pilih Project --</option>
              {projects.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.title} ({p.language})
                </option>
              ))}
            </select>
          </div>
          <div className="flex gap-2">
            <input
              value={newProjectTitle}
              onChange={(e) => setNewProjectTitle(e.target.value)}
              placeholder="Atau buat project baru..."
              className="flex-1 rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-2 text-xs text-[var(--ove-text-primary)]"
            />
            <button
              type="button"
              disabled={busy || !newProjectTitle.trim()}
              onClick={() => void handleCreateProject()}
              className="rounded-xl bg-[var(--ove-accent)] px-3 py-2 text-xs font-medium text-slate-950 disabled:opacity-50"
            >
              Buat Project
            </button>
          </div>

          <div className="grid gap-2 sm:grid-cols-2">
            <label className="text-xs text-[var(--ove-text-secondary)]">
              Voice Profile
              <select
                value={selectedVoiceId}
                onChange={(e) => setSelectedVoiceId(e.target.value)}
                className="mt-1 w-full rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-2 text-xs text-[var(--ove-text-primary)]"
              >
                <option value="">Default Model Voice</option>
                {voices.map((v) => (
                  <option key={v.id} value={v.id}>
                    {v.name} ({v.consent?.consent_status ?? "unknown"})
                  </option>
                ))}
              </select>
            </label>
            <label className="text-xs text-[var(--ove-text-secondary)]">
              TTS Model
              <select
                value={selectedModelSlug}
                onChange={(e) => setSelectedModelSlug(e.target.value)}
                className="mt-1 w-full rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-2 text-xs text-[var(--ove-text-primary)]"
              >
                {engines.length === 0 ? (
                  <option value="voxcpm-2">voxcpm-2</option>
                ) : (
                  engines.map((e) => (
                    <option key={e.slug} value={e.slug}>
                      {e.name} ({e.runtime_status})
                    </option>
                  ))
                )}
              </select>
            </label>
          </div>

          <div className="grid gap-2 sm:grid-cols-3">
            <label className="text-xs text-[var(--ove-text-secondary)]">
              Delivery Style
              <select
                value={direction.style}
                onChange={(e) => setDirection((d) => ({ ...d, style: e.target.value }))}
                className="mt-1 w-full rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-2.5 py-2 text-xs text-[var(--ove-text-primary)]"
              >
                <option value="documentary">documentary</option>
                <option value="storytelling">storytelling</option>
                <option value="cinematic">cinematic</option>
                <option value="news">news</option>
                <option value="conversational">conversational</option>
              </select>
            </label>
            <label className="text-xs text-[var(--ove-text-secondary)]">
              Emotion
              <select
                value={direction.emotion ?? "calm"}
                onChange={(e) => setDirection((d) => ({ ...d, emotion: e.target.value }))}
                className="mt-1 w-full rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-2.5 py-2 text-xs text-[var(--ove-text-primary)]"
              >
                <option value="neutral">neutral</option>
                <option value="calm">calm</option>
                <option value="authoritative">authoritative</option>
                <option value="suspenseful">suspenseful</option>
                <option value="empathetic">empathetic</option>
                <option value="enthusiastic">enthusiastic</option>
              </select>
            </label>
            <label className="text-xs text-[var(--ove-text-secondary)]">
              NLP Profile
              <select
                value={nlpProfileId}
                onChange={(e) => setNlpProfileId(e.target.value)}
                className="mt-1 w-full rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-2.5 py-2 text-xs text-[var(--ove-text-primary)]"
              >
                <option value="documentary">Documentary</option>
                <option value="cinematic_storytelling">Cinematic Storytelling</option>
                <option value="movie_recap">Movie Recap</option>
                <option value="news_journalism">News &amp; Journalism</option>
                <option value="educational">Educational</option>
              </select>
            </label>
          </div>
        </section>

        <section className="space-y-3 rounded-2xl border border-[var(--ove-border)] bg-[var(--ove-surface)] p-5">
          <h3 className="text-xs font-semibold uppercase tracking-wider text-[var(--ove-accent)]">
            2. Script, Indonesian NLP &amp; TTS Generation
          </h3>
          <input
            value={scriptTitle}
            onChange={(e) => setScriptTitle(e.target.value)}
            placeholder="Judul naskah"
            className="w-full rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-2 text-xs text-[var(--ove-text-primary)]"
          />
          <textarea
            rows={4}
            value={rawScript}
            onChange={(e) => setRawScript(e.target.value)}
            className="w-full rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] p-3 text-xs text-[var(--ove-text-primary)]"
          />
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              disabled={busy}
              onClick={() => void handleInspectNlp()}
              className="inline-flex items-center gap-1.5 rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-2 text-xs font-medium text-[var(--ove-text-primary)] hover:border-[var(--ove-accent)]"
            >
              <AppIcon name="FileText" size={14} />
              Preview NLP
            </button>
            <button
              type="button"
              disabled={busy || !selectedProjectId}
              onClick={() => void handleCreateScriptAndGenerate()}
              className="inline-flex items-center gap-1.5 rounded-xl bg-[var(--ove-accent)] px-3 py-2 text-xs font-medium text-slate-950 disabled:opacity-50"
            >
              <AppIcon name="AudioLines" size={14} />
              Split &amp; Generate Segments
            </button>
          </div>
          {nlpPreview ? (
            <div className="rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] p-3 text-xs">
              <div className="font-medium text-[var(--ove-text-primary)]">Final TTS Text:</div>
              <div className="mt-1 text-[var(--ove-text-secondary)]">
                {nlpPreview.final_tts_text}
              </div>
              <div className="mt-1 font-mono text-[11px] text-[var(--ove-text-muted)]">
                IPA: {nlpPreview.g2p_ipa}
              </div>
            </div>
          ) : null}
        </section>
      </div>

      <section className="space-y-3 rounded-2xl border border-[var(--ove-border)] bg-[var(--ove-surface)] p-5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h3 className="text-xs font-semibold uppercase tracking-wider text-[var(--ove-accent)]">
            3. Audio Composer ({composerMode === "basic" ? "Basic" : "Advanced"}) &amp; Final Export
          </h3>
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => setComposerMode("basic")}
              className={`rounded-lg px-2.5 py-1 text-xs font-medium ${
                composerMode === "basic"
                  ? "bg-[var(--ove-accent)] text-slate-950"
                  : "border border-[var(--ove-border)] text-[var(--ove-text-secondary)]"
              }`}
            >
              Basic
            </button>
            <button
              type="button"
              onClick={() => setComposerMode("advanced")}
              className={`rounded-lg px-2.5 py-1 text-xs font-medium ${
                composerMode === "advanced"
                  ? "bg-[var(--ove-accent)] text-slate-950"
                  : "border border-[var(--ove-border)] text-[var(--ove-text-secondary)]"
              }`}
            >
              Advanced
            </button>
            <button
              type="button"
              disabled={busy || !activeScript}
              onClick={() => void handleSendToComposer()}
              className="rounded-xl border border-[var(--ove-accent)]/50 px-3 py-1.5 text-xs font-medium text-[var(--ove-accent)] hover:bg-[var(--ove-accent)]/10 disabled:opacity-40"
            >
              Send Segments to Composer
            </button>
          </div>
        </div>

        {composerProject ? (
          <div className="space-y-3 rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] p-4 text-xs">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <span className="font-semibold text-[var(--ove-text-primary)]">
                  {composerProject.title}
                </span>
                <span className="ml-2 text-[var(--ove-text-muted)]">
                  {composerProject.tracks.length} track(s) · {composerProject.master_sample_rate} Hz
                </span>
              </div>
              <div className="flex items-center gap-2">
                <select
                  value={exportFormat}
                  onChange={(e) => setExportFormat(e.target.value as "wav" | "mp3" | "flac")}
                  className="rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface)] px-2.5 py-1 text-xs"
                >
                  <option value="wav">WAV</option>
                  <option value="mp3">MP3</option>
                  <option value="flac">FLAC</option>
                </select>
                <button
                  type="button"
                  disabled={busy}
                  onClick={() => void handleExportFinal()}
                  className="rounded-xl bg-[var(--ove-accent)] px-3 py-1.5 text-xs font-medium text-slate-950"
                >
                  Final Export
                </button>
              </div>
            </div>
            {exportResult && exportResult.output_asset_ids.length > 0 ? (
              <div className="space-y-2 pt-2">
                <div className="font-medium text-emerald-400">
                  Export selesai ({exportResult.export_scope} · {exportResult.output_format.toUpperCase()})
                </div>
                <audio
                  controls
                  className="w-full"
                  src={api.getAudioFileUrl(exportResult.output_asset_ids[0])}
                />
              </div>
            ) : null}
          </div>
        ) : (
          <p className="text-xs text-[var(--ove-text-muted)]">
            Generate segmen terlebih dahulu lalu klik &quot;Send Segments to Composer&quot; untuk
            menyusun dan mengekspor master final.
          </p>
        )}
      </section>
    </div>
  );
}
