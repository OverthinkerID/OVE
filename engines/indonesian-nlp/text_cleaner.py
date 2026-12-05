from __future__ import annotations

import re
import unicodedata
from dataclasses import asdict, dataclass, field

_URL_RE = re.compile(r"https?://[^\s<>()]+", re.IGNORECASE)
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+\b")
_EMOJI_RE = re.compile(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]+")


@dataclass(frozen=True)
class TextCleanerResult:
    original_text: str
    cleaned_text: str
    cleaning_mode: str = "standard"
    detected_urls: list[str] = field(default_factory=list)
    detected_emails: list[str] = field(default_factory=list)
    detected_emojis: list[str] = field(default_factory=list)
    copy_paste_artifacts: list[str] = field(default_factory=list)
    applied_rules: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


def validate_text_for_tts(text: str, max_chars: int = 350) -> tuple[str, list[str]]:
    warnings: list[str] = []
    stripped = text.strip()
    if not stripped:
        return "unknown", ["Input text is empty."]

    # Exclude valid email '@' and URLs from special-symbol warning
    without_urls = _URL_RE.sub(" ", text)
    without_emails = _EMAIL_RE.sub(" ", without_urls)
    if re.search(r"[#@{}[\]|\\]", without_emails):
        warnings.append("Text contains special symbols (#, @, {}, []) that may affect speech.")

    if len(stripped) > max_chars:
        warnings.append(
            f"Teks melebihi {max_chars} karakter; disarankan dibagi ke beberapa segmen "
            "agar prosodi tetap stabil."
        )
    return "id-ID", warnings


def clean_text(
    text: str,
    max_chars: int = 350,
    mode: str = "standard",
) -> TextCleanerResult:
    effective_mode = mode if mode in ("conservative", "standard") else "standard"
    original = text.strip()
    if not original:
        return TextCleanerResult(
            original_text=text,
            cleaned_text="",
            cleaning_mode=effective_mode,
            warnings=["Input text is empty."],
        )

    applied: list[str] = []
    artifacts: list[str] = []
    _, warnings = validate_text_for_tts(original, max_chars=max_chars)

    detected_urls = _URL_RE.findall(original)
    detected_emails = _EMAIL_RE.findall(original)
    detected_emojis = _EMOJI_RE.findall(original)

    if detected_urls:
        warnings.append(f"Detected {len(detected_urls)} URL(s) in input text.")
    if detected_emojis:
        warnings.append(f"Detected {len(detected_emojis)} emoji sequence(s) in input text.")

    working = unicodedata.normalize("NFKC", original)
    if working != original:
        applied.append("unicode_nfkc")

    # Detect and clean invisible / copy-paste artifacts
    if re.search(r"[\u200b\u200c\u200d\ufeff\xad\xa0]", working):
        artifacts.append("invisible_or_nbsp_chars")
    cleaned_zw = re.sub(r"[\u200b\u200c\u200d\ufeff\xad]", "", working).replace("\xa0", " ")
    if cleaned_zw != working:
        applied.append("zero_width_removed")
        working = cleaned_zw

    if re.search(r"[•▪▫◦]", working):
        artifacts.append("bullet_symbols")
        working = re.sub(r"[•▪▫◦]+\s*", "", working)
        applied.append("bullet_cleaned")

    if re.search(r"[ \t]{2,}|\r\n", working):
        artifacts.append("excessive_whitespace_or_crlf")
    working = working.replace("\r\n", "\n").replace("\r", "\n")

    # Normalize smart quotes
    working = (
        working.replace("\u201c", '"')
        .replace("\u201d", '"')
        .replace("\u2018", "'")
        .replace("\u2019", "'")
    )

    if effective_mode == "standard":
        # Collapse excessive punctuation
        if re.search(r"!{2,}|\?{2,}|\.{4,}|,{2,}", working):
            working = re.sub(r"!{2,}", "!", working)
            working = re.sub(r"\?{2,}", "?", working)
            working = re.sub(r"\.{4,}", "...", working)
            working = re.sub(r",{2,}", ",", working)
            applied.append("punctuation_collapsed")

        # Fix space before punctuation (e.g. "halo , dunia ." -> "halo, dunia.")
        fixed_punct = re.sub(r"\s+([.,!?;:])", r"\1", working)
        if fixed_punct != working:
            applied.append("punctuation_spacing_fixed")
            working = fixed_punct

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

    working = re.sub(r"[ \t]+", " ", working).strip()

    return TextCleanerResult(
        original_text=original,
        cleaned_text=working,
        cleaning_mode=effective_mode,
        detected_urls=detected_urls,
        detected_emails=detected_emails,
        detected_emojis=detected_emojis,
        copy_paste_artifacts=list(dict.fromkeys(artifacts)),
        applied_rules=list(dict.fromkeys(applied)),
        warnings=warnings,
    )
