import { OVEApiClient } from "@ove/api-client";
import type { DirectionPlan, DirectionSettings, VoicePreset } from "@ove/shared-types";
import { useEffect, useState } from "react";

import { AppIcon } from "../components/AppIcon";
import { StatusBadge } from "../components/StatusBadge";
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

export function VoiceDirectionPage() {
  const { engines, apiBaseUrl } = useStudioStore();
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

  const client = new OVEApiClient(apiBaseUrl);

  const loadPresets = async () => {
    try {
      const list = await client.listPresets();
      setPresets(list);
    } catch {
      // ignore offline in unit tests
    }
  };

  useEffect(() => {
    void loadPresets();
  }, [apiBaseUrl]);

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
  }, [modelSlug, settings, apiBaseUrl]);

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
              Expression & Delivery Controls
            </h2>
            <select
              value={modelSlug}
              onChange={(e) => setModelSlug(e.target.value)}
              className="rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-1.5 text-xs text-[var(--ove-text-primary)]"
            >
              {engines.map((e) => (
                <option key={e.slug} value={e.slug}>
                  {e.name}
                </option>
              ))}
            </select>
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="text-xs text-[var(--ove-text-secondary)]">Delivery Style</label>
              <select
                value={settings.style}
                onChange={(e) => setSettings({ ...settings, style: e.target.value })}
                className="mt-1.5 w-full rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-2 text-sm capitalize text-[var(--ove-text-primary)]"
              >
                {STYLES.map((s) => (
                  <option key={s} value={s}>
                    {s}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="text-xs text-[var(--ove-text-secondary)]">Sentence Emphasis</label>
              <select
                value={settings.emphasis}
                onChange={(e) => setSettings({ ...settings, emphasis: e.target.value })}
                className="mt-1.5 w-full rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-2 text-sm text-[var(--ove-text-primary)]"
              >
                <option value="none">None</option>
                <option value="moderate">Moderate</option>
                <option value="strong">Strong</option>
              </select>
            </div>

            <div>
              <div className="flex justify-between text-xs text-[var(--ove-text-secondary)]">
                <span>Speaking Pace (DSP)</span>
                <span className="font-mono tabular-nums">{settings.pace.toFixed(2)}x</span>
              </div>
              <input
                type="range"
                min={0.75}
                max={1.35}
                step={0.05}
                value={settings.pace}
                onChange={(e) => setSettings({ ...settings, pace: Number(e.target.value) })}
                className="mt-2 w-full accent-[var(--ove-accent)]"
              />
            </div>

            <div>
              <div className="flex justify-between text-xs text-[var(--ove-text-secondary)]">
                <span>Expression Intensity</span>
                <span className="font-mono tabular-nums">
                  {Math.round(settings.intensity * 100)}%
                </span>
              </div>
              <input
                type="range"
                min={0}
                max={1}
                step={0.05}
                value={settings.intensity}
                onChange={(e) => setSettings({ ...settings, intensity: Number(e.target.value) })}
                className="mt-2 w-full accent-[var(--ove-accent)]"
              />
            </div>

            <div>
              <div className="flex justify-between text-xs text-[var(--ove-text-secondary)]">
                <span>Trailing Pause Duration</span>
                <span className="font-mono tabular-nums">{settings.pause_ms} ms</span>
              </div>
              <input
                type="range"
                min={0}
                max={2000}
                step={50}
                value={settings.pause_ms}
                onChange={(e) => setSettings({ ...settings, pause_ms: Number(e.target.value) })}
                className="mt-2 w-full accent-[var(--ove-accent)]"
              />
            </div>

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
                className="mt-1.5 w-full rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-2 text-xs text-[var(--ove-text-primary)]"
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
          <form onSubmit={handleSavePreset} className="flex gap-2">
            <input
              type="text"
              value={presetName}
              onChange={(e) => setPresetName(e.target.value)}
              placeholder="New preset name"
              className="rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-1.5 text-xs text-[var(--ove-text-primary)]"
              required
            />
            <button
              type="submit"
              className="inline-flex items-center gap-1 rounded-lg bg-[var(--ove-accent)] px-3 py-1.5 text-xs font-medium text-white hover:bg-[var(--ove-accent-hover)]"
            >
              <AppIcon name="Plus" size={14} />
              Save Preset
            </button>
          </form>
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
