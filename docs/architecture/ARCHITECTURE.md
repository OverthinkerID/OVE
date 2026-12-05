<div align="center">

<img src="../assets/ove-logo.svg" alt="Overthinker Voice Engine (OVE) Logo" width="380" />

<h3><img src="../assets/icons/architecture.svg" width="20" align="absmiddle" /> Architecture Guide</h3>

<p><a href="../../README.md">Kembali ke README</a> • <a href="../api/API_REFERENCE.md">API Reference</a> • <a href="../models/MODEL_INSTALLATION.md">Model Installation</a></p>

</div>

---

## <img src="../assets/icons/architecture.svg" width="20" align="absmiddle" /> Prinsip Arsitektur Inti

1. **Model-Independent Orchestration:** Seluruh permintaan sintesis TTS dan *voice cloning* melewati jalur terstandar `Application API -> TTS Orchestrator -> Model Adapter -> Inference Runtime` (`services/inference-worker/adapters/base.py`). Komponen UI tidak pernah memanggil kode spesifik model secara langsung.
2. **Local-First Storage:** Data pengguna, database SQLite (`ove.db`), rekaman referensi suara, proyek narasi, ekspor audio, dan log tersimpan lokal di `OVE-Data/` tanpa unggahan cloud diam-diam.
3. **Cross-Platform Shared UI:** `apps/web` dan `apps/desktop` (Tauri 2) berbagi paket terpadu `@ove/ui`, `@ove/api-client`, `@ove/configuration`, dan `@ove/shared-types`.

## <img src="../assets/icons/model-engine.svg" width="20" align="absmiddle" /> Alur Data & Komponen

```text
React Studio UI (apps/web & apps/desktop)
        │
        ▼
FastAPI Gateway (/api/v1) + Security Middleware
        │
        ├──▶ InferenceManager & Hybrid Router (local_only / optional cloud)
        │       ├── Indonesian NLP Normalizer (engines/indonesian-nlp)
        │       ├── Voice Direction Planner & STFT DSP (engines/voice-direction)
        │       └── ModelRegistry -> VoxCPM2Adapter (engines/voxcpm2)
        │
        ├──▶ Voice Cloning Analyzer (engines/voice-cloning)
        └──▶ Audio Composer 48 kHz (engines/audio-composer)
```

## <img src="../assets/icons/security.svg" width="20" align="absmiddle" /> Skema Database SQLite (15 Tabel)

Dikelola melalui SQLAlchemy 2.0 (`database/schemas/models.py`) dan migrasi Alembic (`database/migrations/`):

| Domain | Tabel |
| :--- | :--- |
| **Identitas & Workspace** | `users`, `workspaces` |
| **Model & Runtime** | `models`, `model_installations` |
| **Kloning & Persetujuan** | `voice_profiles`, `voice_references`, `voice_consents` |
| **Narasi & Proyek** | `projects`, `scripts`, `script_segments` |
| **Job & Aset Audio** | `generation_jobs`, `audio_assets` |
| **Kustomisasi & Audit** | `voice_presets`, `pronunciation_rules`, `audit_logs` |
