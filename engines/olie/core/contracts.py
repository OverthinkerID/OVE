from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

OLIE_SCHEMA_VERSION = "1.0"
OLIE_PROCESSING_VERSION = "0.4.0"


@dataclass(frozen=True)
class OLIEOutputContract:
    """Versioned output contract shared between OLIE, Voice Direction, and TTS Runtime."""

    schema_version: str
    processing_version: str
    language: str
    original_text: str
    cleaned_text: str
    normalized_text: str
    context_resolved_text: str
    final_tts_text: str
    segments: list[dict[str, Any]] = field(default_factory=list)
    pronunciation_overrides: list[dict[str, Any]] = field(default_factory=list)
    phoneme_data: dict[str, Any] = field(default_factory=dict)
    language_metadata: dict[str, Any] = field(default_factory=dict)
    prosody_metadata: dict[str, Any] = field(default_factory=dict)
    confidence_scores: dict[str, float] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)
    review_required: bool = False

    # Backward-compatible fields consumed by existing OVE studio & inference worker
    g2p_ipa: str = ""
    g2p_syllables: str = ""
    profile_id: str = "documentary"
    model_slug: str = "voxcpm-2"
    ambiguous_resolutions: list[dict[str, Any]] = field(default_factory=list)
    flagged_for_review: list[dict[str, Any]] = field(default_factory=list)
    foreign_tokens: list[dict[str, Any]] = field(default_factory=list)
    proper_names: list[str] = field(default_factory=list)
    unknown_foreign_tokens: list[str] = field(default_factory=list)
    adapted_segments: list[dict[str, Any]] = field(default_factory=list)
    applied_rules: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
