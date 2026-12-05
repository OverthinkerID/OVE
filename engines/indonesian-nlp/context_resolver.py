from __future__ import annotations

import re
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path

_THIS_DIR = str(Path(__file__).resolve().parent)
if _THIS_DIR not in sys.path:
    sys.path.insert(0, _THIS_DIR)

from pronunciation_dict import PronunciationDictionary  # noqa: E402


@dataclass(frozen=True)
class AmbiguousResolution:
    token: str
    position: int
    selected_sense: str
    ipa_hint: str
    tts_text: str
    confidence: float
    layer_used: str  # "human_override" | "contextual_rule" | "pos_heuristic" | "abstained"
    needs_review: bool
    reason: str

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass(frozen=True)
class ContextResolutionResult:
    original_text: str
    resolved_text: str
    resolutions: list[AmbiguousResolution] = field(default_factory=list)
    flagged_for_review: list[AmbiguousResolution] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass(frozen=True)
class _SenseRule:
    sense: str
    ipa_hint: str
    left_cues: tuple[str, ...] = ()
    right_cues: tuple[str, ...] = ()
    pos_left_cues: tuple[str, ...] = ()
    pos_right_cues: tuple[str, ...] = ()


_HOMOGRAPH_LEXICON: dict[str, list[_SenseRule]] = {
    "apel": [
        _SenseRule(
            sense="apel_buah",
            ipa_hint="a.pəl",
            left_cues=("buah", "jus", "makan", "beli", "potong", "kulit", "pohon", "manis"),
            right_cues=("merah", "hijau", "malang", "fuji", "segar", "manis", "busuk"),
            pos_left_cues=("sebuah", "dua", "tiga", "sekilo"),
        ),
        _SenseRule(
            sense="apel_upacara",
            ipa_hint="a.pel",
            left_cues=("upacara", "peserta", "mengikuti", "baris", "pemimpin", "jadwal"),
            right_cues=("pagi", "siang", "sore", "siaga", "akbar", "bendera", "pasukan"),
        ),
    ],
    "tahu": [
        _SenseRule(
            sense="tahu_mengerti",
            ipa_hint="ta.hu",
            left_cues=(
                "saya",
                "aku",
                "kamu",
                "dia",
                "kami",
                "kita",
                "mereka",
                "tidak",
                "tak",
                "belum",
                "ingin",
                "mau",
                "harus",
                "perlu",
                "sudah",
                "kurang",
            ),
            right_cues=("bahwa", "cara", "siapa", "apa", "kapan", "dimana", "diri", "sama"),
        ),
        _SenseRule(
            sense="tahu_makanan",
            ipa_hint="ta.hu",
            left_cues=(
                "makan",
                "beli",
                "goreng",
                "menjual",
                "membuat",
                "memasak",
                "penjual",
                "tukang",
                "adonan",
                "sayur",
                "seporsi",
            ),
            right_cues=("bulat", "goreng", "sumedang", "isi", "putih", "kuning", "tempe", "gejrot"),
        ),
    ],
    "mental": [
        _SenseRule(
            sense="mental_psikis",
            ipa_hint="men.tal",
            left_cues=(
                "kondisi",
                "kesehatan",
                "gangguan",
                "sakit",
                "kekuatan",
                "tekanan",
                "secara",
            ),
            right_cues=("baja", "juara", "sehat", "kuat", "lemah", "pasien", "masyarakat"),
        ),
        _SenseRule(
            sense="mental_terpental",
            ipa_hint="mən.tal",
            left_cues=("bola", "batu", "mobil", "peluru", "langsung", "ikut"),
            right_cues=("jauh", "keluar", "balik", "ke", "dari"),
        ),
    ],
    "teras": [
        _SenseRule(
            sense="teras_rumah",
            ipa_hint="te.ras",
            left_cues=("di", "ke", "dari", "kursi", "lantai", "atap", "duduk"),
            right_cues=("rumah", "depan", "belakang", "samping", "kantor", "kafe"),
        ),
        _SenseRule(
            sense="teras_inti",
            ipa_hint="tə.ras",
            left_cues=("pejabat", "staf", "perwira", "anggota", "kader", "pimpinan"),
            right_cues=("partai", "perusahaan", "pemerintah", "inti"),
        ),
    ],
    "kecap": [
        _SenseRule(
            sense="kecap_bumbu",
            ipa_hint="ke.tʃap",
            left_cues=("botol", "tuang", "tambah", "pakai", "merek", "sesendok"),
            right_cues=("manis", "asin", "ikan", "inggris", "hitam"),
        ),
        _SenseRule(
            sense="kecap_mulut",
            ipa_hint="kə.tʃap",
            left_cues=("suara", "gerakan", "satu"),
            right_cues=("mulut", "bibir", "lidah"),
        ),
    ],
    "bisa": [
        _SenseRule(
            sense="bisa_dapat",
            ipa_hint="bi.sa",
            left_cues=("tidak", "tak", "belum", "akan", "harus", "pasti", "dapat", "saya", "kita"),
            right_cues=("datang", "pergi", "bekerja", "dilakukan", "menjadi", "melihat"),
        ),
        _SenseRule(
            sense="bisa_racun",
            ipa_hint="bi.sa",
            left_cues=("mengandung", "penawar", "terkena", "semburan", "tetesan"),
            right_cues=("ular", "kalajengking", "kobra", "mematikan"),
        ),
    ],
    "kali": [
        _SenseRule(
            sense="kali_frekuensi",
            ipa_hint="ka.li",
            left_cues=("satu", "dua", "tiga", "empat", "lima", "banyak", "beberapa", "sekian"),
            right_cues=("ini", "itu", "pertama", "kedua", "terakhir", "lipat"),
        ),
        _SenseRule(
            sense="kali_sungai",
            ipa_hint="ka.li",
            left_cues=("di", "ke", "air", "pinggir", "tepi", "seberang", "bantaran"),
            right_cues=("ciliwung", "brantas", "besar", "meluap", "kotor", "jernih"),
        ),
    ],
    "serang": [
        _SenseRule(
            sense="serang_kota",
            ipa_hint="se.raŋ",
            left_cues=("kota", "kabupaten", "banten", "di", "ke", "dari", "menuju"),
            right_cues=("banten", "barat", "timur", "raya"),
        ),
        _SenseRule(
            sense="serang_aksi",
            ipa_hint="sə.raŋ",
            left_cues=("pasukan", "musuh", "akan", "mulai", "siap", "perintah"),
            right_cues=("balik", "mendadak", "markas", "benteng", "posisi"),
        ),
    ],
    "sedan": [
        _SenseRule(
            sense="sedan_mobil",
            ipa_hint="se.dan",
            left_cues=("mobil", "mengendarai", "membeli", "parkir", "unit"),
            right_cues=("hitam", "mewah", "baru", "putih", "klasik"),
        ),
        _SenseRule(
            sense="sedan_tangis",
            ipa_hint="sə.dan",
            left_cues=("isak", "suara", "terdengar", "menahan"),
            right_cues=("tangis", "pelan", "pilu", "sedih"),
        ),
    ],
}

_LOW_CONFIDENCE_THRESHOLD = 0.65


def resolve_context_and_ambiguity(
    text: str,
    *,
    dictionary: PronunciationDictionary | None = None,
    project_id: str | None = None,
) -> ContextResolutionResult:
    """
    Layered context resolver:
    1. Human correction / dictionary override (verified).
    2. Contextual window rules (left/right cues).
    3. POS/context heuristic cues.
    4. Low-confidence abstinence (preserve text & flag for review).
    """
    tokens = re.findall(r"\w+|\W+", text)
    word_positions = [i for i, tok in enumerate(tokens) if re.match(r"^\w+$", tok)]

    resolutions: list[AmbiguousResolution] = []
    flagged: list[AmbiguousResolution] = []

    for pos_idx, tok_idx in enumerate(word_positions):
        word = tokens[tok_idx]
        w_lower = word.lower()

        left_window = [
            tokens[word_positions[k]].lower() for k in range(max(0, pos_idx - 2), pos_idx)
        ]
        right_window = [
            tokens[word_positions[k]].lower()
            for k in range(pos_idx + 1, min(len(word_positions), pos_idx + 3))
        ]
        left_immediate = left_window[-1] if left_window else ""
        right_immediate = right_window[0] if right_window else ""

        # Layer 1: Human correction / dictionary override
        if dictionary is not None:
            override = dictionary.lookup(
                word,
                left_context=left_immediate,
                right_context=right_immediate,
                project_id=project_id,
                only_verified=True,
            )
            if override is not None:
                tokens[tok_idx] = override.replacement
                res_item = AmbiguousResolution(
                    token=word,
                    position=pos_idx,
                    selected_sense=f"override:{override.category}",
                    ipa_hint=override.replacement,
                    tts_text=override.replacement,
                    confidence=1.0,
                    layer_used="human_override",
                    needs_review=False,
                    reason="Verified dictionary override applied.",
                )
                resolutions.append(res_item)
                continue

        if w_lower not in _HOMOGRAPH_LEXICON:
            continue

        # Layer 2 & 3: Score contextual rules & POS/context heuristics
        rules = _HOMOGRAPH_LEXICON[w_lower]
        best_rule: _SenseRule | None = None
        best_score = 0.0
        best_layer = "abstained"
        matched_cues: list[str] = []

        scored_candidates: list[tuple[float, _SenseRule, list[str], str]] = []
        for rule in rules:
            score = 0.0
            cues: list[str] = []
            for lw in left_window:
                if lw in rule.left_cues:
                    score += 0.45
                    cues.append(f"left:{lw}")
                elif lw in rule.pos_left_cues:
                    score += 0.30
                    cues.append(f"pos_left:{lw}")
            for rw in right_window:
                if rw in rule.right_cues:
                    score += 0.45
                    cues.append(f"right:{rw}")
                elif rw in rule.pos_right_cues:
                    score += 0.30
                    cues.append(f"pos_right:{rw}")

            if left_immediate in rule.left_cues or right_immediate in rule.right_cues:
                score += 0.25

            score = min(0.98, score)
            layer = (
                "contextual_rule"
                if any(c.startswith(("left:", "right:")) for c in cues)
                else "pos_heuristic"
            )
            scored_candidates.append((score, rule, cues, layer))

        scored_candidates.sort(key=lambda item: item[0], reverse=True)
        best_score, best_rule, matched_cues, best_layer = scored_candidates[0]
        second_score = scored_candidates[1][0] if len(scored_candidates) > 1 else 0.0
        if second_score > 0.0 and abs(best_score - second_score) < 0.25:
            best_score = min(best_score, 0.5)

        # Check if multiple senses tie closely -> low confidence
        if best_score < _LOW_CONFIDENCE_THRESHOLD:
            abstained = AmbiguousResolution(
                token=word,
                position=pos_idx,
                selected_sense="ambiguous_unresolved",
                ipa_hint="",
                tts_text=word,
                confidence=round(best_score, 2),
                layer_used="abstained",
                needs_review=True,
                reason=(
                    "Low context confidence; original text preserved for human review."
                    if best_score == 0.0
                    else f"Confidence {best_score:.2f} below threshold {_LOW_CONFIDENCE_THRESHOLD}."
                ),
            )
            resolutions.append(abstained)
            flagged.append(abstained)
        else:
            resolved = AmbiguousResolution(
                token=word,
                position=pos_idx,
                selected_sense=best_rule.sense,
                ipa_hint=best_rule.ipa_hint,
                tts_text=word,
                confidence=round(best_score, 2),
                layer_used=best_layer,
                needs_review=False,
                reason=f"Matched cues: {', '.join(matched_cues)}",
            )
            resolutions.append(resolved)

    return ContextResolutionResult(
        original_text=text,
        resolved_text="".join(tokens),
        resolutions=resolutions,
        flagged_for_review=flagged,
    )
