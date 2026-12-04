import { useState } from "react";

import { AppIcon } from "../components/AppIcon";
import { EmptyState } from "../components/EmptyState";
import { StatusBadge } from "../components/StatusBadge";
import { useStudioStore } from "../store/useStudioStore";

export function VoiceLibraryPage() {
  const { voices, createVoice, deleteVoice } = useStudioStore();
  const [search, setSearch] = useState("");
  const [name, setName] = useState("");
  const [category, setCategory] = useState("Narration");
  const [submitting, setSubmitting] = useState(false);

  const filtered = voices.filter(
    (v) =>
      v.name.toLowerCase().includes(search.toLowerCase()) ||
      (v.category ?? "").toLowerCase().includes(search.toLowerCase()),
  );

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim()) return;
    setSubmitting(true);
    try {
      await createVoice({
        name: name.trim(),
        category,
        language: "id-ID",
        model_slug: "voxcpm-2",
      });
      setName("");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="grid gap-4 lg:grid-cols-2">
        <form
          onSubmit={handleCreate}
          className="rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface)] p-5"
        >
          <h2 className="text-sm font-medium text-[var(--ove-text-primary)]">
            Register Voice Profile Metadata
          </h2>
          <p className="mt-1 text-xs text-[var(--ove-text-secondary)]">
            Reference audio upload and cloning conditioning activate in Phase 03.
          </p>
          <div className="mt-3 flex flex-wrap gap-2">
            <input
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="Voice profile name"
              className="min-w-[180px] flex-1 rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-2 text-sm text-[var(--ove-text-primary)] placeholder:text-[var(--ove-text-muted)] focus:border-[var(--ove-accent)] focus:outline-none"
              required
            />
            <input
              type="text"
              value={category}
              onChange={(e) => setCategory(e.target.value)}
              placeholder="Category"
              className="w-32 rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-2 text-sm text-[var(--ove-text-primary)] focus:border-[var(--ove-accent)] focus:outline-none"
            />
            <button
              type="submit"
              disabled={submitting || !name.trim()}
              className="inline-flex items-center gap-1.5 rounded-lg bg-[var(--ove-accent)] px-3.5 py-2 text-sm font-medium text-white transition-colors hover:bg-[var(--ove-accent-hover)] disabled:opacity-50"
            >
              <AppIcon name="Plus" size={16} />
              Add
            </button>
          </div>
        </form>

        <div className="flex flex-col justify-end rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface)] p-5">
          <label className="text-xs text-[var(--ove-text-secondary)]">Search voice profiles</label>
          <div className="relative mt-2">
            <AppIcon
              name="Search"
              size={16}
              className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-[var(--ove-text-muted)]"
            />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Filter by name or category"
              className="w-full rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] py-2 pl-9 pr-3 text-sm text-[var(--ove-text-primary)] placeholder:text-[var(--ove-text-muted)] focus:border-[var(--ove-accent)] focus:outline-none"
            />
          </div>
        </div>
      </div>

      {filtered.length === 0 ? (
        <EmptyState
          icon="Users"
          title="No voice profiles found"
          description="Create a voice profile above or adjust your search filter."
        />
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {filtered.map((voice) => (
            <div
              key={voice.id}
              className="flex flex-col justify-between rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface)] p-5"
            >
              <div>
                <div className="flex items-start justify-between gap-2">
                  <h3 className="text-sm font-medium text-[var(--ove-text-primary)]">
                    {voice.name}
                  </h3>
                  <StatusBadge tone="neutral" label={voice.model_slug} />
                </div>
                <p className="mt-1 text-xs text-[var(--ove-text-secondary)]">
                  {voice.category ?? "Uncategorized"} · {voice.language}
                </p>
              </div>
              <div className="mt-4 flex items-center justify-between border-t border-[var(--ove-border)] pt-3">
                <span className="font-mono text-xs tabular-nums text-[var(--ove-text-muted)]">
                  {new Date(voice.created_at).toLocaleDateString()}
                </span>
                <button
                  type="button"
                  onClick={() => void deleteVoice(voice.id)}
                  className="inline-flex items-center gap-1 rounded-md px-2 py-1 text-xs text-rose-400 transition-colors hover:bg-rose-500/10"
                >
                  <AppIcon name="Trash2" size={14} />
                  Delete
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
