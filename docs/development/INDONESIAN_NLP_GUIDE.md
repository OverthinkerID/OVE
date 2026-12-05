<div align="center">

<img src="../assets/ove-logo.svg" alt="Overthinker Voice Engine (OVE) Logo" width="380" />

<h3><img src="../assets/icons/indonesian-nlp.svg" width="20" align="absmiddle" /> Indonesian NLP Engine Guide</h3>

<p><a href="../../README.md">Kembali ke README</a> • <a href="../api/API_REFERENCE.md">API Reference</a> • <a href="../models/BENCHMARK_AND_FINETUNING.md">Benchmark</a></p>

</div>

---

## <img src="../assets/icons/indonesian-nlp.svg" width="20" align="absmiddle" /> Ringkasan

`engines/indonesian-nlp/normalizer.py` menyediakan pra-pemrosesan teks Bahasa Indonesia (`id-ID`) yang deterministik dan sadar konteks sebelum sintesis suara neural dijalankan.

## <img src="../assets/icons/voice-direction.svg" width="20" align="absmiddle" /> Kemampuan Normalisasi

- **Angka & Desimal:** Mengubah bilangan bulat (`150.000` -> `seratus lima puluh ribu`) dan desimal (`3.14` -> `tiga koma satu empat`).
- **Mata Uang:** Menormalisasi `Rp150.000` -> `seratus lima puluh ribu rupiah`, `Rp 1,5 juta` -> `satu koma lima juta rupiah`, serta dolar (`$50`).
- **Tanggal & Waktu:** Menormalisasi `17 Agustus 1945`, `17-08-1945`, serta penanda waktu `08.30 WIB` / `WITA` / `WIT`.
- **Singkatan & Akronim:** Menguraikan singkatan umum (`dll.`, `tgl.`, `jl.`) dan akronim huruf kapital (`JLA`, `GCPD`, `DCEU`).
- **Context-Aware Guards:** Menjaga nomor telepon (`0812-3456-7890`), nomor identitas (`NIK`, `NIP`, ID >= 10 digit), dan angka desimal agar tidak keliru dibaca sebagai nominal uang atau tahun.
- **Kamus Kustom Persisten:** Menggabungkan aturan dari tabel SQLite `pronunciation_rules` melalui `GET/POST/DELETE /api/v1/pronunciation` dan `POST /api/v1/nlp/normalize`.
