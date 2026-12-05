<div align="center">

<img src="../assets/ove-logo.svg" alt="Overthinker Voice Engine (OVE) Logo" width="380" />

<h3><img src="../assets/icons/terminal.svg" width="20" align="absmiddle" /> Development &amp; QA Guide</h3>

<p><a href="../../README.md">Kembali ke README</a> • <a href="../architecture/ARCHITECTURE.md">Architecture</a> • <a href="../models/BENCHMARK_AND_FINETUNING.md">Benchmark</a></p>

</div>

---

## <img src="../assets/icons/terminal.svg" width="20" align="absmiddle" /> Prasyarat Lingkungan

- **Python 3.11+**
- **Node.js 22+** dan **npm**
- **Rust + Cargo** (diperlukan untuk kompilasi binary desktop Tauri 2 di `apps/desktop/src-tauri`)

## <img src="../assets/icons/model-engine.svg" width="20" align="absmiddle" /> Setup Lokal

1. Siapkan environment Python & dependensi:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -e "services/api[dev]"
   alembic -c database/alembic.ini upgrade head
   ```
2. Siapkan frontend monorepo:
   ```bash
   npm install
   npm run dev:web
   ```

## <img src="../assets/icons/security.svg" width="20" align="absmiddle" /> Perintah Verifikasi & Release Gate

Jalankan seluruh verifikasi sekaligus melalui:

```bash
bash scripts/release/verify_release.sh
```

Atau jalankan per komponen:
- **Format & Lint Python:** `.venv/bin/ruff format --check . && .venv/bin/ruff check .`
- **Static Typecheck Python:** `.venv/bin/mypy services/api/app services/inference-worker engines database scripts/benchmark/run_benchmark.py scripts/benchmark/prepare_dataset.py`
- **Backend & E2E Tests:** `.venv/bin/pytest -v`
- **Frontend Checks & Builds:** `npm run typecheck && npm run lint && npm test && npm run build:web && npm run build:desktop`
