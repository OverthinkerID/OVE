from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parents[2]
_ID_DIR = _REPO_ROOT / "engines" / "indonesian-nlp"
if str(_ID_DIR) not in sys.path:
    sys.path.insert(0, str(_ID_DIR))

from pipeline import run_indonesian_nlp_pipeline  # noqa: E402


def build_2500_cases() -> dict[str, Any]:
    cases: list[dict[str, Any]] = []
    idx = 0

    def _add(category: str, text: str, **extra: Any) -> None:
        nonlocal idx
        idx += 1
        res = run_indonesian_nlp_pipeline(text)
        cases.append(
            {
                "id": f"olie-{idx:04d}",
                "category": category,
                "input_text": text,
                "expected_normalized_text": res.final_tts_text,
                **extra,
            }
        )

    # 1. 500 angka, tanggal, mata uang, dan simbol
    for i in range(500):
        variant = i % 5
        if variant == 0:
            _add(
                "numbers_symbols",
                f"Harga paket ke-{1 + (i % 9)} sebesar Rp{(10 + i) * 1000:,}.".replace(",", "."),
            )
        elif variant == 1:
            _add(
                "numbers_symbols", f"Pada 12/04/{2020 + (i % 8)}, pertumbuhan naik {1 + (i % 40)}%."
            )
        elif variant == 2:
            _add(
                "numbers_symbols",
                f"Rapat berlangsung pukul 0{1 + (i % 8)}.30 WIB dengan berat {2 + (i % 20)} kg.",
            )
        elif variant == 3:
            _add(
                "numbers_symbols",
                f"Sebanyak {1 + (i % 3)}/4 bagian memiliki skor 12,{(i % 9) + 1}.",
            )
        else:
            _add("numbers_symbols", f"Nilai {10 + i} + {5 + (i % 10)} = {15 + i + (i % 10)}.")

    # 2. 300 homograf dan konteks
    homo_templates = [
        ("Saya makan apel merah yang segar.", "apel_buah"),
        ("Peserta mengikuti apel pagi di lapangan.", "apel_upacara"),
        ("Saya tahu cara menyelesaikan masalah ini.", "tahu_mengerti"),
        ("Ibu membeli tahu bulat di pasar.", "tahu_makanan"),
        ("Kondisi kesehatan mental pasien membaik.", "mental_psikis"),
        ("Bola itu langsung mental keluar lapangan.", "mental_terpental"),
        ("Kami duduk di teras rumah sore ini.", "teras_rumah"),
        ("Pejabat teras perusahaan menghadiri rapat.", "teras_inti"),
        ("Kami berangkat menuju Kota Serang pagi ini.", "serang_kota"),
        ("Pasukan musuh siap serang markas pertahanan.", "serang_aksi"),
    ]
    for i in range(300):
        tmpl, sense = homo_templates[i % len(homo_templates)]
        _add("homographs_context", tmpl, expected_sense=sense)

    # 3. 300 singkatan dan akronim
    abbr_templates = [
        "Dr. Andi meninjau lokasi di Jl. Sudirman No. 12.",
        "Prof. Budi menyampaikan riset dll. kepada tim OVE.",
        "Tim K3LH dan SDM bekerja dari Jakarta Pusat.",
        "Laporan tgl. 15 Januari dikirim ke bagian keuangan.",
        "Mahasiswa membaca Bab IV tentang energi terbarukan.",
    ]
    for i in range(300):
        _add("abbreviations_acronyms", abbr_templates[i % len(abbr_templates)])

    # 4. 300 nama asing dan istilah teknis
    foreign_templates = [
        "Layanan cloud dan software berjalan stabil.",
        "Tim Bruce Wayne menyiapkan server backup malam ini.",
        "Pembaruan database dan workflow selesai tepat waktu.",
        "Kirimkan feedback ke halo@overthinker.studio segera.",
        "Versi v0.3.0 meningkatkan stabilitas sistem.",
    ]
    for i in range(300):
        _add("foreign_technical", foreign_templates[i % len(foreign_templates)])

    # 5. 300 fonetik dan diftong
    phon_templates = [
        ("Anak pandai membaca di tepi pulau.", "aɪ̯"),
        ("Sore itu bebek makan tempe di dekat meja.", "ə"),
        ("Syarat khusus nyanyi di aula harus jelas.", "ʃ"),
        ("Bapak membawa harimau mainan ke rumah.", "ʔ"),
        ("Nelayan berlayar di laut bersama angin.", "a.ut"),
    ]
    for i in range(300):
        tmpl, ipa_sub = phon_templates[i % len(phon_templates)]
        _add("phonetics_diphthongs", tmpl, expected_ipa_contains=ipa_sub)

    # 6. 300 kalimat panjang dan prosodi
    long_templates = [
        ("Pada pagi hari, tim riset tiba di lokasi. Setelah itu, mereka menyusun laporan.", 2),
        ("Apakah proyek ini siap diluncurkan? Ya, seluruh pengujian telah selesai!", 2),
        ("Sejak tahun 2024, sistem ini terus berkembang. Kini hasilnya sangat stabil.", 2),
    ]
    for i in range(300):
        tmpl, seg_cnt = long_templates[i % len(long_templates)]
        _add("long_form_prosody", tmpl, expected_segments=seg_cnt)

    # 7. 300 campuran bahasa
    mixed_templates = [
        "Kami melakukan meeting online untuk membahas update dashboard.",
        "Sistem streaming audio membutuhkan server dan browser modern.",
        "Proses download dan upload berjalan otomatis di cloud.",
    ]
    for i in range(300):
        _add("mixed_language", mixed_templates[i % len(mixed_templates)])

    # 8. 200 variasi gaya dan regional
    style_templates = [
        "Hadirin yang terhormat, selamat pagi Bapak dan Ibu sekalian.",
        "Pemirsa, wartawan kami melaporkan konferensi pers terkini.",
        "Eh guys, gue lagi ngobrol santai banget nih tentang audio.",
        "Pada abad kesembilan belas, arsip sejarah mencatat peristiwa penting.",
    ]
    for i in range(200):
        _add("style_regional", style_templates[i % len(style_templates)])

    return {
        "schema_version": "olie-eval-1.0",
        "total_cases": len(cases),
        "cases": cases,
    }


if __name__ == "__main__":
    out = _REPO_ROOT / "tests" / "fixtures" / "olie_eval_2500.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    payload = build_2500_cases()
    out.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Generated {payload['total_cases']} cases -> {out}")
