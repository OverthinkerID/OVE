<div align="center">

<img src="../assets/ove-logo.svg" alt="Overthinker Voice Engine (OVE) Logo" width="380" />

<h3><img src="../assets/icons/api.svg" width="20" align="absmiddle" /> API Reference (<code>/api/v1</code>)</h3>

<p><a href="../../README.md">Kembali ke README</a> • <a href="../architecture/ARCHITECTURE.md">Architecture</a> • <a href="../development/INDONESIAN_NLP_GUIDE.md">Indonesian NLP</a></p>

</div>

---

## <img src="../assets/icons/api.svg" width="20" align="absmiddle" /> Format Error Terstandar

Seluruh endpoint mengembalikan payload error terstruktur beserta `X-Request-ID`:

```json
{
  "error": {
    "code": "NOT_FOUND",
    "message": "Project '...' was not found.",
    "details": {},
    "request_id": "uuid"
  }
}
```

## <img src="../assets/icons/terminal.svg" width="20" align="absmiddle" /> Daftar Endpoint Aktif (Fase 01–12)

### Sistem & Audit
- `GET /health` — Liveness probe backend
- `GET /api/v1/system/status` — Status hardware, storage `OVE-Data`, dan koneksi database
- `GET /api/v1/system/audit-logs` — Riwayat audit log keamanan & privasi

### Model & Runtime
- `GET /api/v1/engines` — Daftar adapter model terdaftar dan status instalasi
- `POST /api/v1/engines/{slug}/install` — Unduh & verifikasi model (`openbmb/VoxCPM2`)
- `POST /api/v1/engines/{slug}/load` | `POST /api/v1/engines/{slug}/unload` — Muat/lepas model pada CUDA, MPS, atau CPU

### Voice Cloning, Library & Consent
- `POST /api/v1/voices/analyze` — Analisis kualitas audio referensi (SNR, clipping, silence)
- `GET /api/v1/voices` | `POST /api/v1/voices` — Daftar (dengan filter `q`, `language`, `category`) & pembuatan profil suara
- `GET /api/v1/voices/{id}` | `PATCH /api/v1/voices/{id}` | `DELETE /api/v1/voices/{id}` — Detail, sunting, dan hapus bersih profil suara
- `PATCH /api/v1/voices/{id}/consent` — Perbarui atau cabut izin pembicara (`authorized` / `revoked`)
- `GET /api/v1/voices/{id}/reference` | `POST /api/v1/voices/{id}/preview` — Unduh WAV referensi & pratinjau suara

### Indonesian NLP, Direction & Presets
- `POST /api/v1/nlp/normalize` — Normalisasi teks Bahasa Indonesia (`id-ID`)
- `GET /api/v1/pronunciation` | `POST /api/v1/pronunciation` | `DELETE /api/v1/pronunciation/{id}` — Kamus pelafalan kustom
- `POST /api/v1/direction/validate` — Rencana kontrol gaya native vs. post-processing DSP
- `GET /api/v1/presets` | `POST /api/v1/presets` — Daftar preset sistem & pembuatan preset kustom

### Proyek, Narasi Panjang & Studio Audio
- `GET /api/v1/projects` | `POST /api/v1/projects` | `GET /api/v1/projects/{id}` — Manajemen proyek narasi
- `POST /api/v1/projects/{id}/scripts` | `GET /api/v1/scripts/{id}` | `PATCH /api/v1/segments/{id}` — Pemecahan & penyuntingan segmen naskah
- `POST /api/v1/segments/{id}/generate` | `POST /api/v1/scripts/{id}/generate` | `POST /api/v1/scripts/{id}/recover` | `POST /api/v1/scripts/{id}/merge`
- `POST /api/v1/generations` | `GET /api/v1/jobs/{id}` | `POST /api/v1/jobs/{id}/cancel` | `POST /api/v1/jobs/{id}/retry`
- `GET /api/v1/audio` | `GET /api/v1/audio/{id}` | `GET /api/v1/audio/{id}/file` | `POST /api/v1/audio/{id}/edit` | `POST /api/v1/audio/merge`

### Hybrid Cloud Infrastructure
- `GET /api/v1/infrastructure/config` | `PUT /api/v1/infrastructure/config` — Pengaturan mode `local_only` & endpoint GPU opsional
- `POST /api/v1/infrastructure/cloud/test` — Uji konektivitas endpoint cloud GPU
