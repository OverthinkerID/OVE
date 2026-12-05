from __future__ import annotations

import re
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path

_THIS_DIR = str(Path(__file__).resolve().parent)
if _THIS_DIR not in sys.path:
    sys.path.insert(0, _THIS_DIR)

from config import PROTECTED_ABBR_FOR_SENTENCE_SPLIT  # noqa: E402


@dataclass(frozen=True)
class BreathSegment:
    segment_id: str
    paragraph_index: int
    sentence_index: int
    original_text: str
    phrase_groups: list[str] = field(default_factory=list)
    breath_chunks: list[str] = field(default_factory=list)
    char_count: int = 0
    previous_segment_id: str | None = None
    next_segment_id: str | None = None
    clause_boundaries: list[str] = field(default_factory=list)
    segmentation_mode: str = "semantic"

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


def split_phrase_groups(sentence: str) -> list[str]:
    """Splits a sentence into natural phrase groups along commas and conjunctions."""
    parts = re.split(
        r"(?<=,)\s+|\s+(?=(?:sedangkan|namun|tetapi|melainkan|sehingga|karena)\b)",
        sentence.strip(),
        flags=re.IGNORECASE,
    )
    return [p.strip() for p in parts if p.strip()]


def _group_protected_units(phrase: str) -> list[str]:
    """Group multi-word proper names and title+name phrases so they are not split mid-name."""
    tokens = phrase.split()
    units: list[str] = []
    i = 0
    title_re = re.compile(r"^(?:Dr|Prof|Ir|H|Hj|Bpk|Ibu|Tn|Ny|S\.H|M\.H)\.?$", re.IGNORECASE)
    cap_re = re.compile(r"^[A-Z][a-zA-Z'-]+,?$")

    while i < len(tokens):
        if title_re.match(tokens[i]) and i + 1 < len(tokens):
            group = [tokens[i], tokens[i + 1]]
            j = i + 2
            while j < len(tokens) and cap_re.match(tokens[j]):
                group.append(tokens[j])
                j += 1
            units.append(" ".join(group))
            i = j
        elif cap_re.match(tokens[i]) and i + 1 < len(tokens) and cap_re.match(tokens[i + 1]):
            group = [tokens[i]]
            j = i + 1
            while j < len(tokens) and cap_re.match(tokens[j]):
                group.append(tokens[j])
                j += 1
            units.append(" ".join(group))
            i = j
        else:
            units.append(tokens[i])
            i += 1
    return units


def split_breath_friendly(sentence: str, max_chars: int = 220) -> list[str]:
    """Breaks long sentences into breath-friendly chunks without dropping any words."""
    clean = sentence.strip()
    if not clean:
        return []
    if len(clean) <= max_chars:
        return [clean]

    phrases = split_phrase_groups(clean)
    chunks: list[str] = []
    current = ""
    for phrase in phrases:
        candidate = f"{current} {phrase}".strip() if current else phrase
        if len(candidate) <= max_chars:
            current = candidate
        else:
            if current:
                chunks.append(current)
            if len(phrase) <= max_chars:
                current = phrase
            else:
                # Word/name-unit fallback if a single phrase exceeds max_chars
                units = _group_protected_units(phrase)
                buf = ""
                for unit in units:
                    w_cand = f"{buf} {unit}".strip() if buf else unit
                    if len(w_cand) <= max_chars:
                        buf = w_cand
                    else:
                        if buf:
                            chunks.append(buf)
                        buf = unit
                current = buf
    if current:
        chunks.append(current)
    return chunks


def plan_long_form_segments(
    text: str,
    *,
    max_chars_per_breath: int = 220,
    id_prefix: str = "seg",
    mode: str = "semantic",
) -> list[BreathSegment]:
    effective_mode = mode if mode in ("sentence", "semantic") else "semantic"
    paragraphs = segment_paragraphs(text)
    drafts: list[tuple[str, int, int, str, list[str], list[str]]] = []
    counter = 0

    for p_idx, para in enumerate(paragraphs):
        sentences = segment_sentences(para)
        for s_idx, sent in enumerate(sentences):
            counter += 1
            seg_id = f"{id_prefix}-{counter:04d}"
            phrases = split_phrase_groups(sent)
            breath_chunks = (
                [sent]
                if effective_mode == "sentence"
                else split_breath_friendly(sent, max_chars=max_chars_per_breath)
            )
            drafts.append((seg_id, p_idx, s_idx, sent, phrases, breath_chunks))

    results: list[BreathSegment] = []
    for idx, (seg_id, p_idx, s_idx, sent, phrases, breath_chunks) in enumerate(drafts):
        prev_id = drafts[idx - 1][0] if idx > 0 else None
        next_id = drafts[idx + 1][0] if idx + 1 < len(drafts) else None
        results.append(
            BreathSegment(
                segment_id=seg_id,
                paragraph_index=p_idx,
                sentence_index=s_idx,
                original_text=sent,
                phrase_groups=phrases,
                breath_chunks=breath_chunks,
                char_count=len(sent),
                previous_segment_id=prev_id,
                next_segment_id=next_id,
                clause_boundaries=phrases,
                segmentation_mode=effective_mode,
            )
        )
    return results
