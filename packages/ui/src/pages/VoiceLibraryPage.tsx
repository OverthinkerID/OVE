import { OVEApiClient } from "@ove/api-client";
import type { VoiceProfile } from "@ove/shared-types";
import { useState } from "react";

import { AppIcon } from "../components/AppIcon";
import { EmptyState } from "../components/EmptyState";
import { StatusBadge } from "../components/StatusBadge";
import { useStudioStore } from "../store/useStudioStore";

export function VoiceLibraryPage() {
  const { voices, updateVoice, deleteVoice, apiBaseUrl, setActiveRoute } = useStudioStore();
  const [search, setSearch] = useState("");
  const [languageFilter, setLanguageFilter] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("");
  const [editing, setEditing] = useState<VoiceProfile | null>(null);
  const [editName, setEditName] = useState("");
  const [editCategory, setEditCategory] = useState("");
  const [editLanguage, setEditLanguage] = useState("id-ID");
  const [editDescription, setEditDescription] = useState("");
  const [editTranscript, setEditTranscript] = useState("");

  const client = new OVEApiClient(apiBaseUrl);

  const categories = Array.from(
    new Set(voices.map((v) => v.category).filter((c): c is string => Boolean(c))),
  ).sort();

  const filtered = voices.filter((v) => {
    const matchesSearch =
      !search.trim() ||
      v.name.toLowerCase().includes(search.toLowerCase()) ||
      (v.description ?? "").toLowerCase().includes(search.toLowerCase()) ||
      (v.category ?? "").toLowerCase().includes(search.toLowerCase());
    const matchesLang = !languageFilter || v.language === languageFilter;
    const matchesCategory = !categoryFilter || v.category === categoryFilter;
    return matchesSearch && matchesLang && matchesCategory;
  });

  const startEdit = (voice: VoiceProfile) => {
    setEditing(voice);
    setEditName(voice.name);
    setEditCategory(voice.category ?? "");
    setEditLanguage(voice.language);
    setEditDescription(voice.description ?? "");
    setEditTranscript(voice.references?.[0]?.transcript ?? "");
  };

  const handleSaveEdit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editing || !editName.trim()) return;
    await updateVoice(editing.id, {
      name: editName.trim(),
      category: editCategory.trim() || undefined,
      language: editLanguage,
      description: editDescription.trim(),
      transcript: editTranscript.trim(),
    });
    setEditing(null);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface)] p-5">
        <div className="relative min-w-[220px] flex-1">
          <AppIcon
            name="Search"
            size={16}
            className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-[var(--ove-text-muted)]"
          />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search voice profiles by name, description, or category"
            className="w-full rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] py-2 pl-9 pr-3 text-sm text-[var(--ove-text-primary)] placeholder:text-[var(--ove-text-muted)] focus:border-[var(--ove-accent)] focus:outline-none"
          />
        </div>

        <select
          value={languageFilter}
          onChange={(e) => setLanguageFilter(e.target.value)}
          className="rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-2 text-xs text-[var(--ove-text-primary)]"
        >
          <option value="">All Languages</option>
          <option value="id-ID">Indonesian (id-ID)</option>
          <option value="en-US">English (en-US)</option>
          <option value="zh-CN">Chinese (zh-CN)</option>
        </select>

        <select
          value={categoryFilter}
          onChange={(e) => setCategoryFilter(e.target.value)}
          className="rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-2 text-xs text-[var(--ove-text-primary)]"
        >
          <option value="">All Categories</option>
          {categories.map((cat) => (
            <option key={cat} value={cat}>
              {cat}
            </option>
          ))}
        </select>

        <button
          type="button"
          onClick={() => setActiveRoute("voice-cloning")}
          className="inline-flex items-center gap-1.5 rounded-lg bg-[var(--ove-accent)] px-4 py-2 text-xs font-medium text-white transition-colors hover:bg-[var(--ove-accent-hover)]"
        >
          <AppIcon name="Mic" size={15} />
          Clone New Voice
        </button>
      </div>

      {editing ? (
        <form
          onSubmit={handleSaveEdit}
          className="space-y-3 rounded-xl border border-[var(--ove-accent)]/40 bg-[var(--ove-surface)] p-5"
        >
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-medium text-[var(--ove-text-primary)]">
              Edit Voice Profile: {editing.name}
            </h2>
            <button
              type="button"
              onClick={() => setEditing(null)}
              className="text-xs text-[var(--ove-text-muted)] hover:text-[var(--ove-text-primary)]"
            >
              Cancel
            </button>
          </div>
          <div className="grid gap-3 sm:grid-cols-3">
            <input
              type="text"
              value={editName}
              onChange={(e) => setEditName(e.target.value)}
              placeholder="Profile name"
              className="rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-2 text-sm text-[var(--ove-text-primary)]"
              required
            />
            <input
              type="text"
              value={editCategory}
              onChange={(e) => setEditCategory(e.target.value)}
              placeholder="Category"
              className="rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-2 text-sm text-[var(--ove-text-primary)]"
            />
            <select
              value={editLanguage}
              onChange={(e) => setEditLanguage(e.target.value)}
              className="rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-2 text-sm text-[var(--ove-text-primary)]"
            >
              <option value="id-ID">id-ID</option>
              <option value="en-US">en-US</option>
              <option value="zh-CN">zh-CN</option>
            </select>
          </div>
          <input
            type="text"
            value={editDescription}
            onChange={(e) => setEditDescription(e.target.value)}
            placeholder="Description"
            className="w-full rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-2 text-sm text-[var(--ove-text-primary)]"
          />
          <textarea
            rows={2}
            value={editTranscript}
            onChange={(e) => setEditTranscript(e.target.value)}
            placeholder="Reference transcript"
            className="w-full rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] p-3 text-sm text-[var(--ove-text-primary)]"
          />
          <div className="flex justify-end">
            <button
              type="submit"
              className="rounded-lg bg-[var(--ove-accent)] px-4 py-2 text-xs font-medium text-white hover:bg-[var(--ove-accent-hover)]"
            >
              Save Changes
            </button>
          </div>
        </form>
      ) : null}

      {filtered.length === 0 ? (
        <EmptyState
          icon="Users"
          title="No voice profiles found"
          description="Create an authorized voice profile in Voice Cloning Studio or adjust your search and language filters."
          actionLabel="Open Voice Cloning Studio"
          onAction={() => setActiveRoute("voice-cloning")}
        />
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {filtered.map((voice) => {
            const primaryRef = voice.references?.[0];
            return (
              <div
                key={voice.id}
                className="flex flex-col justify-between rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface)] p-5"
              >
                <div className="space-y-3">
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <h3 className="text-sm font-medium text-[var(--ove-text-primary)]">
                        {voice.name}
                      </h3>
                      <p className="mt-0.5 text-xs text-[var(--ove-text-secondary)]">
                        {voice.category ?? "Uncategorized"} · {voice.language}
                      </p>
                    </div>
                    <StatusBadge
                      tone={voice.is_model_compatible ? "neutral" : "error"}
                      label={
                        voice.is_model_compatible
                          ? voice.model_slug
                          : `${voice.model_slug} (incompatible)`
                      }
                    />
                  </div>

                  {voice.description ? (
                    <p className="text-xs text-[var(--ove-text-secondary)]">{voice.description}</p>
                  ) : null}

                  {voice.compatibility_notes.length > 0 ? (
                    <div
                      className={`rounded-lg border p-2 text-[11px] ${
                        voice.is_model_compatible
                          ? "border-amber-500/25 bg-amber-500/10 text-amber-300"
                          : "border-rose-500/25 bg-rose-500/10 text-rose-300"
                      }`}
                    >
                      {voice.compatibility_notes[0]}
                    </div>
                  ) : null}

                  {voice.consent ? (
                    <div className="flex items-center gap-1.5 text-xs text-emerald-400">
                      <AppIcon name="ShieldCheck" size={14} />
                      <span>
                        {voice.consent.consent_status} ({voice.consent.speaker_name})
                      </span>
                    </div>
                  ) : null}

                  {primaryRef ? (
                    <div className="space-y-2 rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] p-3">
                      <div className="flex items-center justify-between text-[11px] text-[var(--ove-text-muted)]">
                        <span>Reference ({primaryRef.duration_seconds}s)</span>
                        <span className="font-mono">{primaryRef.sample_rate} Hz</span>
                      </div>
                      <audio
                        controls
                        src={client.getVoiceReferenceUrl(voice.id)}
                        className="h-8 w-full"
                      />
                    </div>
                  ) : null}

                  {voice.latest_preview_audio_id ? (
                    <div className="space-y-2 rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] p-3">
                      <div className="text-[11px] text-[var(--ove-text-muted)]">
                        Latest Cloned Preview
                      </div>
                      <audio
                        controls
                        src={client.getAudioFileUrl(voice.latest_preview_audio_id)}
                        className="h-8 w-full"
                      />
                    </div>
                  ) : null}
                </div>

                <div className="mt-4 flex items-center justify-between border-t border-[var(--ove-border)] pt-3">
                  <span className="font-mono text-xs tabular-nums text-[var(--ove-text-muted)]">
                    {new Date(voice.created_at).toLocaleDateString()}
                  </span>
                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      onClick={() => startEdit(voice)}
                      className="rounded-md px-2 py-1 text-xs text-[var(--ove-text-secondary)] transition-colors hover:bg-[var(--ove-surface-alt)] hover:text-[var(--ove-text-primary)]"
                    >
                      Edit
                    </button>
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
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
