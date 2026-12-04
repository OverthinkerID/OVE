# Indonesian NLP Engine Guide

`engines/indonesian-nlp/normalizer.py` provides context-aware Indonesian (`id-ID`) text preprocessing prior to neural TTS synthesis.

## Capabilities

- **Numbers & Decimals:** Converts integers (`150.000` -> `seratus lima puluh ribu`) and decimals (`3.14` -> `tiga koma satu empat`).
- **Currency:** Normalizes `Rp150.000` -> `seratus lima puluh ribu rupiah`, `Rp 1,5 juta` -> `satu koma lima juta rupiah`, and USD (`$50`).
- **Dates & Time:** Normalizes `17 Agustus 1945`, `17-08-1945`, and `08.30 WIB` / `WITA` / `WIT`.
- **Abbreviations & Acronyms:** Expands common Indonesian abbreviations (`dll.`, `tgl.`, `jl.`) and uppercase whole-word acronyms (`DPR`, `TNI`, `BMKG`).
- **Context-Aware Safety:** Preserves phone numbers (`0812-3456-7890`), identification numbers (`NIK`, `NIP`, 10+ digit IDs), and decimals as digit/decimal readings rather than currency or years.
- **Custom Dictionary:** Merges persistent `pronunciation_rules` from SQLite via `GET/POST/DELETE /api/v1/pronunciation` and `POST /api/v1/nlp/normalize`.
