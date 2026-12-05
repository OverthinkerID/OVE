from __future__ import annotations

import re
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path

_THIS_DIR = str(Path(__file__).resolve().parent)
if _THIS_DIR not in sys.path:
    sys.path.insert(0, _THIS_DIR)

from abbreviation_resolver import resolve_abbreviations_and_acronyms  # noqa: E402
from config import (  # noqa: E402
    DEFAULT_ABBREVIATIONS,
    DEFAULT_ACRONYMS,
    DEFAULT_FOREIGN_TERMS,
    PROTECTED_ABBR_FOR_SENTENCE_SPLIT,
    NLPConfig,
)
from number_normalizer import (  # noqa: E402
    decimal_to_indonesian,
    digits_to_indonesian,
    normalize_all_numbers,
    number_to_indonesian,
)
from text_cleaner import clean_text, validate_text_for_tts  # noqa: E402

__all__ = [
    "DEFAULT_ABBREVIATIONS",
    "DEFAULT_ACRONYMS",
    "DEFAULT_FOREIGN_TERMS",
    "NLPConfig",
    "NormalizationResult",
    "decimal_to_indonesian",
    "digits_to_indonesian",
    "normalize_indonesian_text",
    "number_to_indonesian",
    "segment_paragraphs",
    "segment_sentences",
    "validate_indonesian_text",
]


@dataclass(frozen=True)
class NormalizationResult:
    original_text: str
    normalized_text: str
    paragraphs: list[str] = field(default_factory=list)
    sentences: list[str] = field(default_factory=list)
    applied_rules: list[str] = field(default_factory=list)
    detected_language: str = "id-ID"
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


def segment_paragraphs(text: str) -> list[str]:
    return [p.strip() for p in re.split(r"\n\s*\n+", text.strip()) if p.strip()]


def segment_sentences(text: str) -> list[str]:
    protected = text
    placeholders: dict[str, str] = {}
    for idx, abbr in enumerate(PROTECTED_ABBR_FOR_SENTENCE_SPLIT):
        regex = re.compile(rf"(?<!\w){re.escape(abbr)}", re.IGNORECASE)

        def _store(match: re.Match[str], _idx: int = idx) -> str:
            token = f"__ABBR_{_idx}_{len(placeholders)}__"
            placeholders[token] = match.group(0)
            return token

        protected = regex.sub(_store, protected)

    protected = re.sub(r"(\d)\.(\d)", r"\1__DOT__\2", protected)

    raw_sentences = re.split(r"(?<=[.!?])\s+", protected.strip())
    sentences: list[str] = []
    for sent in raw_sentences:
        restored = sent.replace("__DOT__", ".")
        for token, orig in placeholders.items():
            restored = restored.replace(token, orig)
        restored = restored.strip()
        if restored:
            sentences.append(restored)
    return sentences


def validate_indonesian_text(text: str) -> tuple[str, list[str]]:
    return validate_text_for_tts(text)


def _normalize_emails(text: str, applied: list[str]) -> str:
    email_re = re.compile(r"\b([A-Za-z0-9._%+-]+)@([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+)\b")

    def _repl_email(match: re.Match[str]) -> str:
        applied.append("email_address")
        user = match.group(1).replace(".", " dot ")
        domain = match.group(2).replace(".", " dot ")
        return f"{user} at {domain}"

    return email_re.sub(_repl_email, text)


def normalize_indonesian_text(
    text: str,
    custom_rules: list[dict[str, str]] | None = None,
    config: NLPConfig | None = None,
) -> NormalizationResult:
    cfg = config or NLPConfig()
    original = text.strip()
    if not original:
        return NormalizationResult(
            original_text=text,
            normalized_text="",
            warnings=["Input text is empty."],
        )

    cleaned = clean_text(original, max_chars=cfg.max_recommended_segment_chars)
    detected_lang = "unknown" if not cleaned.cleaned_text else cfg.language
    paragraphs = segment_paragraphs(original)
    sentences = segment_sentences(original)
    applied: list[str] = list(cleaned.applied_rules)

    working = cleaned.cleaned_text
    if cfg.enable_email_normalization:
        working = _normalize_emails(working, applied)

    working = normalize_all_numbers(
        working,
        applied,
        enable_version=cfg.enable_version_normalization,
        enable_units=cfg.enable_unit_normalization,
        enable_roman=cfg.enable_roman_normalization,
    )
    merged_rules = [*(cfg.custom_rules or []), *(custom_rules or [])]
    working = resolve_abbreviations_and_acronyms(
        working,
        merged_rules or None,
        applied,
    )

    working = re.sub(r"\s+([.,!?;:])", r"\1", working)
    working = re.sub(r"[ \t]+", " ", working).strip()

    return NormalizationResult(
        original_text=original,
        normalized_text=working,
        paragraphs=paragraphs,
        sentences=sentences,
        applied_rules=list(dict.fromkeys(applied)),
        detected_language=detected_lang,
        warnings=cleaned.warnings,
    )
