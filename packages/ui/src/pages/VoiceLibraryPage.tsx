import { OVEApiClient } from "@ove/api-client";
import { useState } from "react";

import { AppIcon } from "../components/AppIcon";
import { EmptyState } from "../components/EmptyState";
import { StatusBadge } from "../components/StatusBadge";
import { useStudioStore } from "../store/useStudioStore";

export function VoiceLibraryPage() {
  const { voices, deleteVoice, apiBaseUrl, setActiveRoute } = useStudioStore();
  const [search, setSearch] = useState("");
  const client = new OVEApiClient(apiBaseUrl);

  const filtered = voices.filter(
    (v) =>
      v.name.toLowerCase().includes(search.toLowerCase()) ||
      (v.category ?? "").toLowerCase().includes(search.toLowerCase()),
  );

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface)] p-5">
        <div className="relative min-w-[240px] flex-1">
          <AppIcon
            name="Search"
            size={16}
            className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-[var(--ove-text-muted)]"
          />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search voice profiles by name or category"
            className="w-full rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] py-2 pl-9 pr-3 text-sm text-[var(--ove-text-primary)] placeholder:text-[var(--ove-text-muted)] focus:border-[var(--ove-accent)] focus:outline-none"
          />
        </div>
        <button
          type="button"
          onClick={() => setActiveRoute("voice-cloning")}
          className="inline-flex items-center gap-1.5 rounded-lg bg-[var(--ove-accent)] px-4 py-2 text-xs font-medium text-white transition-colors hover:bg-[var(--ove-accent-hover)]"
        >
          <AppIcon name="Mic" size={15} />
          Clone New Voice
        </button>
      </div>

      {filtered.length === 0 ? (
        <EmptyState
          icon="Users"
          title="No voice profiles found"
          description="Create an authorized voice profile in Voice Cloning Studio or adjust your search filter."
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
                    <StatusBadge tone="neutral" label={voice.model_slug} />
                  </div>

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
            );
          })}
        </div>
      )}
    </div>
  );
}
