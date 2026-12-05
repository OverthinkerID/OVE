<div align="center">

<img src="../assets/ove-logo.svg" alt="Overthinker Voice Engine (OVE) Logo" width="380" />

<h3><img src="../assets/icons/model-engine.svg" width="20" align="absmiddle" /> Model Installation Guide</h3>

<p><a href="../../README.md">Kembali ke README</a> • <a href="../architecture/ARCHITECTURE.md">Architecture</a> • <a href="BENCHMARK_AND_FINETUNING.md">Benchmark</a></p>

</div>

---

## <img src="../assets/icons/model-engine.svg" width="20" align="absmiddle" /> Model Baseline: VoxCPM 2

- **Repository Resmi:** `https://github.com/OpenBMB/VoxCPM`
- **Hugging Face Model ID:** `openbmb/VoxCPM2`
- **Lisensi:** Apache-2.0 (siap untuk penggunaan komersial)
- **Output Native:** WAV 48 kHz
- **Bahasa Didukung:** 30 bahasa termasuk Bahasa Indonesia (`id-ID`)
- **Estimasi Ukuran Bobot:** ~4.96 GB

## <img src="../assets/icons/terminal.svg" width="20" align="absmiddle" /> Kebutuhan Hardware

- **NVIDIA GPU (Direkomendasikan):** CUDA >= 12.0, >= 8 GB VRAM
- **Apple Silicon (M1/M2/M3/M4):** PyTorch >= 2.5 dengan backend MPS (>= 12 GB unified RAM direkomendasikan; Mac M1 16 GB didukung dengan *lazy single-model loading*)
- **Intel macOS (`x86_64`):** Tidak didukung oleh VoxCPM 2 / PyTorch >= 2.5
- **CPU Fallback:** Didukung (kecepatan lebih lambat dibandingkan GPU/MPS)

## <img src="../assets/icons/hybrid-cloud.svg" width="20" align="absmiddle" /> Langkah Instalasi Lokal

1. Buka menu **AI Engine Manager** di Overthinker Voice Engine lalu klik **Download & Verify** pada **VoxCPM 2**.
2. Atau panggil `POST /api/v1/engines/voxcpm-2/install` ke API lokal.
3. Bobot model disimpan secara lokal di `OVE-Data/models/voxcpm-2/` dan diverifikasi melalui `registry.json` sebelum dimuat ke memori.
