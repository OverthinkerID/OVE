import { OVEApiClient } from "@ove/api-client";
import { useEffect, useMemo, useState } from "react";

import { AppIcon } from "../components/AppIcon";
import { ReelsSelect } from "../components/ReelsControls";
import { StatusBadge } from "../components/StatusBadge";
import { useToast } from "../components/ToastContext";
import { useStudioStore } from "../store/useStudioStore";

const SAMPLE_SENTENCES: Array<{ label: string; text: string }> = [
  {
    label: "Homograf & Konteks",
    text: "Peserta apel pagi tidak tahu bahwa penjual tahu bulat itu membawa buah apel merah dengan mental baja.",
  },
  {
    label: "Angka, Versi & Singkatan",
    text: "Rilis OVE v0.3.0 tersedia untuk Yth. Prof. Wayne seharga Rp150.000,- pukul 08.00-10.00 WIB, dll.",
  },
  {
    label: "Bahasa Campuran & Nama",
    text: "Bruce Wayne di Gotham melakukan update software podcast dan backup database ke cloud.",
  },
];

const FALLBACK_PROFILES = [
  { id: "documentary", label: "Documentary" },
  { id: "cinematic_storytelling", label: "Cinematic Storytelling" },
  { id: "movie_recap", label: "Movie Recap" },
  { id: "news_journalism", label: "News & Journalism" },
  { id: "educational", label: "Educational" },
  { id: "casual_conversation", label: "Casual Conversation" },
  { id: "formal_presentation", label: "Formal Presentation" },
  { id: "historical_narration", label: "Historical Narration" },
  { id: "science_technology", label: "Science & Technology" },
];

type OlieInspectView = Awaited<ReturnType<OVEApiClient["inspectIndonesianText"]>> & {
  schema_version?: string;
  processing_version?: string;
  review_required?: boolean;
};

export function IndonesianNlpStudioPage() {
  const { apiBaseUrl, projects, engines, pronunciationRules, refreshAll } = useStudioStore();
  const { showToast } = useToast();

  const [text, setText] = useState(SAMPLE_SENTENCES[0].text);
  const [editableProcessed, setEditableProcessed] = useState("");
  const [languageCode, setLanguageCode] = useState("id-ID");
  const [profileId, setProfileId] = useState("documentary");
  const [regionalId, setRegionalId] = useState("id-ID-standard");
  const [modelSlug, setModelSlug] = useState("voxcpm-2");
  const [projectId, setProjectId] = useState("");
  const [profiles, setProfiles] = useState(FALLBACK_PROFILES);
  const [languages, setLanguages] = useState<
    Array<{ language_code: string; name: string; status: string }>
  >([
    { language_code: "id-ID", name: "Indonesian Language Pack", status: "active" },
    { language_code: "en-US", name: "English Language Pack", status: "planned" },
  ]);
  const [regionalProfiles, setRegionalProfiles] = useState<
    Array<{ id: string; label: string; capability_note: string; native_accent_supported: boolean }>
  >([]);
  const [history, setHistory] = useState<
    Array<{ timestamp: string; original: string; normalized: string }>
  >([]);
  const [busy, setBusy] = useState(false);

  const [inspection, setInspection] = useState<OlieInspectView | null>(null);

  // Dictionary & Context Override Editor state
  const [rulePattern, setRulePattern] = useState("");
  const [ruleReplacement, setRuleReplacement] = useState("");
  const [ruleCategory, setRuleCategory] = useState("umum");
  const [ruleContextAfter, setRuleContextAfter] = useState("");

  const client = useMemo(() => new OVEApiClient(apiBaseUrl), [apiBaseUrl]);

  useEffect(() => {
    const loadMetadata = async () => {
      try {
        const [langs, rows] = await Promise.all([
          client.listOlieLanguages(),
          client.getOlieProfiles("id-ID"),
        ]);
        if (langs.length > 0) setLanguages(langs);
        if (rows.length > 0) setProfiles(rows.map((r) => ({ id: r.id, label: r.label })));
      } catch {
        // fallback metadata already loaded
      }
    };
    void loadMetadata();
  }, [client]);

  useEffect(() => {
    const loadRegional = async () => {
      try {
        const resp = await fetch(
          `${apiBaseUrl.replace(/\/+$/, "")}/api/v1/olie/regional-profiles?model_slug=${encodeURIComponent(modelSlug)}`,
        );
        if (resp.ok) {
          const data = (await resp.json()) as Array<{
            id: string;
            label: string;
            capability_note: string;
            native_accent_supported: boolean;
          }>;
          setRegionalProfiles(data);
        }
      } catch {
        // ignore offline
      }
    };
    void loadRegional();
  }, [apiBaseUrl, modelSlug]);

  const handleInspect = async () => {
    if (!text.trim()) return;
    setBusy(true);
    try {
      const res = (await client.inspectOlieText({
        text: text.trim(),
        language: languageCode,
        profile_id: profileId,
        model_slug: modelSlug,
        project_id: projectId || undefined,
        use_custom_dictionary: true,
      })) as unknown as OlieInspectView;
      setInspection(res);
      setEditableProcessed(res.final_tts_text);
      setHistory((prev) => [
        {
          timestamp: new Date().toLocaleTimeString(),
          original: text.trim(),
          normalized: res.final_tts_text,
        },
        ...prev.slice(0, 4),
      ]);
      showToast("Inspeksi OLIE selesai.", "success");
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Gagal memeriksa pipeline OLIE", "error");
    } finally {
      setBusy(false);
    }
  };

  const handleSaveContextRule = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!rulePattern.trim() || !ruleReplacement.trim()) return;
    try {
      await client.createPronunciationRule({
        pattern: rulePattern.trim(),
        replacement: ruleReplacement.trim(),
        rule_type: ruleCategory === "akronim" ? "acronym" : "custom",
        language: "id-ID",
        notes: [
          ruleCategory ? `cat:${ruleCategory}` : "",
          ruleContextAfter.trim() ? `after:${ruleContextAfter.trim()}` : "",
          projectId ? `proj:${projectId}` : "",
        ]
          .filter(Boolean)
          .join(" | "),
      });
      await refreshAll();
      showToast(`Override "${rulePattern.trim()}" disimpan.`, "success");
      setRulePattern("");
      setRuleReplacement("");
      setRuleContextAfter("");
      await handleInspect();
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Gagal menyimpan override", "error");
    }
  };

  const ambiguousSet = useMemo(() => {
    return new Set((inspection?.ambiguous_resolutions ?? []).map((r) => r.token.toLowerCase()));
  }, [inspection]);

  const origTokens = useMemo(() => {
    return new Set(text.toLowerCase().split(/\s+/).filter(Boolean));
  }, [text]);

  const activeRegional = regionalProfiles.find((r) => r.id === regionalId);

  return (
    <div className="space-y-6">
      <div className="space-y-4 rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface)] p-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-sm font-medium text-[var(--ove-text-primary)]">
              OLIE Studio — Overthinker Language Intelligence Engine
            </h2>
            <p className="mt-0.5 text-xs text-[var(--ove-text-secondary)]">
              Language Core &amp; Indonesian Language Pack (id-ID): pembersihan teks, normalisasi
              kontekstual, fonem G2P, disambiguasi homograf, gaya bahasa, dan profil regional.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <ReelsSelect
              ariaLabel="Language Pack"
              value={languageCode}
              onChange={setLanguageCode}
              className="min-w-[180px]"
              options={languages.map((l) => ({
                value: l.language_code,
                label: `${l.language_code} (${l.status})`,
              }))}
            />
            <ReelsSelect
              ariaLabel="Content Profile"
              value={profileId}
              onChange={setProfileId}
              className="min-w-[185px]"
              options={profiles.map((p) => ({ value: p.id, label: `Profil: ${p.label}` }))}
            />
            <ReelsSelect
              ariaLabel="Target Model"
              value={modelSlug}
              onChange={setModelSlug}
              className="min-w-[150px]"
              options={
                engines.length > 0
                  ? engines.map((e) => ({ value: e.slug, label: e.name }))
                  : [
                      { value: "voxcpm-2", label: "VoxCPM 2" },
                      { value: "fish-speech", label: "Fish Speech" },
                    ]
              }
            />
            <ReelsSelect
              ariaLabel="Project Override Scope"
              value={projectId}
              onChange={setProjectId}
              className="min-w-[175px]"
              options={[
                { value: "", label: "Scope: Global Dictionary" },
                ...projects.map((p) => ({ value: p.id, label: `Project: ${p.title}` })),
              ]}
            />
          </div>
        </div>

        {regionalProfiles.length > 0 ? (
          <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-2 text-xs">
            <div className="flex items-center gap-2">
              <span className="font-medium text-[var(--ove-text-primary)]">Regional Profile:</span>
              <ReelsSelect
                ariaLabel="Regional Profile"
                value={regionalId}
                onChange={setRegionalId}
                className="min-w-[210px]"
                options={regionalProfiles.map((r) => ({ value: r.id, label: r.label }))}
              />
            </div>
            {activeRegional ? (
              <span className="text-[11px] text-[var(--ove-text-secondary)]">
                {activeRegional.capability_note}
              </span>
            ) : null}
          </div>
        ) : null}

        <div className="flex flex-wrap items-center gap-1.5">
          <span className="text-[11px] text-[var(--ove-text-muted)]">Test Sentence:</span>
          {SAMPLE_SENTENCES.map((sample) => (
            <button
              key={sample.label}
              type="button"
              onClick={() => setText(sample.text)}
              className="rounded-full border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-2.5 py-1 text-[11px] text-[var(--ove-text-secondary)] hover:border-[var(--ove-accent)] hover:text-[var(--ove-accent)]"
            >
              {sample.label}
            </button>
          ))}
        </div>

        <textarea
          rows={4}
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder="Masukkan kalimat atau paragraf untuk diproses oleh OLIE..."
          className="w-full rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] p-3 text-sm text-[var(--ove-text-primary)] focus:border-[var(--ove-accent)] focus:outline-none"
        />

        <div className="flex flex-wrap items-center justify-between gap-2">
          <button
            type="button"
            onClick={() => {
              setEditableProcessed(text);
              setInspection(null);
            }}
            className="rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-2 text-xs text-[var(--ove-text-secondary)] hover:text-[var(--ove-text-primary)]"
          >
            Reset to Original
          </button>
          <button
            type="button"
            disabled={busy || !text.trim()}
            onClick={() => void handleInspect()}
            className="inline-flex items-center gap-1.5 rounded-xl bg-[var(--ove-accent)] px-4 py-2 text-xs font-medium text-white hover:bg-[var(--ove-accent-hover)] disabled:opacity-50"
          >
            <AppIcon name="Search" size={14} />
            {busy ? "Analyzing..." : "Inspect OLIE Pipeline"}
          </button>
        </div>
      </div>

      {inspection ? (
        <div className="grid gap-4 lg:grid-cols-2">
          <div className="space-y-3 rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface)] p-5">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-medium text-[var(--ove-text-primary)]">
                Normalized &amp; Context-Resolved Preview
              </h3>
              <div className="flex items-center gap-1.5">
                <StatusBadge tone="neutral" label={`v${inspection.schema_version ?? "1.0"}`} />
                <StatusBadge tone="success" label={inspection.profile_id} />
              </div>
            </div>
            <p className="rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] p-3 text-sm leading-relaxed text-[var(--ove-text-primary)]">
              {inspection.final_tts_text.split(/(\s+)/).map((tok, i) => {
                const clean = tok.toLowerCase().replace(/[^a-z0-9]/g, "");
                if (ambiguousSet.has(clean)) {
                  return (
                    <span
                      key={i}
                      className="rounded bg-amber-500/20 px-1 font-medium text-amber-300"
                      title="Kata ambigu / homograf terdeteksi"
                    >
                      {tok}
                    </span>
                  );
                }
                if (/\S/.test(tok) && !origTokens.has(tok.toLowerCase())) {
                  return (
                    <span
                      key={i}
                      className="rounded bg-[var(--ove-accent)]/15 px-1 font-medium text-[var(--ove-accent)]"
                      title="Hasil normalisasi angka / singkatan / adaptasi"
                    >
                      {tok}
                    </span>
                  );
                }
                return <span key={i}>{tok}</span>;
              })}
            </p>
            <div>
              <label className="mb-1 block text-[11px] font-medium text-[var(--ove-text-muted)]">
                Editable TTS-Ready Text (tweak before synthesis)
              </label>
              <textarea
                rows={3}
                value={editableProcessed}
                onChange={(e) => setEditableProcessed(e.target.value)}
                className="w-full rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] p-2.5 text-xs text-[var(--ove-text-primary)]"
              />
            </div>
            <div className="flex flex-wrap gap-1.5 text-[11px]">
              {inspection.applied_rules.map((r) => (
                <span
                  key={r}
                  className="rounded-md border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-2 py-0.5 font-mono text-[var(--ove-text-secondary)]"
                >
                  {r}
                </span>
              ))}
            </div>
            {inspection.warnings.length > 0 ? (
              <div className="rounded-lg border border-amber-500/30 bg-amber-500/10 p-2.5 text-xs text-amber-300">
                {inspection.warnings.map((w) => (
                  <div key={w}>{w}</div>
                ))}
              </div>
            ) : null}
          </div>

          <div className="space-y-3 rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface)] p-5">
            <h3 className="text-sm font-medium text-[var(--ove-text-primary)]">
              Pronunciation (G2P IPA &amp; Suku Kata)
            </h3>
            <div className="space-y-2 text-xs">
              <div className="rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] p-3">
                <div className="text-[11px] text-[var(--ove-text-muted)]">IPA Phonemes</div>
                <div className="mt-1 font-mono text-[var(--ove-accent)]">{inspection.g2p_ipa}</div>
              </div>
              <div className="rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] p-3">
                <div className="text-[11px] text-[var(--ove-text-muted)]">Suku Kata</div>
                <div className="mt-1 font-mono text-[var(--ove-text-primary)]">
                  {inspection.g2p_syllables}
                </div>
              </div>
            </div>

            {inspection.ambiguous_resolutions.length > 0 ? (
              <div className="space-y-1.5">
                <div className="text-xs font-medium text-[var(--ove-text-primary)]">
                  Homograph &amp; Context Disambiguation
                </div>
                {inspection.ambiguous_resolutions.map((res, idx) => (
                  <div
                    key={`${res.token}-${idx}`}
                    className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-2 text-xs"
                  >
                    <span>
                      <strong className="text-[var(--ove-text-primary)]">{res.token}</strong> →{" "}
                      <span className="font-mono text-[var(--ove-accent)]">
                        {res.selected_sense}
                      </span>{" "}
                      ({Math.round(res.confidence * 100)}%)
                    </span>
                    <StatusBadge
                      tone={res.needs_review ? "warning" : "success"}
                      label={res.needs_review ? "Needs Review" : res.layer_used}
                    />
                  </div>
                ))}
              </div>
            ) : null}

            {inspection.unknown_foreign_tokens.length > 0 ? (
              <div className="text-xs text-amber-300">
                Kata asing tak dikenal (dipertahankan):{" "}
                <span className="font-mono">{inspection.unknown_foreign_tokens.join(", ")}</span>
              </div>
            ) : null}
          </div>
        </div>
      ) : null}

      {history.length > 0 ? (
        <div className="space-y-2 rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface)] p-5">
          <h3 className="text-xs font-medium text-[var(--ove-text-primary)]">
            Riwayat Inspeksi OLIE
          </h3>
          <div className="space-y-1.5 text-xs">
            {history.map((item, idx) => (
              <div
                key={`${item.timestamp}-${idx}`}
                className="rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-2"
              >
                <div className="font-mono text-[10px] text-[var(--ove-text-muted)]">
                  {item.timestamp}
                </div>
                <div className="text-[var(--ove-text-primary)]">{item.normalized}</div>
              </div>
            ))}
          </div>
        </div>
      ) : null}

      <div className="space-y-4 rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface)] p-5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="text-sm font-medium text-[var(--ove-text-primary)]">
              Context Override &amp; Pronunciation Dictionary ({pronunciationRules.length})
            </h3>
            <p className="text-xs text-[var(--ove-text-secondary)]">
              Tambahkan override pelafalan atau aturan konteks langsung ke SQLite.
            </p>
          </div>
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
              a.download = `ove-olie-dictionary-${new Date().toISOString().slice(0, 10)}.json`;
              a.click();
              URL.revokeObjectURL(url);
              showToast("Kamus OLIE diekspor ke JSON.", "success");
            }}
            className="rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-1.5 text-xs font-medium text-[var(--ove-text-primary)] hover:border-[var(--ove-accent)] disabled:opacity-40"
          >
            Export Dictionary JSON
          </button>
        </div>

        <form onSubmit={handleSaveContextRule} className="grid gap-2 sm:grid-cols-5">
          <input
            type="text"
            value={rulePattern}
            onChange={(e) => setRulePattern(e.target.value)}
            placeholder="Kata / Pola (mis. apel)"
            className="rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-2 text-xs text-[var(--ove-text-primary)]"
            required
          />
          <input
            type="text"
            value={ruleReplacement}
            onChange={(e) => setRuleReplacement(e.target.value)}
            placeholder="Pelafalan (mis. a-pel)"
            className="rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-2 text-xs text-[var(--ove-text-primary)]"
            required
          />
          <input
            type="text"
            value={ruleContextAfter}
            onChange={(e) => setRuleContextAfter(e.target.value)}
            placeholder="Konteks sesudah (opsional)"
            className="rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-2 text-xs text-[var(--ove-text-primary)]"
          />
          <ReelsSelect
            ariaLabel="Kategori Kata"
            value={ruleCategory}
            onChange={setRuleCategory}
            options={[
              { value: "umum", label: "Umum" },
              { value: "homograf", label: "Homograf" },
              { value: "akronim", label: "Akronim" },
              { value: "serapan", label: "Kata Serapan" },
              { value: "nama_orang", label: "Nama Orang / Tempat" },
            ]}
          />
          <button
            type="submit"
            className="inline-flex items-center justify-center gap-1.5 rounded-xl bg-[var(--ove-accent)] px-3 py-2 text-xs font-medium text-white hover:bg-[var(--ove-accent-hover)]"
          >
            <AppIcon name="Plus" size={14} />
            Save Override
          </button>
        </form>
      </div>
    </div>
  );
}
