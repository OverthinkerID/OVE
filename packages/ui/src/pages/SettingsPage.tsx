import { OVEApiClient } from "@ove/api-client";
import type { CloudTestResult } from "@ove/shared-types";
import { useEffect, useState } from "react";

import { AppIcon } from "../components/AppIcon";
import { StatusBadge } from "../components/StatusBadge";
import { useStudioStore } from "../store/useStudioStore";

export function SettingsPage() {
  const {
    theme,
    toggleTheme,
    apiBaseUrl,
    setApiBaseUrl,
    refreshAll,
    systemStatus,
    pronunciationRules,
    createPronunciationRule,
  } = useStudioStore();

  const [urlInput, setUrlInput] = useState(apiBaseUrl);
  const [pattern, setPattern] = useState("");
  const [replacement, setReplacement] = useState("");
  const [ruleType, setRuleType] = useState("custom");

  const [localOnly, setLocalOnly] = useState(true);
  const [cloudEndpoint, setCloudEndpoint] = useState("");
  const [cloudToken, setCloudToken] = useState("");
  const [allowCloudUpload, setAllowCloudUpload] = useState(false);
  const [fallbackToLocal, setFallbackToLocal] = useState(true);
  const [cloudTest, setCloudTest] = useState<CloudTestResult | null>(null);

  const client = new OVEApiClient(apiBaseUrl);

  useEffect(() => {
    const loadHybrid = async () => {
      try {
        const cfg = await client.getHybridConfig();
        setLocalOnly(cfg.local_only);
        setCloudEndpoint(cfg.cloud_endpoint);
        setAllowCloudUpload(cfg.allow_cloud_upload);
        setFallbackToLocal(cfg.fallback_to_local);
      } catch {
        // ignore offline in unit tests
      }
    };
    void loadHybrid();
  }, [apiBaseUrl]);

  const handleSaveEndpoint = async (e: React.FormEvent) => {
    e.preventDefault();
    setApiBaseUrl(urlInput.trim());
    await refreshAll();
  };

  const handleSaveHybrid = async (e: React.FormEvent) => {
    e.preventDefault();
    const updated = await client.updateHybridConfig({
      local_only: localOnly,
      cloud_endpoint: cloudEndpoint.trim(),
      cloud_auth_token: cloudToken.trim() || undefined,
      allow_cloud_upload: allowCloudUpload,
      fallback_to_local: fallbackToLocal,
    });
    setLocalOnly(updated.local_only);
    await refreshAll();
  };

  const handleTestCloud = async () => {
    const res = await client.testCloudConnection();
    setCloudTest(res);
  };

  const handleAddRule = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!pattern.trim() || !replacement.trim()) return;
    await createPronunciationRule({
      pattern: pattern.trim(),
      replacement: replacement.trim(),
      rule_type: ruleType,
    });
    setPattern("");
    setReplacement("");
  };

  const handleDeleteRule = async (ruleId: string) => {
    await client.deletePronunciationRule(ruleId);
    await refreshAll();
  };

  return (
    <div className="space-y-6">
      <div className="grid gap-4 lg:grid-cols-2">
        <form
          onSubmit={handleSaveEndpoint}
          className="rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface)] p-5"
        >
          <h2 className="text-sm font-medium text-[var(--ove-text-primary)]">
            Local Backend Connection
          </h2>
          <p className="mt-1 text-xs text-[var(--ove-text-secondary)]">
            Configure the FastAPI endpoint used by both web and Tauri desktop clients.
          </p>
          <div className="mt-3 flex gap-2">
            <input
              type="url"
              value={urlInput}
              onChange={(e) => setUrlInput(e.target.value)}
              className="flex-1 rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-2 font-mono text-xs text-[var(--ove-text-primary)] focus:border-[var(--ove-accent)] focus:outline-none"
            />
            <button
              type="submit"
              className="rounded-lg bg-[var(--ove-accent)] px-4 py-2 text-xs font-medium text-white transition-colors hover:bg-[var(--ove-accent-hover)]"
            >
              Connect
            </button>
          </div>
        </form>

        <div className="flex flex-col justify-between rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface)] p-5">
          <div className="flex items-start justify-between">
            <div>
              <h2 className="text-sm font-medium text-[var(--ove-text-primary)]">
                Appearance & Privacy
              </h2>
              <p className="mt-1 text-xs text-[var(--ove-text-secondary)]">
                Switch between studio dark and editorial light themes.
              </p>
            </div>
            <StatusBadge
              tone={systemStatus?.local_only ? "success" : "warning"}
              label={systemStatus?.local_only ? "Local-Only Mode" : "Hybrid Mode"}
            />
          </div>
          <div className="mt-4 flex items-center justify-between border-t border-[var(--ove-border)] pt-3">
            <span className="text-xs text-[var(--ove-text-secondary)]">
              Current theme: {theme === "dark" ? "Dark Studio" : "Light Editorial"}
            </span>
            <button
              type="button"
              onClick={toggleTheme}
              className="inline-flex items-center gap-1.5 rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-1.5 text-xs font-medium text-[var(--ove-text-primary)] transition-colors hover:border-[var(--ove-accent)]"
            >
              <AppIcon name={theme === "dark" ? "Sun" : "Moon"} size={14} />
              Switch to {theme === "dark" ? "Light" : "Dark"}
            </button>
          </div>
        </div>
      </div>

      <form
        onSubmit={handleSaveHybrid}
        className="space-y-4 rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface)] p-5"
      >
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-sm font-medium text-[var(--ove-text-primary)]">
              Hybrid Local & Optional Cloud GPU Infrastructure
            </h2>
            <p className="mt-1 text-xs text-[var(--ove-text-secondary)]">
              Local inference requires no cloud account or API key. Private recordings are never
              uploaded without explicit opt-in.
            </p>
          </div>
          <button
            type="button"
            onClick={() => void handleTestCloud()}
            className="rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-1.5 text-xs font-medium text-[var(--ove-text-primary)] hover:border-[var(--ove-accent)]"
          >
            Test Cloud Connection
          </button>
        </div>

        <div className="grid gap-3 sm:grid-cols-2">
          <input
            type="url"
            value={cloudEndpoint}
            onChange={(e) => setCloudEndpoint(e.target.value)}
            placeholder="Optional Cloud GPU Endpoint URL"
            disabled={localOnly}
            className="rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-2 font-mono text-xs text-[var(--ove-text-primary)] disabled:opacity-50"
          />
          <input
            type="password"
            value={cloudToken}
            onChange={(e) => setCloudToken(e.target.value)}
            placeholder="Optional Bearer Token"
            disabled={localOnly}
            className="rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-2 font-mono text-xs text-[var(--ove-text-primary)] disabled:opacity-50"
          />
        </div>

        <div className="flex flex-wrap gap-4 text-xs text-[var(--ove-text-secondary)]">
          <label className="flex items-center gap-2">
            <input
              type="checkbox"
              checked={localOnly}
              onChange={(e) => setLocalOnly(e.target.checked)}
              className="h-4 w-4 accent-[var(--ove-accent)]"
            />
            Enforce Local-Only Privacy Mode
          </label>
          <label className="flex items-center gap-2">
            <input
              type="checkbox"
              checked={allowCloudUpload}
              disabled={localOnly}
              onChange={(e) => setAllowCloudUpload(e.target.checked)}
              className="h-4 w-4 accent-[var(--ove-accent)]"
            />
            Allow uploading reference audio to configured cloud
          </label>
          <label className="flex items-center gap-2">
            <input
              type="checkbox"
              checked={fallbackToLocal}
              onChange={(e) => setFallbackToLocal(e.target.checked)}
              className="h-4 w-4 accent-[var(--ove-accent)]"
            />
            Fallback to local model if cloud is unavailable
          </label>
        </div>

        {cloudTest ? (
          <div
            className={`rounded-lg border p-2.5 text-xs ${
              cloudTest.reachable
                ? "border-emerald-500/30 bg-emerald-500/10 text-emerald-300"
                : "border-amber-500/30 bg-amber-500/10 text-amber-300"
            }`}
          >
            {cloudTest.detail}
            {cloudTest.latency_ms !== null ? ` (${cloudTest.latency_ms} ms)` : ""}
          </div>
        ) : null}

        <div className="flex justify-end">
          <button
            type="submit"
            className="rounded-lg bg-[var(--ove-accent)] px-4 py-2 text-xs font-medium text-white hover:bg-[var(--ove-accent-hover)]"
          >
            Save Infrastructure Policy
          </button>
        </div>
      </form>

      <div className="rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface)] p-5">
        <h2 className="text-sm font-medium text-[var(--ove-text-primary)]">
          Indonesian Pronunciation Dictionary (Persistent)
        </h2>
        <form onSubmit={handleAddRule} className="mt-3 grid gap-2 sm:grid-cols-4">
          <input
            type="text"
            value={pattern}
            onChange={(e) => setPattern(e.target.value)}
            placeholder="Pattern (e.g. GOTHAM)"
            className="rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-2 text-sm text-[var(--ove-text-primary)] focus:border-[var(--ove-accent)] focus:outline-none"
            required
          />
          <input
            type="text"
            value={replacement}
            onChange={(e) => setReplacement(e.target.value)}
            placeholder="Pronunciation (e.g. te en i)"
            className="rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-2 text-sm text-[var(--ove-text-primary)] focus:border-[var(--ove-accent)] focus:outline-none"
            required
          />
          <select
            value={ruleType}
            onChange={(e) => setRuleType(e.target.value)}
            className="rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-2 text-xs text-[var(--ove-text-primary)]"
          >
            <option value="custom">Custom</option>
            <option value="acronym">Acronym (case-sensitive)</option>
            <option value="abbreviation">Abbreviation</option>
            <option value="foreign">Foreign Name / Term</option>
          </select>
          <button
            type="submit"
            className="inline-flex items-center justify-center gap-1.5 rounded-lg bg-[var(--ove-accent)] px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-[var(--ove-accent-hover)]"
          >
            <AppIcon name="Plus" size={16} />
            Save Rule
          </button>
        </form>

        {pronunciationRules.length > 0 ? (
          <div className="mt-4 overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-[var(--ove-border)] text-[var(--ove-text-muted)]">
                  <th className="py-2 pr-4 font-medium">Pattern</th>
                  <th className="py-2 pr-4 font-medium">Replacement</th>
                  <th className="py-2 pr-4 font-medium">Type</th>
                  <th className="py-2 pr-4 font-medium">Language</th>
                  <th className="py-2 text-right font-medium">Action</th>
                </tr>
              </thead>
              <tbody>
                {pronunciationRules.map((rule) => (
                  <tr key={rule.id} className="border-b border-[var(--ove-border)]/50">
                    <td className="py-2 pr-4 font-mono text-[var(--ove-text-primary)]">
                      {rule.pattern}
                    </td>
                    <td className="py-2 pr-4 text-[var(--ove-text-secondary)]">
                      {rule.replacement}
                    </td>
                    <td className="py-2 pr-4 text-[var(--ove-text-muted)]">{rule.rule_type}</td>
                    <td className="py-2 pr-4 font-mono text-[var(--ove-text-muted)]">
                      {rule.language}
                    </td>
                    <td className="py-2 text-right">
                      <button
                        type="button"
                        onClick={() => void handleDeleteRule(rule.id)}
                        className="text-rose-400 hover:underline"
                      >
                        Delete
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p className="mt-3 text-xs text-[var(--ove-text-muted)]">
            No custom pronunciation rules saved yet.
          </p>
        )}
      </div>
    </div>
  );
}
