# Changelog

All notable changes to Overthinker Voice Engine (OVE) are documented in this file.

## [0.4.0] - 2026-12-06 — OLIE (Overthinker Language Intelligence Engine) 8-Phase Release

### Added
- **OLIE Language Core & Language Packs (`engines/olie/`):** Pemisahan `Language Core` (`OLIEOutputContract` v1.0, `LanguagePackRegistry`, `run_olie_pipeline`) dari `IndonesianLanguagePack` (`id-ID` aktif) dan `EnglishLanguagePack` (`en-US` planned).
- **12 Subsistem & Long-Form Intelligence:** Text cleaning `conservative`/`standard` + deteksi URL/email/emoji/artefak copy-paste, normalisasi kontekstual, segmentasi berantai dengan proteksi frasa nama, G2P diftong Indonesia, homograf `serang`/`sedan`, `language_overrides` per kata, `detect_language_style`, `regional_profiles`, `analyze_long_form_consistency`, dan `find_affected_segments`.
- **Migrasi DB, API `/api/v1/olie/*`, UI & Benchmark 2.500 Kasus:** Migrasi `0004_olie_foundation.py`, endpoint `/api/v1/olie/*` + alias `/api/v1/nlp/*`, `OLIEStudioPage.tsx`, integrasi ke `InferenceManager`, `docs/development/OLIE_GUIDE.md`, dan dataset `tests/fixtures/olie_eval_2500.json` (2.500/2.500 lulus).

## [0.3.0] - 2026-12-05 — Final 12-Phase Architecture Complete (Integrated + Modular Studio)

### Added
- **Phase 01–03 (Foundation, Voice Cloning Core & Identity Profiles):** Shared project contract (`0003_shared_project_contract.py`), Project Version History & Restore, `ModelCapabilityDeclaration` (12 fields), `quality_score` & DC-offset removal, STFT + autocorrelation speaker identity evaluator (`POST /api/v1/voices/{id}/evaluate-identity`), voice archive/unarchive, dan multi-reference audio management.
- **Phase 04–05 (Voice Direction Core & Timeline):** `EMOTION_DESCRIPTORS`, `GET /api/v1/direction/capabilities`, `DirectionProfile` CRUD, serta `DirectionTimelineCue` + timeline validator (`POST /api/v1/direction/timeline/validate`, `PUT /api/v1/direction/profiles/{id}/timeline`).
- **Phase 06–07 (Audio Composer Basic & Advanced):** Shared 48 kHz composition engine (`engines/audio-composer/composer.py`), `/api/v1/composer/*` CRUD + stitch + export, DSP FX chain (noise reduction, EQ, de-esser, compressor, limiter), track automation, clip crossfade/split, narration-driven music auto-ducking, loudness metering, dan `per_track` export.
- **Phase 08–09 (Integrated Studio & Modular Studio):** `POST /api/v1/projects/{id}/integrated-compose` dengan autosave `ProjectVersion`, `IntegratedStudioPage.tsx`, mode switcher **Integrated Studio / Modular Studio**, serta `MultitrackComposerPanel.tsx` di Audio Studio.
- **Phase 10–12 (Indonesian NLP, Quality Evaluation, Hybrid Runtime & Release):** Integrasi 7-stage `run_indonesian_nlp_pipeline` ke Script Studio (`scripts.py`), modul terpadu `engines/quality-evaluation/evaluator.py` (`POST /api/v1/system/evaluate-quality`), audit fallback hybrid runtime (`inference.fallback_to_local`, `GET /api/v1/infrastructure/runtime-status`), serta `GET /api/v1/system/release-readiness` dan sinkronisasi versi `0.3.0`.

## [0.2.0] - 2026-12-05 — Indonesian NLP Engine 12-Module Upgrade, 9 Profiles & 500-Sentence Evaluation

### Added
- **Arsitektur 12 Modul Indonesian NLP (`engines/indonesian-nlp/`):** Memecah engine menjadi `text_cleaner.py`, `normalizer.py`, `number_normalizer.py`, `abbreviation_resolver.py`, `pronunciation_dict.py`, `g2p_id.py`, `context_resolver.py`, `foreign_resolver.py`, `segmentation.py`, `prosody_planner.py`, `tts_adapter.py`, dan `evaluation.py` dengan orkestrator 7 tahap `pipeline.py`.
- **G2P Native Indonesia & Kamus Persisten (`g2p_id.py`, `0002_nlp_dictionary_fields.py`):** Mendukung *e pepet* vs *e taling*, digraf (`ng`, `ny`, `sy`, `kh`), *glottal stop*, silabifikasi, override per proyek, variasi pelafalan, konteks `context_before`/`context_after`, status verifikasi, dan impor/ekspor JSON/CSV.
- **Context Resolver & 9 Content Profiles (`context_resolver.py`, `prosody_planner.py`, `tts_adapter.py`):** Disambiguasi homograf berlapis dengan abstain keyakinan rendah (`needs_review`), 9 profil narasi Bahasa Indonesia (`documentary`, `cinematic_storytelling`, `movie_recap`, `news_journalism`, `educational`, `casual_conversation`, `formal_presentation`, `historical_narration`, `science_technology`), dan adapter kapabilitas jujur untuk `voxcpm-2` & `fish-speech`.
- **Indonesian NLP Studio UI & Integrasi TTS (`IndonesianNlpStudioPage.tsx`, `manager.py`):** Halaman inspeksi interaktif 7 tahap, highlight token ambigu/asing, editor kamus + tes kalimat, pemisahan `raw_text` vs `final_tts_text` pada `GenerationJob`, serta dataset evaluasi baseline 500 kalimat (`tests/fixtures/indonesian_nlp_eval_500.json`).

## [0.1.9] - 2026-12-05 — Inline Segment Edit, TTS Sample Presets, Download WAV & NLP Email/Time Range

### Added
- **Inline Segment Editor (`ProjectsPage.tsx`):** Menambahkan tombol **Edit** dan editor teks inline (*Save Text* / *Cancel*) per segmen di Long-Form Narration Studio sebelum regenerasi audio.
- **TTS Quick Samples & Direct Download (`TextToSpeechPage.tsx`):** Menambahkan pil contoh kalimat cepat (*Dokumenter*, *Satuan & Pecahan*, *Jadwal & Email*) serta tombol **Download WAV** langsung pada kartu hasil sintesis.
- **Indonesian NLP Email & Time Range (`engines/indonesian-nlp/normalizer.py`):** Menambahkan normalisasi alamat email (`halo@overthinker.studio` → `halo at overthinker dot studio`) dan rentang waktu (`pukul 08.00-10.00 WIB` → `pukul delapan sampai pukul sepuluh WIB`).

## [0.1.8] - 2026-12-05 — Project Archive/Delete, Silence Padding, Dictionary Import & NLP Math/Currency

### Added
- **Project Lifecycle UI (`ProjectsPage.tsx`, `api-client`):** Menambahkan method `updateProject()` & `deleteProject()` serta tombol **Archive / Activate** dan **Delete** pada setiap kartu proyek.
- **Audio Silence Padding & Dictionary Import (`AudioEditorPage.tsx`, `SettingsPage.tsx`):** Menambahkan kontrol input **Leading Silence (ms)** dan **Trailing Silence (ms)** pada editor non-destruktif, serta tombol **Import JSON** untuk mengimpor berkas kamus pelafalan.
- **Indonesian NLP Currency & Math (`engines/indonesian-nlp/normalizer.py`):** Membersihkan akhiran `,-` pada nominal Rupiah (`Rp150.000,-`) dan menambahkan dukungan operator matematika `×` (*kali*) dan `÷` (*bagi*).

## [0.1.7] - 2026-12-05 — Job Cancel/Retry UI, Dictionary & Preset Export, TTS Estimator & NLP Fractions

### Added
- **Job Queue Controls (`App.tsx`, `api-client`):** Menambahkan method `cancelJob` & `retryJob` serta tombol **Cancel** (untuk job `queued`/`running`) dan **Retry** (untuk job `failed`/`cancelled`) di drawer **Synthesis Job Queue**.
- **Dictionary, Preset & Storage Controls (`SettingsPage.tsx`, `VoiceDirectionPage.tsx`, `EnginesPage.tsx`):** Menambahkan tombol **Export JSON** untuk kamus pelafalan dan preset arah suara, tombol **Reset** pada Voice Direction, serta tampilan ukuran **Backups** & **Database** dengan tombol **Refresh** di AI Engine Manager.
- **TTS Character & Duration Estimator (`TextToSpeechPage.tsx`):** Menambahkan penghitung jumlah karakter, estimasi durasi baca (~13 karakter/detik), serta tombol **Clear Text**.
- **Indonesian NLP Fractions & Math (`engines/indonesian-nlp/normalizer.py`):** Menambahkan normalisasi pecahan (`1/2` → `satu per dua`, `3/4` → `tiga per empat`) dan operator matematika dasar (`+`, `=`) di antara angka.

## [0.1.6] - 2026-12-05 — Consent Governance UI, Diagnostics Export, Audio Asset Delete & NLP Ordinals

### Added
- **Voice Consent Governance & Metadata Export (`VoiceLibraryPage.tsx`, `api-client`):** Menambahkan tombol **Revoke / Authorize** untuk mencabut atau mengaktifkan ulang izin suara langsung dari Voice Library serta tombol **JSON** untuk mengekspor metadata profil suara.
- **Audio Asset Deletion (`generations.py`, `AudioEditorPage.tsx`, `api-client`):** Menambahkan endpoint `DELETE /api/v1/audio/{audio_id}` (membersihkan berkas fisik, metadata provenance, dan mencatat `AuditLog`) beserta tombol hapus pada daftar versi Audio Studio.
- **Long-Form Narration Controls (`ProjectsPage.tsx`):** Menambahkan filter status segmen (`all`, `completed`, `pending`, `failed`), pengaturan jeda antar-segmen saat merge (`Pause ms`), serta tombol **Export MD**.
- **System Diagnostics Export (`system.py`, `DashboardPage.tsx`, `api-client`):** Menambahkan endpoint `GET /api/v1/system/diagnostics` dan tombol **Export Diagnostics (.json)** di Dashboard.
- **Indonesian NLP Ordinals, Compacts & Ranges (`engines/indonesian-nlp/normalizer.py`):** Menambahkan normalisasi bilangan ordinal (`ke-1` → `kesatu`, `ke-2` → `kedua`), durasi ringkas (`1j 30m` → `satu jam tiga puluh menit`), dan rentang angka (`10-20` → `sepuluh sampai dua puluh`).

## [0.1.5] - 2026-12-05 — BGM Auto-Ducking Studio, Job Queue, Seed Control & Indonesian NLP Units

### Added
- **Mix Background Music (Auto-Ducking) API & UI (`generations.py`, `AudioEditorPage.tsx`, `api-client`):** Menambahkan endpoint `POST /api/v1/audio/{audio_id}/mix-bgm` beserta panel pengunggah BGM dan kontrol slider *BGM Gain* & *Ducking Depth* di Audio Studio.
- **Synthesis Job Queue & Audit Log Export (`generations.py`, `App.tsx`, `api-client`):** Menambahkan endpoint `GET /api/v1/jobs`, drawer **Jobs** di bilah atas Studio, serta tombol **Export JSON** di drawer Privacy & Audit Trail.
- **Deterministic Seed & Tech/IT Dictionary Pack (`TextToSpeechPage.tsx`, `SettingsPage.tsx`):** Menambahkan input *Seed* opsional + tombol *Random* pada halaman Text-to-Speech, serta tombol 1-klik **Import Tech/IT Pack** (10 akronim/istilah teknis) di Pengaturan Kamus.
- **Indonesian NLP Units, Roman Numerals & Length Guard (`engines/indonesian-nlp/normalizer.py`):** Menambahkan normalisasi suhu (`°C`/`°F`), satuan kecepatan/luas/massa/panjang (`km/jam`, `m²`, `kg`, `ml`, dll.), angka Romawi kontekstual (`Bab IV`, `Abad XXI`), dan peringatan otomatis untuk segmen teks >350 karakter.

## [0.1.4] - 2026-12-05 — Official Tech Badges, Auto-Ducking BGM Mixer & Windows MSI Icon Fix

### Added
- **Official SVG Tech Badges (`docs/assets/badges/`, `README.md`):** Menambahkan 9 badge SVG lokal berikon resmi (`React 18`, `TypeScript`, `Tauri 2`, `FastAPI`, `PyTorch`, `SQLite`, `MIT License`, `id-ID First`, `v0.1.4`) di bawah logo `README.md`.
- **Auto-Ducking Background Music Mixer (`engines/audio-composer/editor.py`):** Menambahkan `mix_narration_with_bgm` dengan deteksi amplop RMS ucapan agar musik latar otomatis mengecil saat narator berbicara.

### Fixed
- **Windows WiX MSI Bundler Icon (`apps/desktop/src-tauri/tauri.conf.json`):** Menambahkan daftar `bundle.icon` eksplisit (`icons/32x32.png`, `icons/128x128.png`, `icons/128x128@2x.png`, `icons/icon.icns`, `icons/icon.ico`) untuk memperbaiki error `Couldn't find a .ico icon` saat bundling `.msi`.

## [0.1.3] - 2026-12-05 — Storage Manager, Audio Metadata & Full Desktop Bundling

### Added
- **Workspace Storage & Cache Manager (`services/api/app/api/v1/system.py`, `EnginesPage.tsx`):** Endpoint `GET /api/v1/system/storage` dan `DELETE /api/v1/system/cache` beserta panel pemantauan ukuran disk (`models`, `voices`, `projects`, `cache`) dan tombol **Clear Cache**.
- **Audio Provenance Metadata (`engines/audio-composer/editor.py`):** Menanamkan tag metadata (`title`, `artist`, `comment`) pada ekspor `WAV` dan `FLAC`.
- **Inline Pause Cue (`engines/indonesian-nlp/normalizer.py`):** Mengenali penanda `[jedah=...ms]` / `[pause=...ms]` di dalam naskah.
- **Full Desktop Bundling (`.github/workflows/desktop-release.yml`):** Mengaktifkan pembuatan paket installer penuh `.dmg` (macOS) dan `.msi`/`.exe` (Windows) pada GitHub Actions.
- **Icon & Version Sync:** Menambahkan `docs/assets/ove-icon.png` pada header `README.md` serta menyinkronkan versi `0.1.3` di `package.json`, `services/api/pyproject.toml`, `services/api/app/core/config.py`, dan `apps/desktop/src-tauri/tauri.conf.json`.

## [0.1.2] - 2026-12-05 — Pre-Release Hardening, Curated Presets & A/B Audio Tools

### Added
- **Voice Direction Curated Indonesian Presets (`VoiceDirectionPage.tsx`):** Tombol cepat kurasi bahasa Indonesia (*Podcast Santai*, *Dokumenter Investigasi*, *Audiobook*, *Iklan Komersial*) dengan notifikasi toast.
- **Audio Studio A/B Comparison (`AudioEditorPage.tsx`):** Tombol **A/B Compare** untuk membandingkan audio asli dan hasil ekspor editan dalam satu klik.
- **Indonesian NLP Scale & Currency Guards (`normalizer.py`):** Menambahkan skala `kuadriliun` dan dukungan nominal USD bertanda kurung/kutip (`($100)`).

### Fixed
- **Chunked Upload Streaming Guard (`services/api/app/api/v1/voices.py`):** Membaca berkas audio bertahap (1 MB/chunk) dan menghentikan langsung dengan `413 UPLOAD_TOO_LARGE` bila melewati batas ukuran agar tidak membebani RAM.
- **Regression Test Coverage (`test_improvements_and_fixes.py`):** Menambahkan uji otomatis untuk status `404` `voice_profile_id` hilang, normalisasi persentase, gelar `dr.`/`Dr.`, jam tanpa zona waktu, dan skala `kuadriliun`.

## [0.1.1] - 2026-12-05 — Stability, Security & Audio Pipeline Fixes

### Fixed
- **Backend FastAPI & Storage (`services/api/`):**
  - Mencegah `RuntimeError` penutupan WebSocket ganda pada `/ws/jobs/{job_id}` (`main.py`).
  - Memvalidasi `source.storage_path`, aset merge, dan keberadaan `project_id` melalui `safe_resolve_within` (`generations.py`).
  - Mengembalikan `404 NOT_FOUND` (bukan `403`) bila `voice_profile_id` tidak ditemukan saat generasi, serta menolak nama profil kosong pada `PATCH /voices/{id}` (`voices.py`).
- **Indonesian NLP Engine (`engines/indonesian-nlp/normalizer.py`):**
  - Memisahkan gelar `dr.` (*dokter*) vs `Dr.` (*Doktor*), menormalisasi singkatan lokasi (`jl.`, `kec.`, `kab.`, `prov.`) dalam huruf kecil di tengah kalimat, menambahkan konversi angka persen (`%`), serta mendukung format jam `pukul/jam HH.MM` tanpa akhiran zona waktu.
- **API Client & Studio UI (`packages/api-client/` & `packages/ui/`):**
  - Menambahkan timeout `AbortController`, dukungan `Authorization: Bearer`, dan field `normalize_indonesian` pada `OVEApiClient`.
  - Menghubungkan `normalize_indonesian` dan menampilkan penuh 10 entri riwayat TTS (`TextToSpeechPage`).
  - Menambahkan encoder 16-bit PCM WAV di browser untuk rekaman mikrofon dan progres WebSocket pada preview kloning (`VoiceCloningPage`).
  - Menambahkan auto-polling segmen proyek (`ProjectsPage`), polling unduhan model (`EnginesPage`), sinkronisasi filter aset (`AudioEditorPage`), dan pembersihan warning `act(...)` di `App.test.tsx`.
- **Desktop Tauri 2 & Cloud Portal (`apps/desktop/` & `docs/studio.html`):**
  - Memastikan `beforeBuildCommand` Tauri membangun seluruh paket workspace (`build:desktop`) serta mendukung pemutaran audio terautentikasi Bearer token via `Blob` URL di Cloud Studio.

## [0.1.0] - 2026-12-05 — Initial Public Release

### Added
- **Overthinker Studio Brand & Icon System:** Official `OVE` SVG monogram (`docs/assets/ove-logo.svg`, `docs/assets/ove-icon.svg`), standalone variant, and 13 custom module SVG icons (`docs/assets/icons/*.svg`) documented in [`docs/assets/BRAND_AND_ICONS.md`](docs/assets/BRAND_AND_ICONS.md).
- **Two-Page GitHub Pages Portal:**
  - `docs/index.html` — Overthinker Studio landing page with **GSAP + ScrollTrigger**, Overthinker Reels pill dropdown menus, interactive Indonesian NLP + equalizer preview, and `Reels` controls.
  - `docs/studio.html` — Cloud Studio Portal with live Markdown documentation renderer, heading Table of Contents (TOC), session Bearer token persistence, WebSocket job monitor with HTTP polling fallback, and Overthinker Reels waveform audio player.
- **Overthinker Reels Shared UI Controls (`packages/ui/src/components/ReelsControls.tsx`):** Custom `ReelsSelect`, `ReelsToggle`, `ReelsSlider`, and `ReelsAudioPlayer` adopted across Web Studio and Tauri 2 Desktop.
- **Studio UX & Productivity Enhancements:** Centralized `ToastProvider`, proportional `SkeletonGrid` loaders, breadcrumb navigation, persistent TTS history (`localStorage`), NLP token diff highlighting, browser microphone recorder + drag-and-drop cloning, WaveSurfer playhead trim markers (`Mark Start` / `Mark End`), dictionary live tester + pagination, and 1-click `.zip` workspace backup.
- **Desktop Tauri 2 Packaging & CI:** Application icon set (`apps/desktop/src-tauri/icons/` for macOS `.icns`, Windows `.ico`, and PNGs), sidecar auto-start + topbar toggle, and `.github/workflows/desktop-release.yml` for macOS and Windows builds.
- **Phases 01–12 Core Platform:**
  - Monorepo (`apps/`, `services/`, `engines/`, `packages/`, `database/`, `scripts/`, `tests/`, `docs/`, `docker/`), 15-table SQLAlchemy + Alembic schema, and FastAPI `/api/v1` contracts.
  - `VoxCPM2Adapter` (`openbmb/VoxCPM2`, Apache-2.0, 48 kHz), `ModelDownloader`, `ModelRegistry`, `InferenceManager`, and hardware detection.
  - Voice Cloning with audio quality analysis (SNR, clipping, silence ratio), 16 kHz PCM reference preparation, and mandatory speaker consent enforcement/revocation.
  - Indonesian NLP Engine (`id-ID`) for numbers, `Rp` currency, dates, `WIB/WITA/WIT` times, abbreviations, acronyms, context-aware guards, risk analyzer, and custom SQLite pronunciation dictionary.
  - Voice Direction Engine (12 delivery styles, SciPy STFT phase vocoder, peak limiter, system & custom presets).
  - Long-Form Narration Studio (Markdown/CSV import, per-segment generation/regeneration, failure recovery, 48 kHz merge, `.srt`/`.vtt` export).
  - Audio Production Studio (WaveSurfer.js viewer, non-destructive trim/gain/fade/loudness editing, multi-track merge, WAV/FLAC/MP3 export).
  - Hybrid Local-First + Optional Cloud GPU routing, security hardening (path traversal guards, upload limits, HTTPS validation, audit logs), benchmark/dataset scripts, and `verify_release.sh` QA gate.

### Fixed
- Resolved Tauri 2 `RunEvent::Exit` Rust lifetime borrow error (`E0597`) and workspace root / `.venv` Python resolution in `apps/desktop/src-tauri/src/lib.rs`.
- Wired `ove-icon.svg` favicon across `apps/web` and `apps/desktop`, and updated `useStudioStore.refreshAll()` to probe `/api/v1/system/status` before firing batch API requests.
- Replaced all state-institution sample terms with DC Comics entities across `normalizer.py`, UI, docs, and tests.
- Fixed Markdown modal rendering in `docs/studio.html` so `.md` files render cleanly instead of raw source text.
