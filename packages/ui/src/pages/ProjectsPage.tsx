import { useState } from "react";

import { AppIcon } from "../components/AppIcon";
import { EmptyState } from "../components/EmptyState";
import { StatusBadge } from "../components/StatusBadge";
import { useStudioStore } from "../store/useStudioStore";

export function ProjectsPage() {
  const { projects, createProject } = useStudioStore();
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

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
            placeholder="Project title (e.g. Dokumenter Sejarah)"
            className="rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-2 text-sm text-[var(--ove-text-primary)] placeholder:text-[var(--ove-text-muted)] focus:border-[var(--ove-accent)] focus:outline-none"
            required
          />
          <input
            type="text"
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="Optional description"
            className="rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-2 text-sm text-[var(--ove-text-primary)] placeholder:text-[var(--ove-text-muted)] focus:border-[var(--ove-accent)] focus:outline-none"
          />
          <button
            type="submit"
            disabled={submitting || !title.trim()}
            className="inline-flex items-center justify-center gap-2 rounded-lg bg-[var(--ove-accent)] px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-[var(--ove-accent-hover)] disabled:opacity-50"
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
              <div className="mt-4 border-t border-[var(--ove-border)] pt-3 text-xs text-[var(--ove-text-muted)]">
                <div className="flex items-center justify-between">
                  <span>Language: {project.language}</span>
                  <span className="font-mono tabular-nums">
                    {new Date(project.created_at).toLocaleDateString()}
                  </span>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
