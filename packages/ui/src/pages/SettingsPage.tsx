import { OVEApiClient } from "@ove/api-client";
import type { CloudTestResult } from "@ove/shared-types";
import { useEffect, useMemo, useState } from "react";

import { AppIcon } from "../components/AppIcon";
import { ReelsSelect, ReelsToggle } from "../components/ReelsControls";
import { StatusBadge } from "../components/StatusBadge";
import { useToast } from "../components/ToastContext";
import { useStudioStore } from "../store/useStudioStore";

const DICT_PAGE_SIZE = 6;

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
  const { showToast } = useToast();

  const [urlInput, setUrlInput] = useState(apiBaseUrl);
  const [pattern, setPattern] = useState("");
  const [replacement, setReplacement] = useState("");
  const [ruleType, setRuleType] = useState("custom");
  const [dictSearch, setDictSearch] = useState("");
  const [dictPage, setDictPage] = useState(1);
  const [testPhrase, setTestPhrase] = useState("Tim JLA dan GCPD tiba pukul 08.30 WIB.");
  const [testResult, setTestResult] = useState<string | null>(null);

  const [localOnly, setLocalOnly] = useState(true);
  const [cloudEndpoint, setCloudEndpoint] = useState("");
  const [cloudToken, setCloudToken] = useState("");
  const [allowCloudUpload, setAllowCloudUpload] = useState(false);
  const [fallbackToLocal, setFallbackToLocal] = useState(true);
  const [cloudTest, setCloudTest] = useState<CloudTestResult | null>(null);
  const [backupInfo, setBackupInfo] = useState<{
    filename: string;
    path: string;
    size_bytes: number;
  } | null>(null);
  const [backingUp, setBackingUp] = useState(false);

  const client = useMemo(() => new OVEApiClient(apiBaseUrl), [apiBaseUrl]);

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
  }, [client]);

  const handleSaveEndpoint = async (e: React.FormEvent) => {
    e.preventDefault();
    setApiBaseUrl(urlInput.trim());
    await refreshAll();
    showToast("Koneksi backend diperbarui.", "success");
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
    showToast("Kebijakan privasi & infrastruktur disimpan.", "success");
  };

  const handleTestCloud = async () => {
    const res = await client.testCloudConnection();
    setCloudTest(res);
    showToast(res.reachable ? "Cloud endpoint terhubung." : "Cloud endpoint tidak terjangkau.", res.reachable ? "success" : "error");
  };

  const handleCreateBackup = async () => {
    setBackingUp(true);
    try {
      const res = await client.createWorkspaceBackup();
      setBackupInfo(res);
      showToast(`Backup ${res.filename} berhasil dibuat.`, "success");
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Gagal membuat backup", "error");
    } finally {
      setBackingUp(false);
    }
  };

  const handleAddRule = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!pattern.trim() || !replacement.trim()) return;
    await createPronunciationRule({
      pattern: pattern.trim(),
      replacement: replacement.trim(),
      rule_type: ruleType,
    });
    showToast(`Aturan "${pattern.trim()}" disimpan.`, "success");
    setPattern("");
    setReplacement("");
  };

  const handleDeleteRule = async (ruleId: string) => {
    await client.deletePronunciationRule(ruleId);
    await refreshAll();
    showToast("Aturan pelafalan dihapus.", "info");
  };

  const handleRunLiveDictTest = async () => {
    if (!testPhrase.trim()) return;
    try {
      const res = await client.normalizeIndonesianText(testPhrase.trim());
      setTestResult(res.normalized_text);
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Gagal menguji normalisasi", "error");
    }
  };

  const handleImportTechPack = async () => {
    try {
      const res = await client.importPronunciationRules([
        { pattern: "LLM", replacement: "el el em", rule_type: "acronym", language: "id-ID" },
        { pattern: "GPU", replacement: "ji pi yu", rule_type: "acronym", language: "id-ID" },
        { pattern: "CPU", replacement: "si pi yu", rule_type: "acronym", language: "id-ID" },
        { pattern: "VRAM", replacement: "vi ram", rule_type: "acronym", language: "id-ID" },
        { pattern: "UI", replacement: "yu ai", rule_type: "acronym", language: "id-ID" },
        { pattern: "UX", replacement: "yu eks", rule_type: "acronym", language: "id-ID" },
        { pattern: "CLI", replacement: "si el ai", rule_type: "acronym", language: "id-ID" },
        { pattern: "SDK", replacement: "es de ka", rule_type: "acronym", language: "id-ID" },
        { pattern: "JSON", replacement: "jei son", rule_type: "acronym", language: "id-ID" },
        { pattern: "SQLite", replacement: "es kyu lait", rule_type: "custom", language: "id-ID" },
      ]);
      await refreshAll();
      showToast(
        `Paket Kamus Tech/IT diimpor (${res.imported} baru, ${res.updated} diperbarui).`,
        "success",
      );
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Gagal mengimpor paket kamus", "error");
    }
  };

  const filteredRules = useMemo(() => {
    const q = dictSearch.trim().toLowerCase();
    if (!q) return pronunciationRules;
    return pronunciationRules.filter(
      (r) =>
        r.pattern.toLowerCase().includes(q) ||
        r.replacement.toLowerCase().includes(q) ||
        r.rule_type.toLowerCase().includes(q),
    );
  }, [pronunciationRules, dictSearch]);

  const totalPages = Math.max(1, Math.ceil(filteredRules.length / DICT_PAGE_SIZE));
  const safePage = Math.min(dictPage, totalPages);
  const pagedRules = filteredRules.slice(
    (safePage - 1) * DICT_PAGE_SIZE,
    safePage * DICT_PAGE_SIZE,
  );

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
              className="flex-1 rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-2 font-mono text-xs text-[var(--ove-text-primary)] focus:border-[var(--ove-accent)] focus:outline-none"
            />
            <button
              type="submit"
              className="rounded-xl bg-[var(--ove-accent)] px-4 py-2 text-xs font-medium text-white transition-colors hover:bg-[var(--ove-accent-hover)]"
            >
              Connect
            </button>
          </div>
        </form>

        <div className="flex flex-col justify-between rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface)] p-5">
          <div className="flex items-start justify-between">
            <div>
              <h2 className="text-sm font-medium text-[var(--ove-text-primary)]">
                Appearance, Privacy &amp; Backup
              </h2>
              <p className="mt-1 text-xs text-[var(--ove-text-secondary)]">
                Switch themes or archive local SQLite database &amp; voice profiles.
              </p>
            </div>
            <StatusBadge
              tone={systemStatus?.local_only ? "success" : "warning"}
              label={systemStatus?.local_only ? "Local-Only Mode" : "Hybrid Mode"}
            />
          </div>
          <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-[var(--ove-border)] pt-3">
            <span className="text-xs text-[var(--ove-text-secondary)]">
              Theme: {theme === "dark" ? "Dark Studio" : "Light Editorial"}
            </span>
            <div className="flex items-center gap-2">
              <button
                type="button"
                disabled={backingUp}
                onClick={() => void handleCreateBackup()}
                className="inline-flex items-center gap-1.5 rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-1.5 text-xs font-medium text-[var(--ove-text-primary)] hover:border-[var(--ove-accent)] disabled:opacity-50"
              >
                <AppIcon name="Download" size={14} />
                {backingUp ? "Archiving..." : "Create ZIP Backup"}
              </button>
              <button
                type="button"
                onClick={toggleTheme}
                className="inline-flex items-center gap-1.5 rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-1.5 text-xs font-medium text-[var(--ove-text-primary)] transition-colors hover:border-[var(--ove-accent)]"
              >
                <AppIcon name={theme === "dark" ? "Sun" : "Moon"} size={14} />
                Switch to {theme === "dark" ? "Light" : "Dark"}
              </button>
            </div>
          </div>
          {backupInfo ? (
            <div className="mt-3 rounded-xl border border-emerald-500/30 bg-emerald-500/10 px-3 py-2 font-mono text-[11px] text-emerald-300">
              Saved {backupInfo.filename} ({(backupInfo.size_bytes / 1024).toFixed(1)} KB) at{" "}
              {backupInfo.path}
            </div>
          ) : null}
        </div>
      </div>

      <form
        onSubmit={handleSaveHybrid}
        className="space-y-4 rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface)] p-5"
      >
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-sm font-medium text-[var(--ove-text-primary)]">
              Hybrid Local &amp; Optional Cloud GPU Infrastructure
            </h2>
            <p className="mt-1 text-xs text-[var(--ove-text-secondary)]">
              Local inference requires no cloud account or API key. Private recordings are never
              uploaded without explicit opt-in.
            </p>
          </div>
          <button
            type="button"
            onClick={() => void handleTestCloud()}
            className="rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-1.5 text-xs font-medium text-[var(--ove-text-primary)] hover:border-[var(--ove-accent)]"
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
            className="rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-2 font-mono text-xs text-[var(--ove-text-primary)] disabled:opacity-50"
          />
          <input
            type="password"
            value={cloudToken}
            onChange={(e) => setCloudToken(e.target.value)}
            placeholder="Optional Bearer Token"
            disabled={localOnly}
            className="rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-2 font-mono text-xs text-[var(--ove-text-primary)] disabled:opacity-50"
          />
        </div>

        <div className="grid gap-3 rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] p-4 sm:grid-cols-3">
          <ReelsToggle
            checked={localOnly}
            onChange={setLocalOnly}
            label="Enforce Local-Only Privacy Mode"
          />
          <ReelsToggle
            checked={allowCloudUpload}
            disabled={localOnly}
            onChange={setAllowCloudUpload}
            label="Allow Cloud Audio Upload"
          />
          <ReelsToggle
            checked={fallbackToLocal}
            onChange={setFallbackToLocal}
            label="Fallback to Local Model"
          />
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
            className="rounded-xl bg-[var(--ove-accent)] px-4 py-2 text-xs font-medium text-white hover:bg-[var(--ove-accent-hover)]"
          >
            Save Infrastructure Policy
          </button>
        </div>
      </form>

      <div className="space-y-4 rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface)] p-5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-sm font-medium text-[var(--ove-text-primary)]">
            Indonesian Pronunciation Dictionary (Persistent)
          </h2>
          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => void handleImportTechPack()}
              className="rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-1.5 text-xs font-medium text-[var(--ove-accent)] hover:border-[var(--ove-accent)]"
            >
              Import Tech/IT Pack
            </button>
            <button
              type="button"
              disabled={pronunciationRules.length === 0}
              onClick={() => {
                const blob = new Blob([JSON.stringify(pronunciationRules, null, 2)], {
                  type: "application/json",
                });
                const url = URL.createObjectURL(blob);
                const a = document.createElement("a");
                a.href = url;
                a.download = `ove-pronunciation-dictionary-${new Date().toISOString().slice(0, 10)}.json`;
                a.click();
                URL.revokeObjectURL(url);
                showToast("Kamus pelafalan diekspor ke JSON.", "success");
              }}
              className="rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-1.5 text-xs font-medium text-[var(--ove-text-primary)] hover:border-[var(--ove-accent)] disabled:opacity-40"
            >
              Export JSON
            </button>
            <label className="cursor-pointer rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-1.5 text-xs font-medium text-[var(--ove-text-primary)] hover:border-[var(--ove-accent)]">
              Import JSON
              <input
                type="file"
                accept=".json,application/json"
                className="hidden"
                onChange={async (e) => {
                  const file = e.target.files?.[0];
                  if (!file) return;
                  try {
                    const parsed = JSON.parse(await file.text()) as Array<{
                      pattern: string;
                      replacement: string;
                      rule_type?: string;
                      language?: string;
                      is_enabled?: boolean;
                      notes?: string;
                    }>;
                    const res = await client.importPronunciationRules(parsed);
                    await refreshAll();
                    showToast(
                      `Kamus JSON diimpor (${res.imported} baru, ${res.updated} diperbarui).`,
                      "success",
                    );
                  } catch (err) {
                    showToast(
                      err instanceof Error ? err.message : "Format JSON kamus tidak valid",
                      "error",
                    );
                  } finally {
                    e.target.value = "";
                  }
                }}
              />
            </label>
            <input
              type="text"
              value={dictSearch}
              onChange={(e) => {
                setDictSearch(e.target.value);
                setDictPage(1);
              }}
              placeholder="Cari aturan..."
              className="w-56 rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-1.5 text-xs text-[var(--ove-text-primary)]"
            />
          </div>
        </div>

        <form onSubmit={handleAddRule} className="grid gap-2 sm:grid-cols-4">
          <input
            type="text"
            value={pattern}
            onChange={(e) => setPattern(e.target.value)}
            placeholder="Pattern (e.g. GOTHAM)"
            className="rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-2 text-sm text-[var(--ove-text-primary)] focus:border-[var(--ove-accent)] focus:outline-none"
            required
          />
          <input
            type="text"
            value={replacement}
            onChange={(e) => setReplacement(e.target.value)}
            placeholder="Pronunciation (e.g. go tham)"
            className="rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-2 text-sm text-[var(--ove-text-primary)] focus:border-[var(--ove-accent)] focus:outline-none"
            required
          />
          <ReelsSelect
            ariaLabel="Rule Type"
            value={ruleType}
            onChange={setRuleType}
            options={[
              { value: "custom", label: "Custom" },
              { value: "acronym", label: "Acronym (case-sensitive)" },
              { value: "abbreviation", label: "Abbreviation" },
              { value: "foreign", label: "Foreign Name / Term" },
            ]}
          />
          <button
            type="submit"
            className="inline-flex items-center justify-center gap-1.5 rounded-xl bg-[var(--ove-accent)] px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-[var(--ove-accent-hover)]"
          >
            <AppIcon name="Plus" size={16} />
            Save Rule
          </button>
        </form>

        <div className="rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] p-3">
          <div className="flex flex-wrap items-center gap-2">
            <input
              type="text"
              value={testPhrase}
              onChange={(e) => setTestPhrase(e.target.value)}
              placeholder="Uji kalimat dengan kamus pelafalan..."
              className="min-w-[240px] flex-1 rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface)] px-3 py-1.5 text-xs text-[var(--ove-text-primary)]"
            />
            <button
              type="button"
              onClick={() => void handleRunLiveDictTest()}
              className="rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface)] px-3 py-1.5 text-xs font-medium text-[var(--ove-accent)] hover:border-[var(--ove-accent)]"
            >
              Test Dictionary
            </button>
          </div>
          {testResult ? (
            <div className="mt-2 text-xs text-[var(--ove-text-secondary)]">
              Hasil: <span className="text-[var(--ove-text-primary)]">{testResult}</span>
            </div>
          ) : null}
        </div>

        {pagedRules.length > 0 ? (
          <>
            <div className="overflow-x-auto">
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
                  {pagedRules.map((rule) => (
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
            {totalPages > 1 ? (
              <div className="flex items-center justify-between pt-2 text-xs text-[var(--ove-text-muted)]">
                <span className="font-mono tabular-nums">
                  Page {safePage} / {totalPages} ({filteredRules.length} rules)
                </span>
                <div className="flex gap-2">
                  <button
                    type="button"
                    disabled={safePage <= 1}
                    onClick={() => setDictPage((p) => Math.max(1, p - 1))}
                    className="rounded-lg border border-[var(--ove-border)] px-2.5 py-1 disabled:opacity-40"
                  >
                    Previous
                  </button>
                  <button
                    type="button"
                    disabled={safePage >= totalPages}
                    onClick={() => setDictPage((p) => Math.min(totalPages, p + 1))}
                    className="rounded-lg border border-[var(--ove-border)] px-2.5 py-1 disabled:opacity-40"
                  >
                    Next
                  </button>
                </div>
              </div>
            ) : null}
          </>
        ) : (
          <p className="text-xs text-[var(--ove-text-muted)]">
            No custom pronunciation rules match your filter.
          </p>
        )}
      </div>
    </div>
  );
}
