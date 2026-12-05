from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True)
class TermInconsistency:
    term: str
    variants_found: list[str]
    segment_ids: list[str]
    reason: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class LongFormConsistencyReport:
    total_segments: int
    unprocessed_segment_ids: list[str] = field(default_factory=list)
    inconsistencies: list[TermInconsistency] = field(default_factory=list)
    tracked_entities: list[str] = field(default_factory=list)
    segment_links: list[dict[str, str | None]] = field(default_factory=list)
    is_consistent: bool = True

    def to_dict(self) -> dict[str, Any]:
        return {
            "total_segments": self.total_segments,
            "unprocessed_segment_ids": self.unprocessed_segment_ids,
            "inconsistencies": [i.to_dict() for i in self.inconsistencies],
            "tracked_entities": self.tracked_entities,
            "segment_links": self.segment_links,
            "is_consistent": self.is_consistent,
        }


def find_affected_segments(
    segments: list[dict[str, Any]],
    pattern: str,
) -> list[str]:
    """Identify segment IDs affected when a pronunciation rule or term is corrected."""
    clean_pat = pattern.strip()
    if not clean_pat:
        return []
    regex = re.compile(rf"(?<!\w){re.escape(clean_pat)}(?!\w)", re.IGNORECASE)
    affected: list[str] = []
    for seg in segments:
        seg_id = str(seg.get("id", ""))
        raw = str(seg.get("text", ""))
        norm = str(seg.get("normalized_text") or "")
        if regex.search(raw) or regex.search(norm):
            affected.append(seg_id)
    return affected


def analyze_long_form_consistency(
    segments: list[dict[str, Any]],
    *,
    dictionary_patterns: list[dict[str, str]] | None = None,
) -> LongFormConsistencyReport:
    """
    Analyze long-form narration segments for:
    - Unprocessed segments (missing normalized_text)
    - Inconsistent reading/normalization of the same proper names, acronyms, or dictionary terms
    - Inter-segment linkage (previous_segment_id / next_segment_id)
    """
    unprocessed: list[str] = []
    segment_links: list[dict[str, str | None]] = []
    entity_forms: dict[str, set[str]] = {}
    entity_segments: dict[str, list[str]] = {}
    tracked_entities: set[str] = set()

    for idx, seg in enumerate(segments):
        seg_id = str(seg.get("id", f"seg-{idx}"))
        raw = str(seg.get("text", ""))
        norm = seg.get("normalized_text")

        prev_id = str(segments[idx - 1].get("id")) if idx > 0 else None
        next_id = str(segments[idx + 1].get("id")) if idx + 1 < len(segments) else None
        segment_links.append(
            {
                "segment_id": seg_id,
                "previous_segment_id": prev_id,
                "next_segment_id": next_id,
            }
        )

        if not norm or not str(norm).strip():
            unprocessed.append(seg_id)
            continue

        norm_str = str(norm)
        # Track acronyms (2-6 uppercase letters) across raw text
        for acr in re.findall(r"\b[A-Z]{2,6}\b", raw):
            tracked_entities.add(acr)

        # Track dictionary patterns and verify consistent replacement across processed segments
        for rule in dictionary_patterns or []:
            pat = str(rule.get("pattern", "")).strip()
            repl = str(rule.get("replacement", "")).strip()
            if not pat:
                continue
            pat_re = re.compile(rf"(?<!\w){re.escape(pat)}(?!\w)", re.IGNORECASE)
            if pat_re.search(raw):
                tracked_entities.add(pat)
                key = pat.lower()
                entity_segments.setdefault(key, []).append(seg_id)
                if repl and re.search(rf"(?<!\w){re.escape(repl)}(?!\w)", norm_str, re.IGNORECASE):
                    entity_forms.setdefault(key, set()).add(repl)
                elif pat_re.search(norm_str):
                    entity_forms.setdefault(key, set()).add(pat)

        # Track capitalized multi-word names across raw vs normalized
        for name in re.findall(r"\b[A-Z][a-z]{2,}(?:\s+[A-Z][a-z]{2,})*\b", raw):
            if idx == 0 and raw.startswith(name):
                continue
            tracked_entities.add(name)

    inconsistencies: list[TermInconsistency] = []
    for key, forms in entity_forms.items():
        if len(forms) > 1:
            inconsistencies.append(
                TermInconsistency(
                    term=key,
                    variants_found=sorted(forms),
                    segment_ids=entity_segments.get(key, []),
                    reason=(
                        "Term has inconsistent normalized forms across segments; "
                        "re-normalize or regenerate affected segments."
                    ),
                )
            )

    return LongFormConsistencyReport(
        total_segments=len(segments),
        unprocessed_segment_ids=unprocessed,
        inconsistencies=inconsistencies,
        tracked_entities=sorted(tracked_entities),
        segment_links=segment_links,
        is_consistent=(len(unprocessed) == 0 and len(inconsistencies) == 0),
    )
