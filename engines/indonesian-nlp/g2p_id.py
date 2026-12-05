from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field

# Curated E-taling (/e/) words where 'e' is NOT schwa (/ə/)
_E_TALING_WORDS: set[str] = {
    "bebek",
    "leher",
    "meja",
    "enak",
    "sore",
    "merdeka",
    "nenek",
    "kakek",
    "merah",
    "hebat",
    "televisi",
    "telepon",
    "meteor",
    "metode",
    "ekonomi",
    "energi",
    "es",
    "teks",
    "sistem",
    "proses",
    "modern",
    "presiden",
    "keju",
    "kafe",
    "sate",
    "tempe",
    "lele",
    "gede",
    "oke",
    "kode",
    "mode",
    "role",
    "rekan",
    "sewa",
    "bela",
    "beda",
    "peta",
    "mewah",
    "lewat",
    "sehat",
    "hemat",
    "tewas",
    "ekspor",
    "impor",
    "esok",
    "besok",
}

# Curated E-pepet (/ə/) root words
_E_PEPET_WORDS: set[str] = {
    "benar",
    "empat",
    "enam",
    "delapan",
    "sembilan",
    "sepuluh",
    "senang",
    "sedih",
    "kerja",
    "pergi",
    "tempat",
    "cepat",
    "dekat",
    "gelap",
    "keras",
    "lembut",
    "pesan",
    "segar",
    "teman",
    "tentu",
    "tengah",
    "besar",
    "kecil",
    "berat",
    "ringan",
    "pedas",
    "panas",
    "dingin",
    "belum",
    "sudah",
    "dengan",
    "sekarang",
    "kemarin",
    "mengapa",
    "berapa",
    "sepeda",
    "menteri",
    "negeri",
    "semua",
    "selalu",
    "sering",
    "pernah",
    "tetap",
    "tepat",
    "jelas",
    "lepas",
    "kelas",
    "gelas",
    "beras",
    "emas",
}

# Loanwords ending in -k that retain /k/ instead of glottal stop /ʔ/
_FINAL_K_KEEP_WORDS: set[str] = {
    "bank",
    "musik",
    "fisik",
    "topik",
    "publik",
    "kritik",
    "elektronik",
    "teknik",
    "plastik",
    "republik",
    "klasik",
    "praktik",
    "logik",
    "logika",
    "etnik",
    "klinik",
    "unik",
    "statistik",
    "politik",
    "atletik",
    "mekanik",
    "komik",
    "teks",
    "kompleks",
    "konteks",
    "stok",
    "blok",
    "syok",
    "truk",
    "cek",
    "klik",
}

_PEPET_PREFIXES = (
    "meng",
    "meny",
    "peng",
    "peny",
    "mem",
    "men",
    "pem",
    "pen",
    "ber",
    "per",
    "ter",
    "be",
    "ke",
    "me",
    "pe",
    "se",
    "te",
)

_VOWELS = set("aiueo")
_DIPHTHONG_MAP: dict[str, str] = {
    "ai": "aɪ̯",
    "au": "aʊ̯",
    "oi": "ɔɪ̯",
    "ei": "eɪ̯",
}
_NON_DIPHTHONG_HIATUS_WORDS: set[str] = {
    "air",
    "lain",
    "main",
    "kain",
    "sains",
    "mau",
    "bau",
    "daun",
    "laut",
    "jauh",
    "tahun",
    "poin",
    "koin",
    "egois",
    "heroik",
}


@dataclass(frozen=True)
class G2PWordResult:
    word: str
    syllables: list[str]
    ipa: str
    e_vowel_type: str
    has_glottal_stop: bool
    diphthongs: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass(frozen=True)
class G2PResult:
    original_text: str
    ipa_text: str
    syllable_text: str
    words: list[G2PWordResult] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


def _tokenize_graphemes(word: str, *, allow_diphthong: bool = True) -> list[str]:
    """Tokenizes Indonesian word preserving ng, ny, sy, kh digraphs and trailing diphthongs."""
    w = word.lower()
    units: list[str] = []
    i = 0
    while i < len(w):
        if i + 1 < len(w) and w[i : i + 2] in ("ng", "ny", "sy", "kh"):
            units.append(w[i : i + 2])
            i += 2
        elif allow_diphthong and i + 2 == len(w) and w[i : i + 2] in _DIPHTHONG_MAP:
            units.append(w[i : i + 2])
            i += 2
        else:
            units.append(w[i])
            i += 1
    return units


def syllabify_indonesian(word: str) -> list[str]:
    """Splits an Indonesian word into syllables respecting digraphs and diphthongs."""
    clean = re.sub(r"[^a-zA-Z]", "", word).lower()
    if not clean:
        return []
    allow_diph = clean not in _NON_DIPHTHONG_HIATUS_WORDS
    units = _tokenize_graphemes(clean, allow_diphthong=allow_diph)
    vowel_positions = [idx for idx, u in enumerate(units) if u in _VOWELS or u in _DIPHTHONG_MAP]
    if len(vowel_positions) <= 1:
        return [clean]

    syllables: list[str] = []
    start = 0
    for idx in range(len(vowel_positions) - 1):
        v1 = vowel_positions[idx]
        v2 = vowel_positions[idx + 1]
        consonants_between = v2 - v1 - 1
        if consonants_between == 0:
            split_at = v1 + 1
        elif consonants_between == 1:
            split_at = v1 + 1
        else:
            # Keep last consonant as onset of next syllable (V.KV / VK.KV)
            split_at = v2 - 1
        syllables.append("".join(units[start:split_at]))
        start = split_at
    syllables.append("".join(units[start:]))
    return [s for s in syllables if s]


def _resolve_e_phoneme(word: str, syl_idx: int, total_syls: int, syl: str) -> str:
    w = word.lower()
    if w in _E_TALING_WORDS:
        return "e"
    if w in _E_PEPET_WORDS:
        return "ə"
    if syl_idx == 0 and any(
        w.startswith(pref) and len(w) > len(pref) + 2 for pref in _PEPET_PREFIXES
    ):
        return "ə"
    # Open final syllable -e (like kafe, sate, sore) tends to be /e/
    if syl_idx == total_syls - 1 and syl.endswith("e"):
        return "e"
    # Default unstressed first-syllable 'e' before single onset tends to /ə/
    if syl_idx == 0 and total_syls >= 2:
        return "ə"
    return "e"


def word_to_phonemes(word: str) -> G2PWordResult:
    clean = re.sub(r"[^a-zA-Z]", "", word).lower()
    if not clean:
        return G2PWordResult(
            word=word,
            syllables=[],
            ipa=word,
            e_vowel_type="none",
            has_glottal_stop=False,
        )

    allow_diph = clean not in _NON_DIPHTHONG_HIATUS_WORDS
    syllables = syllabify_indonesian(clean)
    has_glottal = clean.endswith("k") and len(clean) >= 3 and clean not in _FINAL_K_KEEP_WORDS

    ipa_syllables: list[str] = []
    e_types: set[str] = set()
    found_diphthongs: list[str] = []

    for s_idx, syl in enumerate(syllables):
        is_last_syl = s_idx == len(syllables) - 1
        units = _tokenize_graphemes(syl, allow_diphthong=(allow_diph and is_last_syl))
        out_units: list[str] = []
        for u_idx, u in enumerate(units):
            is_final_unit = is_last_syl and u_idx == len(units) - 1
            if u in _DIPHTHONG_MAP:
                found_diphthongs.append(u)
                out_units.append(_DIPHTHONG_MAP[u])
            elif u == "ng":
                out_units.append("ŋ")
            elif u == "ny":
                out_units.append("ɲ")
            elif u == "sy":
                out_units.append("ʃ")
            elif u == "kh":
                out_units.append("x")
            elif u == "j":
                out_units.append("dʒ")
            elif u == "y":
                out_units.append("j")
            elif u == "c":
                out_units.append("tʃ")
            elif u == "k" and is_final_unit and has_glottal:
                out_units.append("ʔ")
            elif u == "e":
                ph = _resolve_e_phoneme(clean, s_idx, len(syllables), syl)
                e_types.add("pepet" if ph == "ə" else "taling")
                out_units.append(ph)
            else:
                out_units.append(u)
        ipa_syllables.append("".join(out_units))

    if not e_types:
        e_type = "none"
    elif len(e_types) == 1:
        e_type = next(iter(e_types))
    else:
        e_type = "mixed"

    return G2PWordResult(
        word=clean,
        syllables=syllables,
        ipa=".".join(ipa_syllables),
        e_vowel_type=e_type,
        has_glottal_stop=has_glottal,
        diphthongs=found_diphthongs,
    )


def text_to_phonemes(text: str) -> G2PResult:
    tokens = re.findall(r"[A-Za-z]+|[^A-Za-z]+", text)
    ipa_parts: list[str] = []
    syl_parts: list[str] = []
    words: list[G2PWordResult] = []

    for tok in tokens:
        if re.fullmatch(r"[A-Za-z]+", tok):
            res = word_to_phonemes(tok)
            words.append(res)
            ipa_parts.append(res.ipa)
            syl_parts.append("-".join(res.syllables) if res.syllables else tok)
        else:
            ipa_parts.append(tok)
            syl_parts.append(tok)

    return G2PResult(
        original_text=text,
        ipa_text="".join(ipa_parts),
        syllable_text="".join(syl_parts),
        words=words,
    )
