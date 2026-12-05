<div align="center">

<img src="docs/assets/ove-logo.svg" alt="Overthinker Voice Engine (OVE) Logo" width="440" />

<h3>Indonesian-first Neural Text-to-Speech &amp; Voice Cloning Platform</h3>

<p>
  <img src="docs/assets/badges/version.svg" alt="Release v0.2.0" height="28" />
  <img src="docs/assets/badges/mit.svg" alt="MIT License" height="28" />
  <img src="docs/assets/badges/id-first.svg" alt="id-ID First" height="28" />
  <img src="docs/assets/badges/tauri.svg" alt="Tauri 2" height="28" />
  <img src="docs/assets/badges/react.svg" alt="React 18" height="28" />
  <img src="docs/assets/badges/typescript.svg" alt="TypeScript" height="28" />
  <img src="docs/assets/badges/fastapi.svg" alt="FastAPI" height="28" />
  <img src="docs/assets/badges/pytorch.svg" alt="PyTorch" height="28" />
  <img src="docs/assets/badges/sqlite.svg" alt="SQLite" height="28" />
</p>

<p>
  <a href="#-fitur-utama">Fitur Utama</a> •
  <a href="#-dokumentasi-teknis">Dokumentasi</a> •
  <a href="#-arsitektur-sistem">Arsitektur</a> •
  <a href="#-struktur-monorepo">Struktur Monorepo</a> •
  <a href="#-instalasi--menjalankan">Instalasi</a> •
  <a href="#-verifikasi--pengujian">Verifikasi</a> •
  <a href="#-keamanan--privasi">Keamanan &amp; Privasi</a> •
  <a href="#-changelog">Changelog</a>
</p>

</div>

---

## <img src="docs/assets/ove-icon.svg" width="22" align="absmiddle" /> Tentang Overthinker Voice Engine (OVE)

**Overthinker Voice Engine (OVE)** adalah platform sintesis suara neural (*Neural Text-to-Speech*) dan *voice cloning* berbasis **local-first** yang dirancang khusus untuk kebutuhan Bahasa Indonesia (`id-ID`). OVE berjalan secara lokal di **Windows**, **macOS** (melalui **Tauri 2**), dan **Web** (**React + TypeScript**), dengan arsitektur **Model-Independent** sehingga tidak terikat permanen pada satu penyedia model AI.

- **Privasi Local-First:** Rekaman suara, profil suara, naskah, database SQLite, dan hasil audio tersimpan lokal di direktori `OVE-Data/`. Tidak ada audio privat yang dikirim ke cloud tanpa izin eksplisit pengguna.
- **Model Baseline Terverifikasi:** Menggunakan **VoxCPM 2** (`openbmb/VoxCPM2`, lisensi `Apache-2.0`, output native **48 kHz**, mendukung 30 bahasa termasuk `id-ID`) dengan arsitektur adapter yang siap diperluas.
- **Produksi Audio End-to-End:** Dari analisis kualitas rekaman referensi, kloning suara berbasis persetujuan (*consent*), normalisasi teks Bahasa Indonesia, pengarahan gaya bicara, narasi panjang multi-segmen, hingga editor gelombang audio non-destruktif.

---

<h2 id="-fitur-utama"><img src="docs/assets/icons/model-engine.svg" width="22" align="absmiddle" /> Fitur Utama</h2>

### <img src="docs/assets/icons/voice-cloning.svg" width="20" align="absmiddle" /> 1. Voice Cloning & Governance
- **Analisis Kualitas Audio Otomatis:** Validasi format (`WAV`, `FLAC`, `MP3`), durasi (`1.5s–120s`), *sample rate*, rasio *clipping*, *noise floor*, *estimated SNR*, dan rasio keheningan sebelum proses kloning.
- **Pra-pemrosesan Referensi:** Normalisasi puncak dan konversi otomatis ke WAV PCM `16 kHz` yang bersih untuk *conditioning* model.
- **Kepatuhan Persetujuan (*Consent Enforcement*):** Setiap profil suara wajib memiliki status otorisasi (`authorized`). Pencabutan izin melalui `PATCH /api/v1/voices/{id}/consent` langsung memblokir pratinjau maupun sintesis baru (`403 CONSENT_REVOKED`).

### <img src="docs/assets/icons/voice-library.svg" width="20" align="absmiddle" /> 2. Voice Library & Model Compatibility
- Pencarian dan filter profil suara berdasarkan kata kunci, bahasa, dan kategori (*Narration*, *Documentary*, *Podcast*, dll.).
- Evaluasi kompatibilitas otomatis antara bahasa profil suara, status instalasi model target, dan metadata *conditioning*.
- Pemutaran pratinjau hasil sintesis terbaru serta penghapusan bersih (menghapus baris SQLite sekaligus folder `OVE-Data/voices/<id>/`).

### <img src="docs/assets/icons/indonesian-nlp.svg" width="20" align="absmiddle" /> 3. Indonesian NLP Engine (`id-ID`)
- **Normalisasi Teks Deterministik:** Mengubah angka, mata uang (`Rp`), tanggal, waktu (`WIB`, `WITA`, `WIT`), singkatan umum, akronim, dan istilah asing menjadi bentuk bacaan Bahasa Indonesia yang natural.
- **Context-Aware Guards:** Menjaga format nomor telepon, NIK/NIP/ID panjang, dan angka desimal agar tidak terpecah atau dibaca keliru.
- **Segmentasi Naskah & Kamus Kustom:** Pemecahan paragraf dan kalimat yang menjaga tanda baca serta kamus pelafalan kustom berbasis SQLite (`GET/POST/DELETE /api/v1/pronunciation`).

### <img src="docs/assets/icons/voice-direction.svg" width="20" align="absmiddle" /> 4. Voice Direction Engine
- **12 Gaya Penyampaian:** Mendukung gaya narasi seperti `documentary`, `storytelling`, `news`, `conversational`, `dramatic`, dan lainnya.
- **Kontrol Native vs. DSP:** Memisahkan kontrol native model (`cfg_value`, *prompt* arah gaya) dari pemrosesan sinyal digital (*SciPy STFT phase vocoder* untuk kecepatan bicara, *silence padding*, dan *0.95 peak limiter*), serta melaporkan kontrol yang tidak didukung oleh model aktif.
- **Preset Sistem & Kustom:** Dilengkapi 5 preset bawaan dan dukungan penyimpanan preset kustom ke SQLite.

### <img src="docs/assets/icons/long-form.svg" width="20" align="absmiddle" /> 5. Long-Form Narration Studio
- Pemecahan naskah panjang menjadi *scene* dan *segment* terurut (`ScriptSegment`) dengan pelacakan status per segmen.
- Regenerasi segmen tunggal tanpa merender ulang segmen lain yang sudah berhasil, pemulihan segmen gagal (`/recover`), dan penggabungan seluruh segmen ke audio master `48 kHz` (`/merge`).

### <img src="docs/assets/icons/audio-studio.svg" width="20" align="absmiddle" /> 6. Audio Production Studio
- **Waveform Editor:** Visualisasi gelombang interaktif berbasis **WaveSurfer.js** di seluruh antarmuka web dan desktop.
- **Non-Destructive Editing:** *Trim*, *gain* (`dB`), *fade in/out*, *leading/trailing silence*, dan normalisasi *loudness* tanpa merusak berkas asli.
- **Multi-Track Merge & Export:** Penggabungan beberapa aset audio dan ekspor profesional ke format **WAV**, **FLAC**, dan **MP3** pada *sample rate* `48 kHz`.

### <img src="docs/assets/icons/hybrid-cloud.svg" width="20" align="absmiddle" /> 7. Hybrid Local-First + Optional Cloud GPU
- **Mode Local-Only (Default):** Menolak eksekusi cloud (`403 PRIVACY_POLICY_BLOCKED`) selama mode lokal aktif.
- **Routing Cloud Opsional:** Dukungan endpoint GPU eksternal dengan *Bearer token*, uji koneksi (`/api/v1/infrastructure/cloud/test`), *retry*, *fallback* ke lokal, serta kontrol `cancel` dan `retry` job.

### <img src="docs/assets/icons/benchmark.svg" width="20" align="absmiddle" /> 8. Model Benchmark & Fine-Tuning Preparation
- Korpus uji Bahasa Indonesia terstruktur (`tests/fixtures/indonesian_benchmark_corpus.json`).
- Skrip benchmark (`scripts/benchmark/run_benchmark.py`) untuk mengukur *Real-Time Factor (RTF)*, *characters/second*, akurasi normalisasi, SNR, *clipping*, dan *spectral similarity*.
- Skrip persiapan dataset fine-tuning (`scripts/benchmark/prepare_dataset.py`) dengan validasi kualitas audio dan pembagian *train/val/test* bebas kebocoran pembicara (*speaker leak-free*).

---

<h2 id="-dokumentasi-teknis"><img src="docs/assets/icons/api.svg" width="22" align="absmiddle" /> Dokumentasi Teknis (<code>docs/</code>)</h2>

Seluruh dokumentasi desain, API, model, dan pengembangan terhubung langsung di bawah ini:

| Dokumen | Deskripsi |
| :--- | :--- |
| <img src="docs/assets/icons/architecture.svg" width="18" align="absmiddle" /> [`docs/architecture/ARCHITECTURE.md`](docs/architecture/ARCHITECTURE.md) | Prinsip *model-independent*, alur data, dan skema 15 tabel SQLite |
| <img src="docs/assets/icons/api.svg" width="18" align="absmiddle" /> [`docs/api/API_REFERENCE.md`](docs/api/API_REFERENCE.md) | Referensi lengkap endpoint `/api/v1` (Fase 01–12) dan format error |
| <img src="docs/assets/icons/model-engine.svg" width="18" align="absmiddle" /> [`docs/models/MODEL_INSTALLATION.md`](docs/models/MODEL_INSTALLATION.md) | Panduan model baseline **VoxCPM 2**, spesifikasi hardware, dan instalasi lokal |
| <img src="docs/assets/icons/benchmark.svg" width="18" align="absmiddle" /> [`docs/models/BENCHMARK_AND_FINETUNING.md`](docs/models/BENCHMARK_AND_FINETUNING.md) | Suite benchmark Bahasa Indonesia dan persiapan dataset *fine-tuning* |
| <img src="docs/assets/icons/indonesian-nlp.svg" width="18" align="absmiddle" /> [`docs/development/INDONESIAN_NLP_GUIDE.md`](docs/development/INDONESIAN_NLP_GUIDE.md) | Panduan normalisasi angka, mata uang, tanggal, waktu, dan kamus pelafalan |
| <img src="docs/assets/icons/terminal.svg" width="18" align="absmiddle" /> [`docs/development/DEVELOPMENT.md`](docs/development/DEVELOPMENT.md) | Panduan setup environment lokal dan perintah QA/verifikasi |
| <img src="docs/assets/ove-icon.svg" width="18" align="absmiddle" /> [`docs/assets/BRAND_AND_ICONS.md`](docs/assets/BRAND_AND_ICONS.md) | Identitas logo `OVE`, filosofi monogram, spesifikasi warna, dan katalog ikon SVG |

---

<h2 id="-arsitektur-sistem"><img src="docs/assets/icons/architecture.svg" width="22" align="absmiddle" /> Arsitektur Sistem</h2>

Seluruh interaksi model AI dipisahkan dari UI melalui lapisan adapter:

```text
React UI (Web / Tauri 2 Desktop)
        │
        ▼
FastAPI Application API (/api/v1) + SQLite (OVE-Data)
        │
        ▼
TTS Orchestrator & Hybrid Router (InferenceManager)
        │
        ├──▶ Indonesian NLP & Voice Direction DSP
        ├──▶ Model Adapter (VoxCPM 2 / Pluggable Adapters)
        └──▶ Audio Composer (48 kHz Merge & Export WAV/FLAC/MP3)
```

---

<h2 id="-struktur-monorepo"><img src="docs/assets/icons/long-form.svg" width="22" align="absmiddle" /> Struktur Monorepo</h2>

```text
overthinker-voice-engine/
├── apps/
│   ├── desktop/              # Aplikasi desktop Tauri 2 (Windows & macOS) + React
│   └── web/                  # Aplikasi web React + Vite + Tailwind CSS
├── services/
│   ├── api/                  # FastAPI backend, middleware keamanan, & test suite
│   └── inference-worker/     # ModelRegistry, ModelDownloader, InferenceManager, Router
├── engines/
│   ├── voxcpm2/              # Integrasi & metadata adapter VoxCPM 2
│   ├── fish-speech/          # Slot adapter Fish Speech (pluggable)
│   ├── indonesian-nlp/       # Normalizer & segmenter Bahasa Indonesia
│   ├── voice-cloning/        # Analyzer kualitas audio & reference preparation
│   ├── voice-direction/      # Planner gaya bicara & STFT DSP
│   └── audio-composer/       # Editor non-destruktif & merger 48 kHz
├── packages/
│   ├── shared-types/         # Kontrak tipe TypeScript bersama
│   ├── api-client/           # Klien HTTP terpadu untuk backend OVE
│   ├── ui/                   # Komponen studio bersama (9 halaman + WaveSurfer.js)
│   └── configuration/        # Konfigurasi shared frontend
├── database/                 # Model SQLAlchemy 2.0 (15 tabel) & migrasi Alembic
├── scripts/
│   ├── setup/                # Skrip setup environment
│   ├── benchmark/            # Benchmark TTS Indonesia & dataset preparation
│   └── release/              # Gate verifikasi rilis (verify_release.sh)
├── docs/                     # Dokumentasi arsitektur, model, API, & aset logo/ikon SVG
└── tests/                    # Korpus benchmark & fixture pengujian
```

---

## <img src="docs/assets/icons/voice-direction.svg" width="22" align="absmiddle" /> Stack Teknologi

| Lapisan | Teknologi |
| :--- | :--- |
| **Desktop** | Tauri 2, Rust, React, TypeScript |
| **Web & UI** | React, TypeScript (strict), Vite, Tailwind CSS, WaveSurfer.js |
| **Backend** | Python 3.11+, FastAPI, Pydantic, SQLAlchemy 2.0, Alembic, SQLite |
| **AI & Audio** | PyTorch, VoxCPM 2 (`openbmb/VoxCPM2`), SoundFile, NumPy, SciPy |
| **QA & Tooling** | Pytest, Vitest, Ruff, MyPy, ESLint, TypeScript Compiler |

---

<h2 id="-instalasi--menjalankan"><img src="docs/assets/icons/terminal.svg" width="22" align="absmiddle" /> Instalasi &amp; Menjalankan</h2>

### Prasyarat
- **Python 3.11+**
- **Node.js 22+** & **npm**
- **Rust / Cargo** (hanya diperlukan untuk kompilasi binary desktop Tauri 2)

### 1. Setup Awal Otomatis (Opsional)
Menyiapkan `.venv`, dependensi Python, migrasi SQLite, dan `npm install` sekaligus:
```bash
bash scripts/setup/dev-setup.sh
```

### 2. Menjalankan Studio Lengkap (Backend API + Web Studio)
Menyalakan backend FastAPI (`127.0.0.1:8765`) dan antarmuka Web (`http://localhost:5173`) dalam satu perintah:
```bash
bash scripts/setup/dev.sh
```

### 3. Menjalankan Secara Terpisah (Manual)
> **Catatan macOS (`zsh`):** Jalankan perintah tanpa menambahkan komentar `# ...` di baris yang sama agar tidak ikut terbaca sebagai argumen oleh `npm` atau `vite`.

**Backend Python (`127.0.0.1:8765`):**
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e "services/api[dev]"
alembic -c database/alembic.ini upgrade head
uvicorn app.main:app --app-dir services/api --host 127.0.0.1 --port 8765 --reload
```
*(Untuk Windows PowerShell/CMD, aktifkan venv dengan `.venv\Scripts\activate`.)*

**Frontend Web & Desktop (Tauri 2):**
```bash
npm install
```
- **Mode dev Web** (pastikan backend API sudah aktif):
  ```bash
  npm run dev:web
  ```
- **Mode dev Desktop Tauri 2** (pastikan backend API sudah aktif):
  ```bash
  npm --workspace=@ove/desktop run tauri:dev
  ```
- **Build produksi Web:**
  ```bash
  npm run build:web
  ```
- **Build bundle frontend Desktop Tauri 2:**
  ```bash
  npm run build:desktop
  ```

---

<h2 id="-verifikasi--pengujian"><img src="docs/assets/icons/benchmark.svg" width="22" align="absmiddle" /> Verifikasi &amp; Pengujian</h2>

Jalankan seluruh gerbang verifikasi rilis (formatting, lint, static typing, unit/integration/E2E tests, dan build produksi):

```bash
bash scripts/release/verify_release.sh
```

Cakupan verifikasi:
- **Python:** `ruff format --check`, `ruff check`, `mypy`, dan `pytest -v` (**34 passed** mencakup API contracts, persistensi restart, kloning suara, NLP Indonesia, voice direction DSP, narasi panjang, audio studio, hybrid routing, benchmark, keamanan, dan alur E2E).
- **TypeScript / Frontend:** `npm run typecheck`, `npm run lint`, `npm test` (Vitest), `npm run build:web`, dan `npm run build:desktop`.

---

<h2 id="-keamanan--privasi"><img src="docs/assets/icons/security.svg" width="22" align="absmiddle" /> Keamanan &amp; Privasi</h2>

- **Default Local-Only:** Tidak mengirim audio atau naskah ke server eksternal tanpa perubahan konfigurasi eksplisit pengguna.
- **Hardening File & Upload:** Sanitasi nama berkas, pembatasan ukuran upload (`OVE_MAX_UPLOAD_BYTES`), dan `safe_resolve_within` untuk mencegah *path traversal* di luar `OVE-Data/`.
- **Validasi Endpoint Cloud & Audit Trail:** Endpoint cloud remote wajib menggunakan `https://`, token tidak pernah dicatat di log atau dikembalikan ke API, dan setiap peristiwa sensitif tercatat di tabel `audit_logs` (`/api/v1/system/audit-logs`).

Lihat [`SECURITY.md`](SECURITY.md), [`CHANGELOG.md`](CHANGELOG.md), dan [`CONTRIBUTING.md`](CONTRIBUTING.md) untuk detail lengkap.

---

<h2 id="-changelog"><img src="docs/assets/icons/benchmark.svg" width="22" align="absmiddle" /> Changelog</h2>

## [0.3.0] - 2026-12-05 — Final 12-Phase Architecture Complete (Integrated + Modular Studio)

- **Phase 01–03 (Foundation, Voice Cloning Core & Identity Profiles):** Shared project contract (`0003_shared_project_contract.py`), Project Version History & Restore, `ModelCapabilityDeclaration` (12 fields), `quality_score` & DC-offset removal, STFT + autocorrelation speaker identity evaluator (`POST /api/v1/voices/{id}/evaluate-identity`), voice archive/unarchive, dan multi-reference audio management.
- **Phase 04–05 (Voice Direction Core & Timeline):** `EMOTION_DESCRIPTORS`, `GET /api/v1/direction/capabilities`, `DirectionProfile` CRUD, serta `DirectionTimelineCue` + timeline validator (`POST /api/v1/direction/timeline/validate`, `PUT /api/v1/direction/profiles/{id}/timeline`).
- **Phase 06–07 (Audio Composer Basic & Advanced):** Shared 48 kHz composition engine (`engines/audio-composer/composer.py`), `/api/v1/composer/*` CRUD + stitch + export, DSP FX chain (noise reduction, EQ, de-esser, compressor, limiter), track automation, clip crossfade/split, narration-driven music auto-ducking, loudness metering, dan `per_track` export.
- **Phase 08–09 (Integrated Studio & Modular Studio):** `POST /api/v1/projects/{id}/integrated-compose` dengan autosave `ProjectVersion`, `IntegratedStudioPage.tsx`, mode switcher **Integrated Studio / Modular Studio**, serta `MultitrackComposerPanel.tsx` di Audio Studio.
- **Phase 10–12 (Indonesian NLP, Quality Evaluation, Hybrid Runtime & Release):** Integrasi 7-stage `run_indonesian_nlp_pipeline` ke Script Studio (`scripts.py`), modul terpadu `engines/quality-evaluation/evaluator.py` (`POST /api/v1/system/evaluate-quality`), audit fallback hybrid runtime (`inference.fallback_to_local`, `GET /api/v1/infrastructure/runtime-status`), serta `GET /api/v1/system/release-readiness` dan sinkronisasi versi `0.3.0`.

### v0.2.0 (2026-12-05) — Indonesian NLP Engine 12-Module Upgrade, 9 Profiles &amp; 500-Sentence Evaluation
- **Indonesian NLP 12-Module &amp; 7-Stage Pipeline:** Pemecahan arsitektur menjadi 12 modul (`text_cleaner`, `normalizer`, `number_normalizer`, `abbreviation_resolver`, `pronunciation_dict`, `g2p_id`, `context_resolver`, `foreign_resolver`, `segmentation`, `prosody_planner`, `tts_adapter`, `evaluation`), G2P native Indonesia, 9 profil konten, dan adapter kapabilitas TTS.
- **Indonesian NLP Studio &amp; Benchmark 500 Kalimat:** Halaman UI inspeksi interaktif 7 tahap, migrasi kamus kontekstual SQLite (`0002_nlp_dictionary_fields`), integrasi ke worker `InferenceManager` (`raw_text` vs `final_tts_text`), serta dataset evaluasi 500 kalimat (`tests/fixtures/indonesian_nlp_eval_500.json`).

### v0.1.9 (2026-12-05) — Inline Segment Edit, TTS Sample Presets, Download WAV &amp; NLP Email/Time Range
- **Studio &amp; Narasi Panjang:** Editor teks segmen inline (*Edit* / *Save Text*) di `ProjectsPage`, pil contoh kalimat cepat (*Dokumenter*, *Satuan &amp; Pecahan*, *Jadwal &amp; Email*), serta tombol **Download WAV** di Text-to-Speech.
- **Indonesian NLP:** Normalisasi alamat email (`halo@overthinker.studio` → `halo at overthinker dot studio`) dan rentang waktu (`pukul 08.00-10.00 WIB`).

### v0.1.8 (2026-12-05) — Project Archive/Delete, Silence Padding, Dictionary Import &amp; NLP Math/Currency
- **Proyek &amp; Studio:** Tombol **Archive / Activate** &amp; **Delete** pada kartu proyek di `ProjectsPage`, input **Leading / Trailing Silence (ms)** di Audio Studio, serta tombol **Import JSON** kamus pelafalan di Settings.
- **Indonesian NLP:** Pembersihan akhiran `,-` pada nominal Rupiah (`Rp150.000,-`) dan dukungan operator `×` (*kali*) serta `÷` (*bagi*).

### v0.1.7 (2026-12-05) — Job Cancel/Retry UI, Dictionary &amp; Preset Export, TTS Estimator &amp; NLP Fractions
- **Job Queue &amp; Studio:** Tombol **Cancel** &amp; **Retry** pada drawer **Synthesis Job Queue**, tombol **Export JSON** untuk kamus pelafalan dan preset arah suara, tombol **Reset** Voice Direction, tampilan **Backups** &amp; **Database** di Engine Manager, serta penghitung karakter &amp; estimasi durasi di Text-to-Speech.
- **Indonesian NLP:** Normalisasi pecahan (`1/2`, `3/4`) dan operator matematika dasar (`+`, `=`) di antara angka.

### v0.1.6 (2026-12-05) — Consent Governance UI, Diagnostics Export, Audio Asset Delete &amp; NLP Ordinals
- **Voice Library &amp; Audio Studio:** Tombol **Revoke / Authorize** izin suara dan ekspor metadata **JSON** di Voice Library, serta endpoint `DELETE /api/v1/audio/{audio_id}` dengan tombol hapus versi di Audio Studio.
- **Narasi Panjang &amp; Diagnostik:** Filter status segmen, jeda antar-segmen (*Pause ms*), ekspor **MD** di `ProjectsPage`, serta `GET /api/v1/system/diagnostics` + tombol **Export Diagnostics (.json)** di Dashboard.
- **Indonesian NLP:** Normalisasi bilangan ordinal (`ke-1`, `ke-2`), durasi ringkas (`1j 30m`), dan rentang angka (`10-20`).

### v0.1.5 (2026-12-05) — BGM Auto-Ducking Studio, Job Queue, Seed Control &amp; Indonesian NLP Units
- **Audio Studio &amp; Job Queue:** Endpoint `POST /api/v1/audio/{audio_id}/mix-bgm` + panel **Mix Background Music (Auto-Ducking)** di Audio Studio, `GET /api/v1/jobs` + drawer **Jobs**, serta ekspor audit log `.json`.
- **TTS &amp; NLP Indonesia:** Input **Seed** opsional + tombol *Random*, impor paket kamus Tech/IT 1-klik, normalisasi satuan (`°C`, `km/jam`, `m²`, `kg`), angka Romawi kontekstual (`Bab IV`, `Abad XXI`), dan peringatan teks &gt;350 karakter.

### v0.1.4 (2026-12-05) — Official Tech Badges, Auto-Ducking BGM Mixer &amp; Windows MSI Icon Fix
- **README &amp; Desktop Bundle:** Menambahkan 9 badge SVG berikon resmi (`React 18`, `TypeScript`, `Tauri 2`, `FastAPI`, `PyTorch`, `SQLite`, `MIT License`, `id-ID First`, `v0.1.4`) di bawah logo `README.md`, serta menambahkan array `bundle.icon` di `tauri.conf.json` agar bundler WiX MSI Windows menemukan `icon.ico`.
- **Audio Composer:** Menambahkan fungsi *Background Music Auto-Ducking* (`mix_narration_with_bgm`) dan endpoint `POST /api/v1/audio/{audio_id}/mix-bgm` untuk mencampur narasi dengan musik latar.

### v0.1.3 (2026-12-05) — Storage Manager, Audio Metadata &amp; Full Desktop Bundling
- **Ikon &amp; Versi:** Menampilkan ikon resmi `docs/assets/ove-icon.png` di header README serta menyinkronkan versi **`v0.1.3`** di seluruh monorepo (`package.json`, `pyproject.toml`, `config.py`, `tauri.conf.json`).
- **Storage &amp; Audio:** Endpoint `GET /api/v1/system/storage` + `DELETE /api/v1/system/cache` beserta panel Disk Usage di `EnginesPage`, metadata RIFF/Vorbis pada ekspor `WAV`/`FLAC`, dukungan penanda jeda `[jedah=...ms]`, dan bundling penuh `.dmg`/`.msi`/`.exe` di workflow Desktop GitHub.

### v0.1.2 (2026-12-05) — Pre-Release Hardening, Curated Presets &amp; A/B Audio Tools
- **Studio &amp; Audio:** Tombol preset kurasi Bahasa Indonesia (*Podcast Santai*, *Dokumenter Investigasi*, *Audiobook*, *Iklan Komersial*) dan tombol **A/B Compare** di Audio Editor.
- **Keamanan &amp; NLP:** Pembacaan upload chunked 1 MB (`413 UPLOAD_TOO_LARGE`), skala `kuadriliun`, nominal USD bertanda kurung, serta uji regresi otomatis.

### v0.1.1 (2026-12-05) — Stability, Security &amp; Audio Pipeline Fixes
- **Backend &amp; Keamanan:** Guard WebSocket disconnect, validasi `safe_resolve_within` pada edit/merge audio, status `404` untuk profil suara hilang, dan penolakan nama kosong pada `PATCH /voices/{id}`.
- **Indonesian NLP:** Pemisahan `dr.` vs `Dr.`, normalisasi persen (`%`), serta format jam `pukul/jam HH.MM` tanpa zona waktu.
- **UI, Desktop &amp; Cloud:** Timeout `AbortController` + Bearer token di `OVEApiClient`, encoder PCM WAV untuk rekaman mikrofon browser, auto-polling segmen/unduhan, `beforeBuildCommand` workspace Tauri, dan pemutaran audio Cloud via Blob URL.

### v0.1.0 (2026-12-05) — Initial Public Release
- **Identitas & UI Overthinker Studio:** Monogram resmi `OVE`, 13 ikon modul SVG (`docs/assets/icons/`), palet Midnight Emerald, font `Plus Jakarta Sans` + `JetBrains Mono`, dan komponen kontrol gaya Overthinker Reels (`ReelsSelect`, `ReelsToggle`, `ReelsSlider`, `ReelsAudioPlayer`).
- **GitHub Pages 2 Halaman:** Landing Page (`docs/index.html`) dengan **GSAP + ScrollTrigger** dan Cloud Studio Portal (`docs/studio.html`) lengkap dengan renderer Markdown, Table of Contents (TOC), WebSocket monitor, serta persistensi token sesi.
- **Desktop Tauri 2 & Produktivitas Studio:** Ikon aplikasi macOS/Windows, workflow rilis GitHub Actions (`.github/workflows/desktop-release.yml`), auto-start & kontrol sidecar API, notifikasi toast, skeleton loader, perekam mikrofon + drag-and-drop, penanda trim playhead waveform, penguji kamus live, dan backup `.zip`.
- **Platform Inti Fase 01–12:** VoxCPM 2 (`48 kHz`), Voice Cloning + Consent Governance, Indonesian NLP (`id-ID`), Voice Direction DSP (`12` gaya), Long-Form Narration Studio, Audio Editor (`WAV`/`FLAC`/`MP3`), dan Hybrid Local-First + Cloud GPU.

Catatan perubahan lengkap tersedia di [`CHANGELOG.md`](CHANGELOG.md).

---

## <img src="docs/assets/ove-icon.svg" width="20" align="absmiddle" /> Lisensi

Dirilis di bawah lisensi **MIT** — lihat berkas [`LICENSE`](LICENSE). Bobot model eksternal seperti **VoxCPM 2** tunduk pada lisensinya masing-masing (`Apache-2.0`).
