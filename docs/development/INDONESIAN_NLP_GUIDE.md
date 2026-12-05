<div align="center">

<img src="../assets/ove-logo.svg" alt="Overthinker Voice Engine (OVE) Logo" width="380" />

<h3><img src="../assets/icons/indonesian-nlp.svg" width="20" align="absmiddle" /> Indonesian NLP Engine Guide</h3>

<p><a href="../../README.md">Kembali ke README</a> • <a href="../api/API_REFERENCE.md">API Reference</a> • <a href="../models/BENCHMARK_AND_FINETUNING.md">Benchmark</a></p>

</div>

---

## <img src="../assets/icons/indonesian-nlp.svg" width="20" align="absmiddle" /> Ringkasan

**Indonesian NLP Engine** di Overthinker Voice Engine (OVE) adalah sistem pra-pemrosesan bahasa Indonesia (`id-ID`) berarsitektur **12 modul** dan **pipeline 7 tahap** yang dioptimalkan khusus untuk Neural Text-to-Speech (TTS), memisahkan teks asli (`raw_text`) dari teks siap-baca (`final_tts_text`) dan instruksi prosodi (`ProsodyInstruction`).

## <img src="../assets/icons/voice-direction.svg" width="20" align="absmiddle" /> Arsitektur 12 Modul (`engines/indonesian-nlp/`)

1. **`text_cleaner.py` — Text Cleaner**: Normalisasi Unicode (NFKC), pembersihan kontrol/zero-width characters, dan normalisasi spasi serta tanda baca tanpa mengubah makna.
2. **`normalizer.py` — Indonesian Text Normalizer**: Orkestrator backward-compatible yang menggabungkan pembersihan, normalisasi angka/simbol, resolusi singkatan/akronim, serta segmentasi kalimat.
3. **`number_normalizer.py` — Number, Date & Currency Normalizer**: Angka bulat/desimal, Rupiah (`Rp150.000`, `Rp 1,5 juta`) & mata uang asing (`$50`, `EUR`), persentase, tanggal & waktu (`08.30 WIB`), nomor telepon (per digit), nomor identitas/kode, nomor versi (`v2.1.0`), satuan ukur (`km`, `kg`, `°C`), simbol matematika, dan angka Romawi.
4. **`abbreviation_resolver.py` — Abbreviation & Acronym Resolver**: Ekspansi singkatan umum (`dll.`, `tgl.`, `jl.`, `bpk.`, `pkl.`), gelar & sapaan (`Dr.` vs `dr.`, `S.Kom.`), dan akronim huruf kapital (`KPK`, `BMKG`, `TVRI`, `BPS`, `WIB`, `OVE`).
5. **`pronunciation_dict.py` — Pronunciation Dictionary**: Kamus pelafalan persisten (global & override per proyek `project_id`), variasi pelafalan, aturan konteks `context_before`/`context_after`, kategori, sumber, status verifikasi (`verified`/`draft`), serta impor/ekspor JSON & CSV.
6. **`g2p_id.py` — Grapheme-to-Phoneme (G2P)**: Pemetaan IPA Bahasa Indonesia asli (zero-dependency) untuk *e pepet* (`/ə/`) vs *e taling* (`/e/`), digraf (`ng`, `ny`, `sy`, `kh`), konsonan akhir, *glottal stop* (`/ʔ/` vs `/k/` pada kata serapan), serta silabifikasi.
7. **`context_resolver.py` — Context & Ambiguity Resolver**: Resolver berlapis 4 tingkat (override kamus terverifikasi -> aturan jendela konteks -> heuristik POS -> abstain bila keyakinan `< 0.65` dengan penandaan `needs_review=True`) untuk homograf seperti *apel*, *tahu*, *mental*, *teras*, *kecap*, *bisa*, *kali*.
8. **`foreign_resolver.py` — Foreign Language & Proper Name Resolver**: Proteksi nama diri (proper name), adaptasi fonetik terkurasi untuk istilah teknologi/asing umum (*framework* -> *fremwek*, *pipeline* -> *paiplain*), dan penandaan token asing tak dikenal dengan penjaga afiks `-ing` Indonesia.
9. **`segmentation.py` — Sentence & Breath-Friendly Segmentation**: Segmentasi kalimat yang melindungi singkatan dan desimal, serta pemecahan segmen panjang ramah-napas (*breath-friendly*) untuk narasi dokumenter/storytelling.
10. **`prosody_planner.py` — Prosody & Pause Planner**: 9 **Indonesian Content Profiles** (`documentary`, `cinematic_storytelling`, `movie_recap`, `news_journalism`, `educational`, `casual_conversation`, `formal_presentation`, `historical_narration`, `science_technology`) dengan struktur jeda dan penekanan terpisah dari teks asli.
11. **`tts_adapter.py` — TTS Text & Capability Adapter**: Pemetaan jujur (*capability adapter*) terhadap fitur yang benar-benar didukung masing-masing model (`voxcpm-2`, `fish-speech`) tanpa mengklaim kontrol intonasi yang tidak dimiliki model.
12. **`evaluation.py` — NLP Evaluation & Feedback**: Evaluator benchmark otomatis untuk akurasi normalisasi, pembacaan angka, resolusi homograf, pelafalan IPA, segmentasi, dan latensi (`avg` & `p95`).

## <img src="../assets/icons/indonesian-nlp.svg" width="20" align="absmiddle" /> Pipeline 7 Tahap & Integrasi TTS

```
Original Text (raw_text)
  -> 1. Text Cleaning (text_cleaner.py)
  -> 2. Text Normalization (number_normalizer.py + abbreviation_resolver.py)
  -> 3. Context & Ambiguity Resolution (context_resolver.py)
  -> 4. Pronunciation & Foreign Resolution (pronunciation_dict.py + foreign_resolver.py)
  -> 5. G2P Phoneme & Syllable Preview (g2p_id.py)
  -> 6. Prosody Planning & Breath-Friendly Segmentation (prosody_planner.py + segmentation.py)
  -> 7. Model-Specific TTS Adapter (tts_adapter.py)
  -> Audio Generation (services/inference-worker/scheduler/manager.py)
```

- **Pemisahan Teks Asli vs Teks TTS**: `GenerationJob.request_payload` menyimpan `raw_text` (naskah asli) dan `text` (`final_tts_text` yang dibacakan TTS), ditambah `nlp_metadata` (profil, G2P IPA, resolusi homograf, segmen adaptif).
- **Endpoint API**:
  - `GET /api/v1/nlp/profiles` — Daftar 9 profil narasi Bahasa Indonesia.
  - `POST /api/v1/nlp/inspect` — Inspeksi lengkap 7 tahap sebelum *generate* (dipakai di **Indonesian NLP Studio**).
  - `POST /api/v1/nlp/normalize` — Normalisasi cepat (backward-compatible).
  - `GET/POST/DELETE /api/v1/pronunciation`, `GET /api/v1/pronunciation/export`, `POST /api/v1/pronunciation/import` — Manajemen kamus persisten SQLite (`pronunciation_rules`).

## <img src="../assets/icons/voice-direction.svg" width="20" align="absmiddle" /> Audit `indo-g2p` & Pilihan Implementasi

- **`snowfluke/indo-g2p`**: Implementasi TypeScript/JS (lisensi MIT), tidak langsung kompatibel dengan runtime Python backend OVE tanpa Node bridge.
- **`Wikidepia/g2p-id`**: Lisensi MIT, namun mengandalkan `python-crfsuite` (membutuhkan kompilasi C++ di Windows/macOS dan instalasi via `git+https`).
- **`bookbot-kids/g2p_id`**: Lisensi Apache-2.0, namun menarik dependensi berat (BERT/LSTM).
- **Keputusan OVE**: Mengimplementasikan `g2p_id.py` murni Python (*zero-dependency*) sehingga instalasi lintas platform (macOS & Windows) tetap ringan, deterministik, dan bebas masalah kompilasi C++.

## <img src="../assets/icons/indonesian-nlp.svg" width="20" align="absmiddle" /> Benchmark Evaluasi (500 Kalimat)

Dataset baseline internal tersedia di `tests/fixtures/indonesian_nlp_eval_500.json` (500 kalimat: 100 angka & simbol, 100 homograf & konteks, 100 singkatan & akronim, 100 kata asing & nama khusus, 100 narasi panjang campuran).

Jalankan evaluasi via Python:

```bash
.venv/bin/python -c "from pathlib import Path; import sys; sys.path.insert(0, 'engines/indonesian-nlp'); from evaluation import run_nlp_evaluation; print(run_nlp_evaluation(Path('tests/fixtures/indonesian_nlp_eval_500.json')))"
```

## Keterbatasan yang Didokumentasikan

- **Disambiguasi Homograf Tanpa LLM**: `context_resolver.py` menggunakan aturan jendela konteks + heuristik POS agar latensi tetap sub-milidetik; kalimat yang sangat ambigu tanpa kata kunci konteks akan di-abstain (`needs_review=True`) untuk pemeriksaan manusia alih-alih menebak secara spekulatif.
- **Kontrol Prosodi Model TTS**: `voxcpm-2` dan `fish-speech` saat ini belum mendukung SSML penuh di tingkat fonem; oleh karena itu `tts_adapter.py` hanya meneruskan `native_style_prompt` dan jeda segmen yang benar-benar didukung oleh adapter masing-masing model.
- **Evaluasi Mendengarkan Manusia (*Human Listening*)**: Metrik *human listening evaluation* pada audio hasil sintesis tetap memerlukan uji dengar manual oleh operator pada **Indonesian NLP Studio**.
