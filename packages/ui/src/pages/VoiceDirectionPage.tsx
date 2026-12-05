import { OVEApiClient } from "@ove/api-client";
import type { DirectionPlan, DirectionSettings, VoicePreset } from "@ove/shared-types";
import { useEffect, useMemo, useState } from "react";

import { AppIcon } from "../components/AppIcon";
import { ReelsSelect, ReelsSlider } from "../components/ReelsControls";
import { StatusBadge } from "../components/StatusBadge";
import { useToast } from "../components/ToastContext";
import { useStudioStore } from "../store/useStudioStore";

const STYLES = [
  "documentary",
  "storytelling",
  "cinematic",
  "news",
  "conversational",
  "calm",
  "serious",
  "mysterious",
  "excited",
  "sad",
  "dramatic",
  "whispering",
];

const INDONESIAN_CURATED_PRESETS: Array<{ label: string; settings: DirectionSettings }> = [
  {
    label: "Podcast Santai",
    settings: { style: "conversational", pace: 1.0, intensity: 0.45, pause_ms: 250, emphasis: "moderate", paragraph_direction: "warm conversational tone" },
  },
  {
    label: "Dokumenter Investigasi",
    settings: { style: "documentary", pace: 0.95, intensity: 0.6, pause_ms: 400, emphasis: "strong", paragraph_direction: "calm analytical pacing" },
  },
  {
    label: "Audiobook",
    settings: { style: "storytelling", pace: 0.9, intensity: 0.55, pause_ms: 450, emphasis: "moderate", paragraph_direction: "clear narrative flow" },
  },
  {
    label: "Iklan Komersial",
    settings: { style: "excited", pace: 1.1, intensity: 0.8, pause_ms: 150, emphasis: "strong", paragraph_direction: "energetic punchy delivery" },
  },
];

export function VoiceDirectionPage() {
  const { engines, apiBaseUrl } = useStudioStore();
  const { showToast } = useToast();
  const [modelSlug, setModelSlug] = useState("voxcpm-2");
  const [settings, setSettings] = useState<DirectionSettings>({
    style: "documentary",
    pace: 1.0,
    intensity: 0.5,
    pause_ms: 300,
    emphasis: "moderate",
    paragraph_direction: "",
  });
  const [plan, setPlan] = useState<DirectionPlan | null>(null);
  const [presets, setPresets] = useState<VoicePreset[]>([]);
  const [presetName, setPresetName] = useState("");
  const [error, setError] = useState<string | null>(null);

  const client = useMemo(() => new OVEApiClient(apiBaseUrl), [apiBaseUrl]);

  useEffect(() => {
    const loadPresets = async () => {
      try {
        const list = await client.listPresets();
        setPresets(list);
      } catch {
        // ignore offline in unit tests
      }
    };
    void loadPresets();
  }, [client]);

  useEffect(() => {
    const validate = async () => {
      try {
        const result = await client.validateDirection(modelSlug, settings);
        setPlan(result);
      } catch {
        setPlan(null);
      }
    };
    void validate();
  }, [modelSlug, settings, client]);

  const handleSavePreset = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!presetName.trim()) return;
    setError(null);
    try {
      const created = await client.createPreset({
        name: presetName.trim(),
        style: settings.style,
        parameters: settings,
      });
      setPresets((prev) => [...prev, created]);
      setPresetName("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save preset");
    }
  };

  const handleDeletePreset = async (presetId: string) => {
    await client.deletePreset(presetId);
    setPresets((prev) => prev.filter((p) => p.id !== presetId));
  };

  const applyPreset = (preset: VoicePreset) => {
    const params = preset.parameters as Partial<DirectionSettings>;
    setSettings({
      style: preset.style,
      pace: params.pace ?? 1.0,
      intensity: params.intensity ?? 0.5,
      pause_ms: params.pause_ms ?? 250,
      emphasis: params.emphasis ?? "moderate",
      paragraph_direction: params.paragraph_direction ?? "",
    });
  };

  return (
    <div className="space-y-6">
      <div className="grid gap-4 lg:grid-cols-3">
        <div className="space-y-4 rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface)] p-5 lg:col-span-2">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-sm font-medium text-[var(--ove-text-primary)]">
              Expression &amp; Delivery Controls
            </h2>
            <div className="flex flex-wrap items-center gap-1.5">
              {INDONESIAN_CURATED_PRESETS.map((item) => (
                <button
                  key={item.label}
                  type="button"
                  onClick={() => {
                    setSettings(item.settings);
                    showToast(`Preset "${item.label}" diterapkan.`, "info");
                  }}
                  className="rounded-full border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-2.5 py-1 text-[11px] text-[var(--ove-text-secondary)] hover:border-[var(--ove-accent)] hover:text-[var(--ove-accent)]"
                >
                  {item.label}
                </button>
              ))}
              <button
                type="button"
                onClick={() => {
                  setSettings({
                    style: "documentary",
                    pace: 1.0,
                    intensity: 0.5,
                    pause_ms: 300,
                    emphasis: "moderate",
                    paragraph_direction: "",
                  });
                  showToast("Pengaturan arah suara dikembalikan ke default.", "info");
                }}
                className="rounded-full border border-[var(--ove-border)] px-2.5 py-1 text-[11px] text-[var(--ove-text-muted)] hover:border-[var(--ove-accent)] hover:text-[var(--ove-text-primary)]"
              >
                Reset
              </button>
            </div>
            <ReelsSelect
              ariaLabel="Target Engine"
              value={modelSlug}
              onChange={setModelSlug}
              className="min-w-[180px]"
              options={
                engines.length > 0
                  ? engines.map((e) => ({ value: e.slug, label: e.name }))
                  : [{ value: "voxcpm-2", label: "VoxCPM 2" }]
              }
            />
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="mb-1.5 block text-xs text-[var(--ove-text-secondary)]">
                Delivery Style
              </label>
              <ReelsSelect
                ariaLabel="Delivery Style"
                value={settings.style}
                onChange={(style) => setSettings({ ...settings, style })}
                options={STYLES.map((s) => ({
                  value: s,
                  label: s.charAt(0).toUpperCase() + s.slice(1),
                }))}
              />
            </div>

            <div>
              <label className="mb-1.5 block text-xs text-[var(--ove-text-secondary)]">
                Sentence Emphasis
              </label>
              <ReelsSelect
                ariaLabel="Sentence Emphasis"
                value={settings.emphasis}
                onChange={(emphasis) => setSettings({ ...settings, emphasis })}
                options={[
                  { value: "none", label: "None" },
                  { value: "moderate", label: "Moderate" },
                  { value: "strong", label: "Strong" },
                ]}
              />
            </div>

            <ReelsSlider
              label="Speaking Pace (DSP)"
              value={Number(settings.pace.toFixed(2))}
              min={0.75}
              max={1.35}
              step={0.05}
              unit="x"
              onChange={(pace) => setSettings({ ...settings, pace })}
            />

            <ReelsSlider
              label="Expression Intensity"
              value={Math.round(settings.intensity * 100)}
              min={0}
              max={100}
              step={5}
              unit="%"
              onChange={(pct) => setSettings({ ...settings, intensity: pct / 100 })}
            />

            <ReelsSlider
              label="Trailing Pause Duration"
              value={settings.pause_ms}
              min={0}
              max={2000}
              step={50}
              unit=" ms"
              onChange={(pause_ms) => setSettings({ ...settings, pause_ms })}
            />

            <div>
              <label className="text-xs text-[var(--ove-text-secondary)]">
                Paragraph Direction
              </label>
              <input
                type="text"
                value={settings.paragraph_direction ?? ""}
                onChange={(e) =>
                  setSettings({ ...settings, paragraph_direction: e.target.value })
                }
                placeholder="e.g. slow down on final sentence"
                className="mt-1.5 w-full rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-2 text-xs text-[var(--ove-text-primary)] focus:border-[var(--ove-accent)] focus:outline-none"
              />
            </div>
          </div>
        </div>

        <div className="space-y-4 rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface)] p-5">
          <h2 className="text-sm font-medium text-[var(--ove-text-primary)]">
            Adapter Capability Audit
          </h2>
          {plan ? (
            <div className="space-y-3 text-xs">
              <div>
                <p className="text-[var(--ove-text-muted)]">Native Model Controls</p>
                <div className="mt-1 flex flex-wrap gap-1.5">
                  {plan.native_applied.length > 0 ? (
                    plan.native_applied.map((item) => (
                      <StatusBadge key={item} tone="success" label={item} />
                    ))
                  ) : (
                    <span className="text-[var(--ove-text-muted)]">None</span>
                  )}
                </div>
              </div>

              <div>
                <p className="text-[var(--ove-text-muted)]">Post-Processing DSP</p>
                <div className="mt-1 flex flex-wrap gap-1.5">
                  {plan.post_processing_applied.length > 0 ? (
                    plan.post_processing_applied.map((item) => (
                      <StatusBadge key={item} tone="neutral" label={item} />
                    ))
                  ) : (
                    <span className="text-[var(--ove-text-muted)]">None</span>
                  )}
                </div>
              </div>

              {plan.unsupported_controls.length > 0 ? (
                <div className="rounded-lg border border-rose-500/30 bg-rose-500/10 p-2.5 text-rose-300">
                  {plan.unsupported_controls.map((msg) => (
                    <div key={msg}>{msg}</div>
                  ))}
                </div>
              ) : null}
            </div>
          ) : (
            <p className="text-xs text-[var(--ove-text-muted)]">
              Connect to backend to inspect adapter capability mapping.
            </p>
          )}
        </div>
      </div>

      <div className="rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface)] p-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-sm font-medium text-[var(--ove-text-primary)]">
            Saved Direction Presets
          </h2>
          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              disabled={presets.length === 0}
              onClick={() => {
                const blob = new Blob([JSON.stringify(presets, null, 2)], {
                  type: "application/json",
                });
                const url = URL.createObjectURL(blob);
                const a = document.createElement("a");
                a.href = url;
                a.download = `ove-direction-presets-${new Date().toISOString().slice(0, 10)}.json`;
                a.click();
                URL.revokeObjectURL(url);
                showToast("Preset arah suara diekspor ke JSON.", "success");
              }}
              className="rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-1.5 text-xs font-medium text-[var(--ove-text-primary)] hover:border-[var(--ove-accent)] disabled:opacity-40"
            >
              Export JSON
            </button>
            <form onSubmit={handleSavePreset} className="flex gap-2">
              <input
                type="text"
                value={presetName}
                onChange={(e) => setPresetName(e.target.value)}
                placeholder="New preset name"
                className="rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-1.5 text-xs text-[var(--ove-text-primary)] focus:border-[var(--ove-accent)] focus:outline-none"
                required
              />
              <button
                type="submit"
                className="inline-flex items-center gap-1 rounded-xl bg-[var(--ove-accent)] px-3 py-1.5 text-xs font-medium text-white hover:bg-[var(--ove-accent-hover)]"
              >
                <AppIcon name="Plus" size={14} />
                Save Preset
              </button>
            </form>
          </div>
        </div>

        {error ? <p className="mt-2 text-xs text-rose-400">{error}</p> : null}

        <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {presets.map((preset) => (
            <div
              key={preset.id}
              className="flex items-center justify-between rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] p-3"
            >
              <div>
                <div className="text-xs font-medium text-[var(--ove-text-primary)]">
                  {preset.name}
                </div>
                <div className="mt-0.5 text-[11px] capitalize text-[var(--ove-text-muted)]">
                  {preset.style} · {preset.is_system ? "System" : "Custom"}
                </div>
              </div>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => applyPreset(preset)}
                  className="rounded-md border border-[var(--ove-border)] px-2.5 py-1 text-[11px] text-[var(--ove-text-primary)] hover:border-[var(--ove-accent)]"
                >
                  Apply
                </button>
                {!preset.is_system ? (
                  <button
                    type="button"
                    onClick={() => void handleDeletePreset(preset.id)}
                    className="text-[11px] text-rose-400 hover:underline"
                  >
                    Delete
                  </button>
                ) : null}
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
