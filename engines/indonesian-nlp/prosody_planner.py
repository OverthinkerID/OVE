from __future__ import annotations

import re
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path

_THIS_DIR = str(Path(__file__).resolve().parent)
if _THIS_DIR not in sys.path:
    sys.path.insert(0, _THIS_DIR)

from segmentation import plan_long_form_segments  # noqa: E402


@dataclass(frozen=True)
class ContentProfile:
    id: str
    label: str
    delivery_style: str
    pace: float
    intensity: float
    comma_pause_ms: int
    full_stop_pause_ms: int
    paragraph_pause_ms: int
    max_chars_per_breath: int
    emphasis_mode: str
    narrative_delivery_hint: str

    def to_dict(self) -> dict:
        return asdict(self)


CONTENT_PROFILES: dict[str, ContentProfile] = {
    "documentary": ContentProfile(
        id="documentary",
        label="Documentary",
        delivery_style="documentary",
        pace=0.95,
        intensity=0.55,
        comma_pause_ms=180,
        full_stop_pause_ms=380,
        paragraph_pause_ms=650,
        max_chars_per_breath=210,
        emphasis_mode="moderate",
        narrative_delivery_hint="clear, authoritative, measured Indonesian documentary narration",
    ),
    "cinematic_storytelling": ContentProfile(
        id="cinematic_storytelling",
        label="Cinematic Storytelling",
        delivery_style="storytelling",
        pace=0.92,
        intensity=0.70,
        comma_pause_ms=220,
        full_stop_pause_ms=450,
        paragraph_pause_ms=750,
        max_chars_per_breath=190,
        emphasis_mode="strong",
        narrative_delivery_hint="warm, evocative, cinematic Indonesian storytelling",
    ),
    "movie_recap": ContentProfile(
        id="movie_recap",
        label="Movie Recap",
        delivery_style="dramatic",
        pace=1.05,
        intensity=0.72,
        comma_pause_ms=140,
        full_stop_pause_ms=280,
        paragraph_pause_ms=500,
        max_chars_per_breath=180,
        emphasis_mode="strong",
        narrative_delivery_hint="engaging, crisp, fast-paced movie recap narration",
    ),
    "news_journalism": ContentProfile(
        id="news_journalism",
        label="News & Journalism",
        delivery_style="news",
        pace=1.02,
        intensity=0.45,
        comma_pause_ms=130,
        full_stop_pause_ms=300,
        paragraph_pause_ms=520,
        max_chars_per_breath=220,
        emphasis_mode="moderate",
        narrative_delivery_hint="crisp, neutral, objective Indonesian news anchor delivery",
    ),
    "educational": ContentProfile(
        id="educational",
        label="Educational",
        delivery_style="calm",
        pace=0.94,
        intensity=0.50,
        comma_pause_ms=200,
        full_stop_pause_ms=400,
        paragraph_pause_ms=680,
        max_chars_per_breath=200,
        emphasis_mode="moderate",
        narrative_delivery_hint="patient, articulate, clear educational explanation",
    ),
    "casual_conversation": ContentProfile(
        id="casual_conversation",
        label="Casual Conversation",
        delivery_style="conversational",
        pace=1.02,
        intensity=0.45,
        comma_pause_ms=120,
        full_stop_pause_ms=240,
        paragraph_pause_ms=420,
        max_chars_per_breath=230,
        emphasis_mode="none",
        narrative_delivery_hint="relaxed, natural everyday Indonesian conversation",
    ),
    "formal_presentation": ContentProfile(
        id="formal_presentation",
        label="Formal Presentation",
        delivery_style="serious",
        pace=0.96,
        intensity=0.55,
        comma_pause_ms=180,
        full_stop_pause_ms=360,
        paragraph_pause_ms=620,
        max_chars_per_breath=210,
        emphasis_mode="moderate",
        narrative_delivery_hint="confident, structured formal Indonesian presentation",
    ),
    "historical_narration": ContentProfile(
        id="historical_narration",
        label="Historical Narration",
        delivery_style="documentary",
        pace=0.90,
        intensity=0.60,
        comma_pause_ms=210,
        full_stop_pause_ms=430,
        paragraph_pause_ms=720,
        max_chars_per_breath=200,
        emphasis_mode="moderate",
        narrative_delivery_hint="dignified, reflective historical narration",
    ),
    "science_technology": ContentProfile(
        id="science_technology",
        label="Science & Technology",
        delivery_style="documentary",
        pace=0.97,
        intensity=0.50,
        comma_pause_ms=170,
        full_stop_pause_ms=340,
        paragraph_pause_ms=580,
        max_chars_per_breath=200,
        emphasis_mode="moderate",
        narrative_delivery_hint="precise, analytical science and technology narration",
    ),
}


@dataclass(frozen=True)
class ProsodyInstruction:
    segment_id: str
    original_text: str
    sentence_boundary: bool
    paragraph_boundary: bool
    comma_pause_ms: int
    full_stop_pause_ms: int
    paragraph_pause_ms: int
    question_intonation: str  # "rising" | "neutral"
    exclamation_emphasis: str  # "high" | "moderate" | "none"
    phrase_grouping: list[str] = field(default_factory=list)
    breath_friendly_chunks: list[str] = field(default_factory=list)
    emphasis_hints: list[str] = field(default_factory=list)
    narrative_delivery_hints: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass(frozen=True)
class ProsodyPlan:
    profile_id: str
    original_text: str
    instructions: list[ProsodyInstruction] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


def get_content_profile(profile_id: str) -> ContentProfile:
    key = profile_id.strip().lower()
    if key not in CONTENT_PROFILES:
        return CONTENT_PROFILES["documentary"]
    return CONTENT_PROFILES[key]


def _extract_emphasis_hints(sentence: str) -> list[str]:
    hints: list[str] = []
    # Quoted phrases or uppercase acronyms/codes
    hints.extend(re.findall(r'"([^"]+)"', sentence))
    hints.extend(re.findall(r"\b[A-Z]{2,6}\b", sentence))
    return list(dict.fromkeys(hints))


def plan_prosody(text: str, *, profile_id: str = "documentary") -> ProsodyPlan:
    profile = get_content_profile(profile_id)
    segments = plan_long_form_segments(
        text,
        max_chars_per_breath=profile.max_chars_per_breath,
    )

    instructions: list[ProsodyInstruction] = []
    for idx, seg in enumerate(segments):
        is_para_end = (
            idx == len(segments) - 1 or segments[idx + 1].paragraph_index != seg.paragraph_index
        )
        sent = seg.original_text
        question_intonation = "rising" if sent.endswith("?") else "neutral"
        if sent.endswith("!"):
            exclamation_emphasis = "high"
        elif profile.emphasis_mode == "strong":
            exclamation_emphasis = "moderate"
        else:
            exclamation_emphasis = "none"

        instructions.append(
            ProsodyInstruction(
                segment_id=seg.segment_id,
                original_text=seg.original_text,
                sentence_boundary=True,
                paragraph_boundary=is_para_end,
                comma_pause_ms=profile.comma_pause_ms,
                full_stop_pause_ms=profile.full_stop_pause_ms,
                paragraph_pause_ms=profile.paragraph_pause_ms if is_para_end else 0,
                question_intonation=question_intonation,
                exclamation_emphasis=exclamation_emphasis,
                phrase_grouping=seg.phrase_groups,
                breath_friendly_chunks=seg.breath_chunks,
                emphasis_hints=_extract_emphasis_hints(seg.original_text),
                narrative_delivery_hints=profile.narrative_delivery_hint,
            )
        )

    return ProsodyPlan(
        profile_id=profile.id,
        original_text=text,
        instructions=instructions,
    )
