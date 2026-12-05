from __future__ import annotations

import importlib.util
import re
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path

_ID_DIR = Path(__file__).resolve().parents[3] / "indonesian-nlp"
_SPEC = importlib.util.spec_from_file_location("ove_id_prosody", _ID_DIR / "prosody_planner.py")
assert _SPEC is not None and _SPEC.loader is not None
_PROSODY = sys.modules.get("ove_id_prosody") or importlib.util.module_from_spec(_SPEC)
if "ove_id_prosody" not in sys.modules:
    sys.modules["ove_id_prosody"] = _PROSODY
    _SPEC.loader.exec_module(_PROSODY)

CONTENT_PROFILES = _PROSODY.CONTENT_PROFILES
get_content_profile = _PROSODY.get_content_profile

_STYLE_KEYWORDS: dict[str, tuple[str, ...]] = {
    "news_journalism": (
        "dilaporkan",
        "wartawan",
        "redaksi",
        "breaking",
        "konferensi pers",
        "juru bicara",
        "pemirsa",
        "terkini",
    ),
    "casual_conversation": (
        "gue",
        "gw",
        "aku",
        "kamu",
        "nih",
        "dong",
        "sih",
        "banget",
        "ngobrol",
        "guys",
    ),
    "educational": (
        "mari kita pelajari",
        "penjelasan",
        "definisi",
        "langkah",
        "contohnya",
        "konsep",
        "rumus",
        "pelajaran",
    ),
    "historical_narration": (
        "abad",
        "sejarah",
        "kerajaan",
        "zaman",
        "kolonial",
        "kemerdekaan",
        "arsip",
        "masa lalu",
    ),
    "science_technology": (
        "algoritma",
        "neural",
        "server",
        "quantum",
        "eksperimen",
        "penelitian",
        "teknologi",
        "dataset",
        "ai",
    ),
    "formal_presentation": (
        "hadirin",
        "yang terhormat",
        "selamat pagi",
        "bapak dan ibu",
        "kesimpulan",
        "rekomendasi",
    ),
    "movie_recap": (
        "adegan",
        "karakter",
        "film",
        "plot",
        "akhirnya",
        "ternyata",
        "spoiler",
    ),
    "cinematic_storytelling": (
        "malam itu",
        "bayangan",
        "sunyi",
        "ketika",
        "perlahan",
        "takdir",
        "bisikan",
    ),
}


@dataclass(frozen=True)
class StyleDetectionResult:
    detected_profile_id: str
    label: str
    delivery_style: str
    confidence: float
    matched_cues: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


def detect_language_style(text: str) -> StyleDetectionResult:
    """Detect Indonesian script style without altering or rewriting any facts."""
    lower = text.lower()
    best_id = "documentary"
    best_cues: list[str] = []

    for profile_id, cues in _STYLE_KEYWORDS.items():
        matched = [c for c in cues if re.search(rf"\b{re.escape(c)}\b", lower)]
        if len(matched) > len(best_cues):
            best_id = profile_id
            best_cues = matched

    profile = get_content_profile(best_id)
    confidence = 0.55 if not best_cues else min(0.95, 0.65 + 0.1 * len(best_cues))
    return StyleDetectionResult(
        detected_profile_id=profile.id,
        label=profile.label,
        delivery_style=profile.delivery_style,
        confidence=round(confidence, 2),
        matched_cues=best_cues,
    )
