from __future__ import annotations

import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path

_THIS_DIR = str(Path(__file__).resolve().parent)
if _THIS_DIR not in sys.path:
    sys.path.insert(0, _THIS_DIR)

from prosody_planner import ContentProfile, ProsodyInstruction, get_content_profile  # noqa: E402

MODEL_PROSODY_CAPABILITIES: dict[str, dict[str, list[str]]] = {
    "voxcpm-2": {
        "native_supported": [
            "narrative_delivery_hints",
            "emphasis_hints",
        ],
        "dsp_supported": [
            "sentence_boundary",
            "paragraph_boundary",
            "comma_pause_ms",
            "full_stop_pause_ms",
            "paragraph_pause_ms",
            "speaking_pace",
        ],
        "unsupported": [
            "question_intonation_pitch_contour",
            "ssml_prosody_tags",
        ],
    },
    "fish-speech": {
        "native_supported": [
            "narrative_delivery_hints",
            "emphasis_hints",
            "exclamation_emphasis",
        ],
        "dsp_supported": [
            "sentence_boundary",
            "paragraph_boundary",
            "full_stop_pause_ms",
            "paragraph_pause_ms",
            "speaking_pace",
        ],
        "unsupported": [
            "ssml_prosody_tags",
        ],
    },
}


@dataclass(frozen=True)
class TTSAdaptedSegment:
    segment_id: str
    model_slug: str
    original_text: str
    processed_text: str
    native_style_prompt: str | None
    dsp_pace: float
    dsp_trailing_pause_ms: int
    supported_prosody: list[str] = field(default_factory=list)
    unsupported_prosody: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


def adapt_for_tts_model(
    *,
    segment_id: str,
    original_text: str,
    processed_text: str,
    instruction: ProsodyInstruction,
    model_slug: str = "voxcpm-2",
    profile_id: str = "documentary",
) -> TTSAdaptedSegment:
    """
    Separates prosody instructions from original/processed text and forwards ONLY
    controls genuinely supported by the target TTS model or post-processing DSP.
    """
    profile: ContentProfile = get_content_profile(profile_id)
    caps = MODEL_PROSODY_CAPABILITIES.get(
        model_slug,
        {
            "native_supported": [],
            "dsp_supported": ["full_stop_pause_ms", "paragraph_pause_ms", "speaking_pace"],
            "unsupported": [
                "narrative_delivery_hints",
                "question_intonation_pitch_contour",
                "ssml_prosody_tags",
            ],
        },
    )

    supported: list[str] = []
    unsupported: list[str] = []

    native_prompt: str | None = None
    if "narrative_delivery_hints" in caps["native_supported"]:
        native_prompt = instruction.narrative_delivery_hints
        supported.append("narrative_delivery_hints")
    else:
        unsupported.append(f"narrative_delivery_hints is not natively supported by '{model_slug}'.")

    if instruction.question_intonation == "rising":
        if "question_intonation_pitch_contour" in caps["native_supported"]:
            supported.append("question_intonation")
        else:
            unsupported.append(
                f"Explicit question pitch contour is not natively controllable on '{model_slug}'."
            )

    if instruction.emphasis_hints and "emphasis_hints" in caps["native_supported"]:
        supported.append("emphasis_hints")

    trailing_pause = (
        instruction.paragraph_pause_ms
        if instruction.paragraph_boundary and instruction.paragraph_pause_ms > 0
        else instruction.full_stop_pause_ms
    )
    supported.append("dsp_trailing_pause_ms")
    supported.append("dsp_pace")

    return TTSAdaptedSegment(
        segment_id=segment_id,
        model_slug=model_slug,
        original_text=original_text,
        processed_text=processed_text,
        native_style_prompt=native_prompt,
        dsp_pace=profile.pace,
        dsp_trailing_pause_ms=trailing_pause,
        supported_prosody=supported,
        unsupported_prosody=unsupported,
    )
