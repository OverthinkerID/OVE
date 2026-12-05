<div align="center">

<img src="docs/assets/ove-logo.svg" alt="Overthinker Voice Engine (OVE) Logo" width="460" />

<h3>Indonesian-first Neural Text-to-Speech &amp; Voice Cloning Platform</h3>

**`MIT License`** • **`v0.1.0`** • **`id-ID First`** • **`Tauri 2 (Windows & macOS)`** • **`React + TypeScript`** • **`FastAPI + PyTorch`** • **`Local-First SQLite`**

<p>
  <a href="#-fitur-utama">Fitur Utama</a> •
  <a href="#-arsitektur-sistem">Arsitektur</a> •
  <a href="#-struktur-monorepo">Struktur Monorepo</a> •
  <a href="#-instalasi--menjalankan">Instalasi</a> •
  <a href="#-verifikasi--pengujian">Verifikasi</a> •
  <a href="#-keamanan--privasi">Keamanan &amp; Privasi</a>
</p>

</div>

---

## <img src="docs/assets/ove-icon.svg" width="22" align="absmiddle" /> Tentang Overthinker Voice Engine (OVE)

**Overthinker Voice Engine (OVE)** adalah platform sintesis suara neural (*Neural Text-to-Speech*) dan *voice cloning* berbasis **local-first** yang dirancang khusus untuk kebutuhan Bahasa Indonesia (`id-ID`). OVE berjalan secara lokal di **Windows**, **macOS** (melalui **Tauri 2**), dan **Web** (**React + TypeScript**), dengan arsitektur **Model-Independent** sehingga tidak terikat permanen pada satu penyedia model AI.

- **Privasi Local-First:** Rekaman suara, profil suara, naskah, database SQLite, dan hasil audio tersimpan lokal di direktori `OVE-Data/`. Tidak ada audio privat yang dikirim ke cloud tanpa izin eksplisit pengguna.
- **Model Baseline Terverifikasi:** Menggunakan **VoxCPM 2** (`openbmb/VoxCPM2`, lisensi `Apache-2.0`, output native **48 kHz**, mendukung 30 bahasa termasuk `id-ID`) dengan arsitektur adapter yang siap diperluas.
- **Produksi Audio End-to-End:** Dari analisis kualitas rekaman referensi, kloning suara berbasis persetujuan (*consent*), normalisasi teks Bahasa Indonesia, pengarahan gaya bicara, narasi panjang multi-segmen, hingga editor gelombang audio non-destruktif.

---

## ✨ Fitur Utama

### 🎙️ 1. Voice Cloning & Governance
- **Analisis Kualitas Audio Otomatis:** Validasi format (`WAV`, `FLAC`, `MP3`), durasi (`1.5s–120s`), *sample rate*, rasio *clipping*, *noise floor*, *estimated SNR*, dan rasio keheningan sebelum proses kloning.
- **Pra-pemrosesan Referensi:** Normalisasi puncak dan konversi otomatis ke WAV PCM `16 kHz` yang bersih untuk *conditioning* model.
- **Kepatuhan Persetujuan (*Consent Enforcement*):** Setiap profil suara wajib memiliki status otorisasi (`authorized`). Pencabutan izin melalui `PATCH /api/v1/voices/{id}/consent` langsung memblokir pratinjau maupun sintesis baru (`403 CONSENT_REVOKED`).

### 📚 2. Voice Library & Model Compatibility
- Pencarian dan filter profil suara berdasarkan kata kunci, bahasa, dan kategori (*Narration*, *Documentary*, *Podcast*, dll.).
- Evaluasi kompatibilitas otomatis antara bahasa profil suara, status instalasi model target, dan metadata *conditioning*.
- Pemutaran pratinjau hasil sintesis terbaru serta penghapusan bersih (menghapus baris SQLite sekaligus folder `OVE-Data/voices/<id>/`).

### 🇮🇩 3. Indonesian NLP Engine (`id-ID`)
- **Normalisasi Teks Deterministik:** Mengubah angka, mata uang (`Rp`), tanggal, waktu (`WIB`, `WITA`, `WIT`), singkatan umum, akronim, dan istilah asing menjadi bentuk bacaan Bahasa Indonesia yang natural.
- **Context-Aware Guards:** Menjaga format nomor telepon, NIK/NIP/ID panjang, dan angka desimal agar tidak terpecah atau dibaca keliru.
- **Segmentasi Naskah & Kamus Kustom:** Pemecahan paragraf dan kalimat yang menjaga tanda baca serta kamus pelafalan kustom berbasis SQLite (`GET/POST/DELETE /api/v1/pronunciation`).

### 🎭 4. Voice Direction Engine
- **12 Gaya Penyampaian:** Mendukung gaya narasi seperti `documentary`, `storytelling`, `news`, `conversational`, `dramatic`, dan lainnya.
- **Kontrol Native vs. DSP:** Memisahkan kontrol native model (`cfg_value`, *prompt* arah gaya) dari pemrosesan sinyal digital (*SciPy STFT phase vocoder* untuk kecepatan bicara, *silence padding*, dan *0.95 peak limiter*), serta melaporkan kontrol yang tidak didukung oleh model aktif.
- **Preset Sistem & Kustom:** Dilengkapi 5 preset bawaan dan dukungan penyimpanan preset kustom ke SQLite.

### 📖 5. Long-Form Narration Studio
- Pemecahan naskah panjang menjadi *scene* dan *segment* terurut (`ScriptSegment`) dengan pelacakan status per segmen.
- Regenerasi segmen tunggal tanpa merender ulang segmen lain yang sudah berhasil, pemulihan segmen gagal (`/recover`), dan penggabungan seluruh segmen ke audio master `48 kHz` (`/merge`).

### 🎚️ 6. Audio Production Studio
- **Waveform Editor:** Visualisasi gelombang interaktif berbasis **WaveSurfer.js** di seluruh antarmuka web dan desktop.
- **Non-Destructive Editing:** *Trim*, *gain* (`dB`), *fade in/out*, *leading/trailing silence*, dan normalisasi *loudness* tanpa merusak berkas asli.
- **Multi-Track Merge & Export:** Penggabungan beberapa aset audio dan ekspor profesional ke format **WAV**, **FLAC**, dan **MP3** pada *sample rate* `48 kHz`.

### ☁️ 7. Hybrid Local-First + Optional Cloud GPU
- **Mode Local-Only (Default):** Menolak eksekusi cloud (`403 PRIVACY_POLICY_BLOCKED`) selama mode lokal aktif.
- **Routing Cloud Opsional:** Dukungan endpoint GPU eksternal dengan *Bearer token*, uji koneksi (`/api/v1/infrastructure/cloud/test`), *retry*, *fallback* ke lokal, serta kontrol `cancel` dan `retry` job.

### 📊 8. Model Benchmark & Fine-Tuning Preparation
- Korpus uji Bahasa Indonesia terstruktur (`tests/fixtures/indonesian_benchmark_corpus.json`).
- Skrip benchmark (`scripts/benchmark/run_benchmark.py`) untuk mengukur *Real-Time Factor (RTF)*, *characters/second*, akurasi normalisasi, SNR, *clipping*, dan *spectral similarity*.
- Skrip persiapan dataset fine-tuning (`scripts/benchmark/prepare_dataset.py`) dengan validasi kualitas audio dan pembagian *train/val/test* bebas kebocoran pembicara (*speaker leak-free*).

---

## 🏗️ Arsitektur Sistem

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

## 📁 Struktur Monorepo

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
├── docs/                     # Dokumentasi arsitektur, model, API, & aset logo
└── tests/                    # Korpus benchmark & fixture pengujian
```

---

## 🛠️ Stack Teknologi

| Lapisan | Teknologi |
| :--- | :--- |
| **Desktop** | Tauri 2, Rust, React, TypeScript |
| **Web & UI** | React, TypeScript (strict), Vite, Tailwind CSS, WaveSurfer.js |
| **Backend** | Python 3.11+, FastAPI, Pydantic, SQLAlchemy 2.0, Alembic, SQLite |
| **AI & Audio** | PyTorch, VoxCPM 2 (`openbmb/VoxCPM2`), SoundFile, NumPy, SciPy |
| **QA & Tooling** | Pytest, Vitest, Ruff, MyPy, ESLint, TypeScript Compiler |

---

## 🚀 Instalasi & Menjalankan

### Prasyarat
- **Python 3.11+**
- **Node.js 22+** & **npm**
- **Rust / Cargo** (hanya diperlukan untuk kompilasi binary desktop Tauri 2)

### 1. Setup Backend Python
```bash
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e "services/api[dev]"
alembic -c database/alembic.ini upgrade head
uvicorn app.main:app --app-dir services/api --reload
```

### 2. Setup Frontend Web & Desktop
```bash
npm install
npm run dev:web       # Menjalankan antarmuka web
npm run build:desktop # Membangun bundle frontend desktop Tauri 2
```

---

## ✅ Verifikasi & Pengujian

Jalankan seluruh gerbang verifikasi rilis (formatting, lint, static typing, unit/integration/E2E tests, dan build produksi):

```bash
bash scripts/release/verify_release.sh
```

Cakupan verifikasi:
- **Python:** `ruff format --check`, `ruff check`, `mypy`, dan `pytest -v` (**31 passed** mencakup API contracts, persistensi restart, kloning suara, NLP Indonesia, voice direction DSP, narasi panjang, audio studio, hybrid routing, benchmark, keamanan, dan alur E2E).
- **TypeScript / Frontend:** `npm run typecheck`, `npm run lint`, `npm test` (Vitest), `npm run build:web`, dan `npm run build:desktop`.

---

## 🔒 Keamanan & Privasi

- **Default Local-Only:** Tidak mengirim audio atau naskah ke server eksternal tanpa perubahan konfigurasi eksplisit pengguna.
- **Hardening File & Upload:** Sanitasi nama berkas, pembatasan ukuran upload (`OVE_MAX_UPLOAD_BYTES`), dan `safe_resolve_within` untuk mencegah *path traversal* di luar `OVE-Data/`.
- **Validasi Endpoint Cloud & Audit Trail:** Endpoint cloud remote wajib menggunakan `https://`, token tidak pernah dicatat di log atau dikembalikan ke API, dan setiap peristiwa sensitif tercatat di tabel `audit_logs` (`/api/v1/system/audit-logs`).

Lihat [`SECURITY.md`](SECURITY.md), [`CHANGELOG.md`](CHANGELOG.md), dan [`CONTRIBUTING.md`](CONTRIBUTING.md) untuk detail lengkap.

---

## 📄 Lisensi

Dirilis di bawah lisensi **MIT** — lihat berkas [`LICENSE`](LICENSE). Bobot model eksternal seperti **VoxCPM 2** tunduk pada lisensinya masing-masing (`Apache-2.0`).
