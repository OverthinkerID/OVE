from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

import numpy as np

DELIVERY_STYLES: dict[str, str] = {
    "documentary": "calm, authoritative, clear documentary narration",
    "storytelling": "warm, engaging, expressive storytelling voice",
    "cinematic": "deep, atmospheric, cinematic trailer narration",
    "news": "crisp, neutral, professional news anchor delivery",
    "conversational": "natural, relaxed, everyday conversational tone",
    "calm": "soft, steady, soothing calm voice",
    "serious": "firm, measured, serious tone",
    "mysterious": "low, intriguing, suspenseful mysterious tone",
    "excited": "energetic, bright, enthusiastic delivery",
    "sad": "gentle, subdued, melancholic tone",
    "dramatic": "high-contrast, theatrical dramatic delivery",
    "whispering": "quiet, breathy whispering delivery",
}

EMOTION_DESCRIPTORS: dict[str, str] = {
    "neutral": "",
    "calm": "steady, composed, reassuring emotional tone",
    "happy": "bright, warm, cheerful emotional tone",
    "sad": "soft, subdued, melancholic emotional tone",
    "angry": "intense, sharp, forceful emotional tone",
    "fearful": "tense, trembling, anxious emotional tone",
    "empathetic": "gentle, caring, compassionate emotional tone",
    "suspenseful": "tense, hushed, suspenseful emotional tone",
    "enthusiastic": "energetic, upbeat, lively emotional tone",
    "authoritative": "confident, commanding, authoritative emotional tone",
}

MODEL_DIRECTION_CAPABILITIES: dict[str, dict[str, Any]] = {
    "voxcpm-2": {
        "native_styles": [
            "documentary",
            "storytelling",
            "cinematic",
            "news",
            "conversational",
            "calm",
            "serious",
            "mysterious",
            "excited",
            "sad",
            "dramatic",
        ],
        "unsupported_styles": ["whispering"],
        "native_emotions": [
            "neutral",
            "calm",
            "happy",
            "sad",
            "angry",
            "fearful",
            "empathetic",
            "suspenseful",
            "enthusiastic",
            "authoritative",
        ],
        "native_controls": [
            "delivery_style_prompt",
            "emotion_prompt",
            "expression_intensity_cfg",
            "paragraph_direction",
        ],
        "post_processing_controls": ["speaking_pace", "pause_duration_ms", "sentence_emphasis"],
    },
    "fish-speech": {
        "native_styles": list(DELIVERY_STYLES.keys()),
        "unsupported_styles": [],
        "native_emotions": list(EMOTION_DESCRIPTORS.keys()),
        "native_controls": ["emotion_marker", "delivery_style_prompt"],
        "post_processing_controls": ["speaking_pace", "pause_duration_ms"],
    },
}


@dataclass(frozen=True)
class DirectionPlan:
    model_slug: str
    style: str
    emotion: str
    pace: float
    intensity: float
    pause_ms: int
    emphasis: str
    paragraph_direction: str | None
    native_prompt: str | None
    cfg_value: float
    native_applied: list[str] = field(default_factory=list)
    post_processing_applied: list[str] = field(default_factory=list)
    unsupported_controls: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def resolve_direction_plan(
    model_slug: str,
    settings: dict[str, Any] | None = None,
) -> DirectionPlan:
    cfg = settings or {}
    style = str(cfg.get("style", "documentary")).lower()
    emotion = str(cfg.get("emotion", "neutral")).lower()
    pace = float(cfg.get("speaking_rate", cfg.get("pace", 1.0)))
    pace = max(0.75, min(1.35, pace))
    intensity = float(cfg.get("intensity", 0.5))
    intensity = max(0.0, min(1.0, intensity))
    pause_ms = int(cfg.get("pause_ms", 250))
    pause_ms = max(0, min(2000, pause_ms))
    emphasis = str(cfg.get("emphasis", "moderate")).lower()
    paragraph_direction = str(cfg.get("paragraph_direction") or "").strip() or None

    caps = MODEL_DIRECTION_CAPABILITIES.get(
        model_slug,
        {
            "native_styles": [],
            "unsupported_styles": list(DELIVERY_STYLES.keys()),
            "native_emotions": [],
            "native_controls": [],
            "post_processing_controls": ["speaking_pace", "pause_duration_ms"],
        },
    )

    native_applied: list[str] = []
    post_applied: list[str] = []
    unsupported: list[str] = []

    native_prompt_parts: list[str] = []
    if style in caps.get("native_styles", []):
        style_desc = DELIVERY_STYLES.get(style, style)
        native_prompt_parts.append(style_desc)
        native_applied.append(f"style:{style}")
    elif style in DELIVERY_STYLES:
        unsupported.append(f"Style '{style}' is not natively supported by '{model_slug}'.")
    else:
        unsupported.append(f"Unknown delivery style '{style}'.")

    if emotion != "neutral":
        if emotion in caps.get("native_emotions", []):
            emo_desc = EMOTION_DESCRIPTORS.get(emotion, "")
            if emo_desc:
                native_prompt_parts.append(emo_desc)
            native_applied.append(f"emotion:{emotion}")
        elif emotion in EMOTION_DESCRIPTORS:
            unsupported.append(f"Emotion '{emotion}' is not natively supported by '{model_slug}'.")
        else:
            unsupported.append(f"Unknown emotion '{emotion}'.")

    if paragraph_direction and "paragraph_direction" in caps.get("native_controls", []):
        native_prompt_parts.append(paragraph_direction)
        native_applied.append("paragraph_direction")

    cfg_value = round(1.5 + intensity * 1.5, 2)
    if "expression_intensity_cfg" in caps.get("native_controls", []):
        native_applied.append(f"cfg_value:{cfg_value}")

    if abs(pace - 1.0) > 0.01:
        post_applied.append(f"time_stretch:{pace:.2f}x")
    if pause_ms > 0:
        post_applied.append(f"trailing_pause:{pause_ms}ms")
    if emphasis in ("moderate", "strong") and "sentence_emphasis" in caps.get(
        "post_processing_controls", []
    ):
        post_applied.append(f"emphasis:{emphasis}")

    native_prompt = ", ".join(native_prompt_parts) if native_prompt_parts else None

    return DirectionPlan(
        model_slug=model_slug,
        style=style,
        emotion=emotion,
        pace=pace,
        intensity=intensity,
        pause_ms=pause_ms,
        emphasis=emphasis,
        paragraph_direction=paragraph_direction,
        native_prompt=native_prompt,
        cfg_value=cfg_value,
        native_applied=native_applied,
        post_processing_applied=post_applied,
        unsupported_controls=unsupported,
    )


def _phase_vocoder_time_stretch(audio: np.ndarray, rate: float) -> np.ndarray:
    from scipy.signal import istft, stft

    n_fft = 1024
    hop = 256
    _, _, zxx = stft(audio, nperseg=n_fft, noverlap=n_fft - hop)
    num_bins, num_frames = zxx.shape
    time_steps = np.arange(0, num_frames - 1, rate, dtype=np.float64)

    phase_acc = np.angle(zxx[:, 0])
    phase_adv = np.linspace(0, np.pi * hop, num_bins)
    stretched = np.zeros((num_bins, len(time_steps)), dtype=np.complex64)

    for idx, step in enumerate(time_steps):
        frame_idx = int(step)
        frac = step - frame_idx
        col0 = zxx[:, frame_idx]
        col1 = zxx[:, min(frame_idx + 1, num_frames - 1)]
        mag = (1.0 - frac) * np.abs(col0) + frac * np.abs(col1)
        dphi = np.angle(col1) - np.angle(col0) - phase_adv
        dphi = dphi - 2.0 * np.pi * np.round(dphi / (2.0 * np.pi))
        phase_acc += phase_adv + dphi
        stretched[:, idx] = mag * np.exp(1j * phase_acc)

    _, out = istft(stretched, nperseg=n_fft, noverlap=n_fft - hop)
    return np.asarray(out, dtype=np.float32)


def apply_post_processing(
    audio: np.ndarray,
    sample_rate: int,
    plan: DirectionPlan,
) -> np.ndarray:
    arr = np.asarray(audio, dtype=np.float32)
    if arr.ndim > 1:
        arr = np.asarray(np.mean(arr, axis=1, dtype=np.float32), dtype=np.float32)

    if arr.size == 0:
        return arr

    if abs(plan.pace - 1.0) > 0.01 and arr.size > 1024:
        arr = _phase_vocoder_time_stretch(arr, plan.pace)

    if plan.emphasis == "strong":
        arr = arr * 1.12

    if plan.pause_ms > 0:
        pad_samples = int(sample_rate * (plan.pause_ms / 1000.0))
        if pad_samples > 0:
            arr = np.concatenate([arr, np.zeros(pad_samples, dtype=np.float32)])

    peak = float(np.max(np.abs(arr)))
    if peak > 0.95:
        arr = (arr * (0.95 / peak)).astype(np.float32)

    return arr


@dataclass(frozen=True)
class DirectionTimelineCue:
    cue_id: str
    at_ms: int
    segment_index: int | None
    emotion: str
    style: str
    speaking_rate: float
    intensity: float
    pause_ms: int
    emphasis: str
    note: str | None
    plan: DirectionPlan

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def resolve_timeline_plan(
    model_slug: str,
    base_settings: dict[str, Any] | None,
    cues: list[dict[str, Any]] | None,
) -> dict[str, Any]:
    base = dict(base_settings or {})
    sorted_cues = sorted(
        list(cues or []),
        key=lambda c: (
            int(c["segment_index"]) if c.get("segment_index") is not None else 0,
            int(c.get("at_ms", 0)),
        ),
    )

    resolved_cues: list[dict[str, Any]] = []
    aggregated_unsupported: list[str] = []

    for idx, cue in enumerate(sorted_cues):
        merged = {
            **base,
            **{k: v for k, v in cue.items() if v is not None},
        }
        plan = resolve_direction_plan(model_slug, merged)
        for msg in plan.unsupported_controls:
            if msg not in aggregated_unsupported:
                aggregated_unsupported.append(msg)
        item = DirectionTimelineCue(
            cue_id=str(cue.get("cue_id") or f"cue_{idx + 1}"),
            at_ms=max(0, int(cue.get("at_ms", 0))),
            segment_index=(
                int(cue["segment_index"]) if cue.get("segment_index") is not None else None
            ),
            emotion=plan.emotion,
            style=plan.style,
            speaking_rate=plan.pace,
            intensity=plan.intensity,
            pause_ms=plan.pause_ms,
            emphasis=plan.emphasis,
            note=str(cue.get("note") or "").strip() or None,
            plan=plan,
        )
        resolved_cues.append(item.to_dict())

    return {
        "model_slug": model_slug,
        "cue_count": len(resolved_cues),
        "cues": resolved_cues,
        "unsupported_controls": aggregated_unsupported,
    }


def resolve_segment_direction(
    base_settings: dict[str, Any] | None,
    cues: list[dict[str, Any]] | None,
    segment_index: int,
) -> dict[str, Any]:
    base = dict(base_settings or {})
    matching = [
        c
        for c in (cues or [])
        if c.get("segment_index") is not None and int(c["segment_index"]) == segment_index
    ]
    if not matching:
        return base
    cue = matching[-1]
    return {
        **base,
        **{k: v for k, v in cue.items() if v is not None},
    }
