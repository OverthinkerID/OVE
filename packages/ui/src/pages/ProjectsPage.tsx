import { OVEApiClient } from "@ove/api-client";
import type { Project, ScriptDetail, ScriptMergeResult } from "@ove/shared-types";
import { useEffect, useMemo, useState } from "react";

import { AppIcon } from "../components/AppIcon";
import { EmptyState } from "../components/EmptyState";
import { ReelsAudioPlayer, ReelsSelect } from "../components/ReelsControls";
import { StatusBadge } from "../components/StatusBadge";
import { useStudioStore } from "../store/useStudioStore";

export function ProjectsPage() {
  const { projects, voices, createProject, apiBaseUrl } = useStudioStore();
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [activeProject, setActiveProject] = useState<Project | null>(null);
  const [scripts, setScripts] = useState<ScriptDetail[]>([]);
  const [activeScript, setActiveScript] = useState<ScriptDetail | null>(null);
  const [scriptTitle, setScriptTitle] = useState("Naskah Utama");
  const [rawText, setRawText] = useState("");
  const [importFormat, setImportFormat] = useState<"plain" | "markdown" | "csv">("plain");
  const [voiceId, setVoiceId] = useState("");
  const [mergePauseMs, setMergePauseMs] = useState(200);
  const [segmentFilter, setSegmentFilter] = useState<"all" | "completed" | "pending" | "failed">(
    "all",
  );
  const [editingSegId, setEditingSegId] = useState<string | null>(null);
  const [editingSegText, setEditingSegText] = useState("");
  const [mergedResult, setMergedResult] = useState<ScriptMergeResult | null>(null);

  const client = useMemo(() => new OVEApiClient(apiBaseUrl), [apiBaseUrl]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!title.trim()) return;
    setSubmitting(true);
    setError(null);
    try {
      await createProject(title.trim(), description.trim() || undefined);
      setTitle("");
      setDescription("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create project");
    } finally {
      setSubmitting(false);
    }
  };

  const openProject = async (project: Project) => {
    setActiveProject(project);
    setError(null);
    setMergedResult(null);
    try {
      const list = await client.listProjectScripts(project.id);
      setScripts(list);
      setActiveScript(list[0] ?? null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load project scripts");
    }
  };

  const handleCreateScript = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeProject || !rawText.trim()) return;
    setError(null);
    try {
      const created =
        importFormat === "plain"
          ? await client.createScript(activeProject.id, {
              title: scriptTitle.trim() || "Naskah",
              raw_text: rawText.trim(),
              voice_profile_id: voiceId || undefined,
            })
          : await client.importScript(activeProject.id, {
              title: scriptTitle.trim() || "Naskah Impor",
              content: rawText.trim(),
              source_format: importFormat,
            });
      setScripts((prev) => [created, ...prev]);
      setActiveScript(created);
      setRawText("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to segment script");
    }
  };

  const refreshActiveScript = async () => {
    if (!activeScript) return;
    const updated = await client.getScript(activeScript.id);
    setActiveScript(updated);
  };

  useEffect(() => {
    if (!activeScript) return;
    const hasInFlight = activeScript.segments.some(
      (s) => s.status === "queued" || s.status === "running",
    );
    if (!hasInFlight) return;
    const timer = setInterval(() => {
      void client.getScript(activeScript.id).then(setActiveScript).catch(() => {});
    }, 1500);
    return () => clearInterval(timer);
  }, [activeScript, client]);

  const handleGenerateAll = async () => {
    if (!activeScript) return;
    setError(null);
    try {
      await client.generateScriptSegments(activeScript.id);
      await refreshActiveScript();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to queue script segments");
    }
  };

  const handleRecoverFailed = async () => {
    if (!activeScript) return;
    setError(null);
    try {
      await client.recoverScriptSegments(activeScript.id);
      await refreshActiveScript();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to recover segments");
    }
  };

  const handleRegenerateOne = async (segmentId: string) => {
    setError(null);
    try {
      await client.regenerateSegment(segmentId);
      await refreshActiveScript();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to regenerate segment");
    }
  };

  const handleMerge = async () => {
    if (!activeScript) return;
    setError(null);
    try {
      const res = await client.mergeScriptAudio(activeScript.id, mergePauseMs);
      setMergedResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to merge segments");
    }
  };

  const handleExportMarkdown = () => {
    if (!activeScript) return;
    const md = activeScript.segments
      .map((s) => `## Scene ${s.scene_index + 1} · Segment ${s.segment_index + 1}\n\n${s.text}`)
      .join("\n\n");
    const blob = new Blob([`# ${activeScript.title}\n\n${md}\n`], { type: "text/markdown" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${activeScript.title.toLowerCase().replace(/[^a-z0-9]+/g, "-")}.md`;
    a.click();
    URL.revokeObjectURL(url);
  };

  if (activeProject) {
    const visibleSegments = (activeScript?.segments ?? []).filter(
      (s) => segmentFilter === "all" || s.status === segmentFilter,
    );

    return (
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface)] p-5">
          <div>
            <button
              type="button"
              onClick={() => setActiveProject(null)}
              className="text-xs text-[var(--ove-accent)] hover:underline"
            >
              Back to all projects
            </button>
            <h2 className="mt-1 text-base font-medium text-[var(--ove-text-primary)]">
              {activeProject.title} — Long-Form Narration Studio
            </h2>
          </div>
          {activeScript ? (
            <div className="flex flex-wrap items-center gap-2">
              <button
                type="button"
                onClick={() => void refreshActiveScript()}
                className="rounded-xl border border-[var(--ove-border)] px-3 py-1.5 text-xs text-[var(--ove-text-primary)]"
              >
                Refresh Status
              </button>
              <button
                type="button"
                onClick={() => void handleRecoverFailed()}
                className="rounded-xl border border-amber-500/40 px-3 py-1.5 text-xs text-amber-300"
              >
                Recover Failed
              </button>
              <button
                type="button"
                onClick={() => void handleGenerateAll()}
                className="rounded-xl bg-[var(--ove-accent)] px-3 py-1.5 text-xs font-medium text-white hover:bg-[var(--ove-accent-hover)]"
              >
                Generate Pending
              </button>
              <label className="inline-flex items-center gap-1.5 rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-2.5 py-1 text-[11px] text-[var(--ove-text-secondary)]">
                <span>Pause</span>
                <input
                  type="number"
                  min={0}
                  max={2000}
                  step={50}
                  value={mergePauseMs}
                  onChange={(e) => setMergePauseMs(Number(e.target.value) || 0)}
                  className="w-14 bg-transparent font-mono text-xs text-[var(--ove-text-primary)] outline-none"
                />
                <span>ms</span>
              </label>
              <button
                type="button"
                onClick={() => void handleMerge()}
                className="rounded-xl border border-[var(--ove-accent)] px-3 py-1.5 text-xs font-medium text-[var(--ove-accent)]"
              >
                Merge Narration
              </button>
              <button
                type="button"
                onClick={handleExportMarkdown}
                className="rounded-xl border border-[var(--ove-border)] px-3 py-1.5 text-xs text-[var(--ove-text-primary)] hover:border-[var(--ove-accent)]"
              >
                Export MD
              </button>
              <a
                href={client.getScriptSubtitleUrl(activeScript.id, "srt")}
                download
                className="rounded-xl border border-[var(--ove-border)] px-3 py-1.5 text-xs text-[var(--ove-text-primary)] hover:border-[var(--ove-accent)]"
              >
                Export SRT
              </a>
              <a
                href={client.getScriptSubtitleUrl(activeScript.id, "vtt")}
                download
                className="rounded-xl border border-[var(--ove-border)] px-3 py-1.5 text-xs text-[var(--ove-text-primary)] hover:border-[var(--ove-accent)]"
              >
                Export VTT
              </a>
            </div>
          ) : null}
        </div>

        {error ? <p className="text-xs text-rose-400">{error}</p> : null}

        {mergedResult ? (
          <div className="space-y-2 rounded-xl border border-emerald-500/30 bg-[var(--ove-surface)] p-5">
            <div className="flex items-center justify-between text-xs">
              <span className="font-medium text-[var(--ove-text-primary)]">
                Merged Narration ({mergedResult.segment_count} segments ·{" "}
                {mergedResult.duration_seconds}s)
              </span>
              <span className="font-mono text-[var(--ove-text-muted)]">
                {mergedResult.sample_rate} Hz WAV
              </span>
            </div>
            <ReelsAudioPlayer
              src={client.getAudioFileUrl(mergedResult.audio_asset_id)}
              label={`Master Narration (${mergedResult.sample_rate} Hz)`}
            />
          </div>
        ) : null}

        <form
          onSubmit={handleCreateScript}
          className="space-y-3 rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface)] p-5"
        >
          <div className="flex flex-wrap gap-3">
            <input
              type="text"
              value={scriptTitle}
              onChange={(e) => setScriptTitle(e.target.value)}
              placeholder="Script title"
              className="min-w-[200px] flex-1 rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-2 text-xs text-[var(--ove-text-primary)]"
              required
            />
            <ReelsSelect
              ariaLabel="Import Format"
              value={importFormat}
              onChange={(v) => setImportFormat(v as "plain" | "markdown" | "csv")}
              className="min-w-[175px]"
              options={[
                { value: "plain", label: "Plain Narration" },
                { value: "markdown", label: "Markdown (# Scene)" },
                { value: "csv", label: "CSV (scene,text)" },
              ]}
            />
            <ReelsSelect
              ariaLabel="Assign Voice"
              value={voiceId}
              onChange={setVoiceId}
              className="min-w-[190px]"
              options={[
                { value: "", label: "Default / Unassigned Voice" },
                ...voices.map((v) => ({ value: v.id, label: v.name })),
              ]}
            />
          </div>
          <textarea
            rows={4}
            value={rawText}
            onChange={(e) => setRawText(e.target.value)}
            placeholder="Paste Indonesian narration, Markdown (# Scene), or CSV (scene,text)..."
            className="w-full rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] p-3 text-sm text-[var(--ove-text-primary)]"
            required
          />
          <div className="flex justify-end">
            <button
              type="submit"
              className="rounded-xl bg-[var(--ove-accent)] px-4 py-2 text-xs font-medium text-white hover:bg-[var(--ove-accent-hover)]"
            >
              Segment &amp; Save Script
            </button>
          </div>
        </form>

        {activeScript ? (
          <div className="space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h3 className="text-sm font-medium text-[var(--ove-text-primary)]">
                Segments ({visibleSegments.length} / {activeScript.segments.length})
              </h3>
              <div className="flex flex-wrap items-center gap-2">
                <div className="inline-flex rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] p-0.5 text-[11px]">
                  {(["all", "completed", "pending", "failed"] as const).map((status) => (
                    <button
                      key={status}
                      type="button"
                      onClick={() => setSegmentFilter(status)}
                      className={`rounded-lg px-2.5 py-1 capitalize ${
                        segmentFilter === status
                          ? "bg-[var(--ove-surface)] font-medium text-[var(--ove-accent)]"
                          : "text-[var(--ove-text-muted)]"
                      }`}
                    >
                      {status}
                    </button>
                  ))}
                </div>
                {scripts.length > 1 ? (
                  <ReelsSelect
                    ariaLabel="Select Script"
                    value={activeScript.id}
                    onChange={(id) => {
                      const found = scripts.find((s) => s.id === id);
                      if (found) setActiveScript(found);
                    }}
                    className="min-w-[200px]"
                    options={scripts.map((s) => ({ value: s.id, label: s.title }))}
                  />
                ) : null}
              </div>
            </div>

            {visibleSegments.map((seg) => (
              <div
                key={seg.id}
                className="space-y-2 rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface)] p-4"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="font-mono text-xs text-[var(--ove-text-muted)]">
                    Scene {seg.scene_index + 1} · Segment {seg.segment_index + 1}
                    {seg.duration_seconds ? ` · ${seg.duration_seconds}s` : ""}
                  </span>
                  <div className="flex items-center gap-2">
                    <StatusBadge
                      tone={
                        seg.status === "completed"
                          ? "success"
                          : seg.status === "failed"
                            ? "error"
                            : seg.status === "pending"
                              ? "neutral"
                              : "warning"
                      }
                      label={seg.status}
                    />
                    <button
                      type="button"
                      onClick={() => {
                        setEditingSegId(seg.id);
                        setEditingSegText(seg.text);
                      }}
                      className="rounded-lg border border-[var(--ove-border)] px-2.5 py-1 text-[11px] text-[var(--ove-text-secondary)] hover:border-[var(--ove-accent)]"
                    >
                      Edit
                    </button>
                    <button
                      type="button"
                      onClick={() => void handleRegenerateOne(seg.id)}
                      className="rounded-lg border border-[var(--ove-border)] px-2.5 py-1 text-[11px] text-[var(--ove-text-primary)] hover:border-[var(--ove-accent)]"
                    >
                      Regenerate Segment
                    </button>
                  </div>
                </div>
                {editingSegId === seg.id ? (
                  <div className="space-y-2">
                    <textarea
                      rows={2}
                      value={editingSegText}
                      onChange={(e) => setEditingSegText(e.target.value)}
                      className="w-full rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] p-2.5 text-xs text-[var(--ove-text-primary)]"
                    />
                    <div className="flex justify-end gap-2">
                      <button
                        type="button"
                        onClick={() => setEditingSegId(null)}
                        className="rounded-lg border border-[var(--ove-border)] px-2.5 py-1 text-[11px] text-[var(--ove-text-muted)]"
                      >
                        Cancel
                      </button>
                      <button
                        type="button"
                        onClick={async () => {
                          if (!editingSegText.trim()) return;
                          await client.updateSegment(seg.id, { text: editingSegText.trim() });
                          setEditingSegId(null);
                          await refreshActiveScript();
                        }}
                        className="rounded-lg bg-[var(--ove-accent)] px-3 py-1 text-[11px] font-medium text-white"
                      >
                        Save Text
                      </button>
                    </div>
                  </div>
                ) : (
                  <p className="text-xs text-[var(--ove-text-primary)]">{seg.text}</p>
                )}
                {seg.audio_asset_id ? (
                  <ReelsAudioPlayer src={client.getAudioFileUrl(seg.audio_asset_id)} />
                ) : null}
              </div>
            ))}
          </div>
        ) : null}
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <form
        onSubmit={handleSubmit}
        className="rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface)] p-5"
      >
        <h2 className="text-sm font-medium text-[var(--ove-text-primary)]">
          Create Narration Project
        </h2>
        <div className="mt-4 grid gap-3 sm:grid-cols-3">
          <input
            type="text"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="Project title (e.g. Dokumenter Gotham)"
            className="rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-2 text-sm text-[var(--ove-text-primary)] placeholder:text-[var(--ove-text-muted)] focus:border-[var(--ove-accent)] focus:outline-none"
            required
          />
          <input
            type="text"
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="Optional description"
            className="rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-2 text-sm text-[var(--ove-text-primary)] placeholder:text-[var(--ove-text-muted)] focus:border-[var(--ove-accent)] focus:outline-none"
          />
          <button
            type="submit"
            disabled={submitting || !title.trim()}
            className="inline-flex items-center justify-center gap-2 rounded-xl bg-[var(--ove-accent)] px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-[var(--ove-accent-hover)] disabled:opacity-50"
          >
            <AppIcon name="Plus" size={16} />
            {submitting ? "Creating..." : "Create Project"}
          </button>
        </div>
        {error ? <p className="mt-2 text-xs text-rose-400">{error}</p> : null}
      </form>

      {projects.length === 0 ? (
        <EmptyState
          icon="FolderKanban"
          title="No projects yet"
          description="Create your first Indonesian narration project above. Projects persist in local SQLite storage across restarts."
        />
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {projects.map((project) => (
            <div
              key={project.id}
              className="flex flex-col justify-between rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface)] p-5"
            >
              <div>
                <div className="flex items-start justify-between gap-2">
                  <h3 className="text-sm font-medium text-[var(--ove-text-primary)]">
                    {project.title}
                  </h3>
                  <StatusBadge tone="success" label={project.status} />
                </div>
                {project.description ? (
                  <p className="mt-2 text-xs text-[var(--ove-text-secondary)]">
                    {project.description}
                  </p>
                ) : null}
              </div>
              <div className="mt-4 flex items-center justify-between border-t border-[var(--ove-border)] pt-3 text-xs text-[var(--ove-text-muted)]">
                <span>{project.language}</span>
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={async () => {
                      const nextStatus = project.status === "archived" ? "active" : "archived";
                      await client.updateProject(project.id, { status: nextStatus });
                      await useStudioStore.getState().refreshAll();
                    }}
                    className="text-[var(--ove-text-secondary)] hover:text-[var(--ove-accent)]"
                  >
                    {project.status === "archived" ? "Activate" : "Archive"}
                  </button>
                  <button
                    type="button"
                    onClick={async () => {
                      await client.deleteProject(project.id);
                      await useStudioStore.getState().refreshAll();
                    }}
                    className="text-rose-400 hover:underline"
                  >
                    Delete
                  </button>
                  <button
                    type="button"
                    onClick={() => void openProject(project)}
                    className="font-medium text-[var(--ove-accent)] hover:underline"
                  >
                    Open Script Studio
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
