<div align="center">

<img src="ove-logo.svg" alt="Overthinker Voice Engine (OVE) Official Logo" width="420" />

<h3><img src="ove-icon.svg" width="22" align="absmiddle" /> Brand Identity, Logo Philosophy &amp; Icon System</h3>

<p><a href="../../README.md">Kembali ke README</a> • <a href="../architecture/ARCHITECTURE.md">Architecture</a> • <a href="../index.html">Cloud Studio Portal</a></p>

</div>

---

## <img src="ove-icon.svg" width="20" align="absmiddle" /> Identitas &amp; Filosofi Logo

**Overthinker Voice Engine (OVE)** mengusung karakter visual **tenang, presisi, dan taktis** yang memadukan identitas ekosistem **Overthinker Studio** dengan rekayasa sinyal akustik modern.

### Filosofi Monogram Terpadu `OVE`

1. **Huruf `O` — Cincin Resonansi 5 Bar Simetris:**
   Cincin melingkar (`#10B981`) melambangkan arsitektur *local-first* yang utuh dan tertutup secara privasi. Lima bar gelombang vertikal yang simetris sempurna di tengah melambangkan keseimbangan frekuensi vokal yang natural dan bersih.
2. **Huruf `V` — Lembah Gelombang Dual-Wave (*Voice*):**
   Dua lapisan gelombang membentuk huruf `V` (`#10B981` &amp; `#34D399`) dengan simpul aksen `#F59E0B` di titik dasar, melambangkan dinamika intonasi suara manusia (*Voice Cloning* &amp; *Voice Direction*).
3. **Huruf `E` — Equalizer 3 Bar (*Engine*):**
   Tiga bar horizontal bersegmen dengan simpul puncak `#F59E0B` membentuk huruf `E`, melambangkan kontrol presisi mesin sintesis dan studio audio `48 kHz` (*Indonesian NLP*, *STFT DSP*, dan *Audio Composer*).

---

## <img src="icons/voice-direction.svg" width="20" align="absmiddle" /> Spesifikasi Palet Warna Resmi

| Peran Warna | Nama Token | Kode HEX | Penggunaan |
| :--- | :--- | :--- | :--- |
| **Primary Surface** | Tactical Navy | `#0F172A` | Latar utama kartu logo, kontainer ikon, dan dark mode |
| **Inner Panel** | Deep Slate | `#111C33` | Latar panel monogram `OVE` |
| **Hairline Border** | Midnight Border | `#1E293B` | Garis tepi halus kontainer SVG |
| **Brand Accent** | Electric Emerald | `#10B981` | Cincin `O`, gelombang utama `V`, spine &amp; bar `E` |
| **Secondary Accent** | Acoustic Mint | `#34D399` | Gelombang gema (*inner wave*) dan aksen harmoni |
| **Signal Peak** | Signal Amber | `#F59E0B` | Titik simpul puncak sinyal pada `O`, `V`, dan `E` |
| **Typography** | Mist White / Slate | `#F8FAFC` / `#94A3B8` | Wordmark utama dan subjudul teknis |

---

## <img src="icons/model-engine.svg" width="20" align="absmiddle" /> Varian Logo &amp; Ikon Resmi

| Pratinjau | Nama Berkas | Status &amp; Fungsi |
| :---: | :--- | :--- |
| <img src="ove-logo.svg" width="220" alt="OVE Official Horizontal Logo" /> | `docs/assets/ove-logo.svg` | **Logo Utama Horizontal (Resmi):** Header `README.md`, dokumentasi `docs/`, dan materi rilis. |
| <img src="ove-icon.svg" width="44" alt="OVE Official Icon with VE" /> | `docs/assets/ove-icon.svg` | **Ikon Resmi dengan `VE`:** Ikon aplikasi utama, favicon portal web, dan badge identitas `OVE`. |
| <img src="ove-icon-standalone.svg" width="44" alt="OVE Standalone O Icon" /> | `docs/assets/ove-icon-standalone.svg` | **Ikon Sekunder Tanpa `VE`:** Khusus ukuran mikro (`16px–20px`) di mana hanya simbol `O` 5-bar yang dibutuhkan. |

### Aturan Penggunaan &amp; Ekspor PNG
- **Clear Space:** Jaga jarak aman minimal `12px` (atau setara tinggi jari-jari cincin `O`) di sekeliling logo.
- **Ukuran Minimum:** Lebar minimum `120px` untuk `ove-logo.svg`, `24px` untuk `ove-icon.svg` (resmi dengan `VE`), dan `16px` untuk `ove-icon-standalone.svg` (tanpa `VE`).
- **Larangan:** Jangan meregangkan rasio aspek, mengganti warna putih pada `E`, menambahkan *drop shadow* neon, atau menaruh teks di atas garis gelombang.
- **Ekspor ke PNG (1024px):**
  ```bash
  inkscape docs/assets/ove-logo.svg --export-type=png --export-filename=ove-logo.png -w 1024
  inkscape docs/assets/ove-icon.svg --export-type=png --export-filename=ove-icon.png -w 1024
  ```

---

## <img src="icons/architecture.svg" width="20" align="absmiddle" /> Katalog Ikon Modul Overthinker Studio (`docs/assets/icons/`)

Seluruh ikon di bawah ini menggunakan kanvas `24x24` yang berdiri sendiri (*self-contained*, tanpa tautan eksternal maupun emoticon):

| Ikon | Berkas | Modul / Konteks Penggunaan |
| :---: | :--- | :--- |
| <img src="icons/voice-cloning.svg" width="24" /> | `icons/voice-cloning.svg` | Voice Cloning Core, analisis kualitas audio, &amp; consent |
| <img src="icons/voice-library.svg" width="24" /> | `icons/voice-library.svg` | Voice Library, pencarian profil, &amp; kompatibilitas model |
| <img src="icons/indonesian-nlp.svg" width="24" /> | `icons/indonesian-nlp.svg` | Indonesian NLP Engine (`id-ID`) normalisasi teks-ke-gelombang |
| <img src="icons/voice-direction.svg" width="24" /> | `icons/voice-direction.svg` | Voice Direction Engine, kontrol gaya, &amp; STFT DSP |
| <img src="icons/long-form.svg" width="24" /> | `icons/long-form.svg` | Long-Form Narration Studio &amp; segmentasi naskah |
| <img src="icons/audio-studio.svg" width="24" /> | `icons/audio-studio.svg` | Audio Production Studio, WaveSurfer.js, &amp; ekspor 48 kHz |
| <img src="icons/hybrid-cloud.svg" width="24" /> | `icons/hybrid-cloud.svg` | Hybrid Local-First &amp; Optional Cloud GPU Router |
| <img src="icons/benchmark.svg" width="24" /> | `icons/benchmark.svg` | Model Benchmark &amp; Fine-Tuning Dataset Preparation |
| <img src="icons/architecture.svg" width="24" /> | `icons/architecture.svg` | Arsitektur Model-Independent &amp; Skema Database |
| <img src="icons/api.svg" width="24" /> | `icons/api.svg` | Dokumentasi Kontrak API `/api/v1` |
| <img src="icons/security.svg" width="24" /> | `icons/security.svg` | Security, Privacy, Consent, &amp; Audit Trail |
| <img src="icons/terminal.svg" width="24" /> | `icons/terminal.svg` | Development Setup, CLI, &amp; Release Verification |
| <img src="icons/model-engine.svg" width="24" /> | `icons/model-engine.svg` | Neural Model Runtime &amp; VoxCPM 2 Adapter |
