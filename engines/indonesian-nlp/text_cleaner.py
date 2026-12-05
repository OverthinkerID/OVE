from __future__ import annotations

import re
import unicodedata
from dataclasses import asdict, dataclass, field


@dataclass(frozen=True)
class TextCleanerResult:
    original_text: str
    cleaned_text: str
    applied_rules: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


def validate_text_for_tts(text: str, max_chars: int = 350) -> tuple[str, list[str]]:
    warnings: list[str] = []
    stripped = text.strip()
    if not stripped:
        return "unknown", ["Input text is empty."]

    # Exclude valid email '@' from special-symbol warning
    without_emails = re.sub(
        r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+\b",
        " ",
        text,
    )
    if re.search(r"[#@{}[\]|\\]", without_emails):
        warnings.append("Text contains special symbols (#, @, {}, []) that may affect speech.")

    if len(stripped) > max_chars:
        warnings.append(
            f"Teks melebihi {max_chars} karakter; disarankan dibagi ke beberapa segmen "
            "agar prosodi tetap stabil."
        )
    return "id-ID", warnings


def clean_text(text: str, max_chars: int = 350) -> TextCleanerResult:
    original = text.strip()
    if not original:
        return TextCleanerResult(
            original_text=text,
            cleaned_text="",
            warnings=["Input text is empty."],
        )

    applied: list[str] = []
    _, warnings = validate_text_for_tts(original, max_chars=max_chars)

    working = unicodedata.normalize("NFKC", original)
    if working != original:
        applied.append("unicode_nfkc")

    # Remove invisible zero-width characters
    cleaned_zw = re.sub(r"[\u200b\u200c\u200d\ufeff]", "", working)
    if cleaned_zw != working:
        applied.append("zero_width_removed")
        working = cleaned_zw

    # Normalize smart quotes
    working = (
        working.replace("\u201c", '"')
        .replace("\u201d", '"')
        .replace("\u2018", "'")
        .replace("\u2019", "'")
    )

    # Preserve numeric/time ranges using en-dash before converting prose dashes to pauses
    working = re.sub(r"(?<=\d)\s*–\s*(?=\d)", "-", working)
    if "—" in working or "–" in working:
        working = working.replace("—", ", ").replace("–", ", ")
        applied.append("dash_to_pause")

    if re.search(r"\[(?:jedah|pause)\s*=\s*\d+\s*ms\]", working, re.IGNORECASE):
        working = re.sub(
            r"\s*\[(?:jedah|pause)\s*=\s*\d+\s*ms\]\s*",
            ", ",
            working,
            flags=re.IGNORECASE,
        )
        applied.append("inline_pause")

    # Collapse excessive punctuation
    if re.search(r"!{2,}|\?{2,}|\.{4,}", working):
        working = re.sub(r"!{2,}", "!", working)
        working = re.sub(r"\?{2,}", "?", working)
        working = re.sub(r"\.{4,}", "...", working)
        applied.append("punctuation_collapsed")

    working = re.sub(r"[ \t]+", " ", working).strip()

    return TextCleanerResult(
        original_text=original,
        cleaned_text=working,
        applied_rules=list(dict.fromkeys(applied)),
        warnings=warnings,
    )
