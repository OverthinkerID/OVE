from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class ModelCapabilityDeclaration:
    supported_languages: list[str]
    voice_cloning_support: bool
    reference_audio_requirements: dict[str, Any]
    emotion_control_support: dict[str, Any]
    speaking_rate_support: dict[str, Any]
    pitch_intensity_support: dict[str, Any]
    pause_control_support: dict[str, Any]
    sample_rates: list[int]
    hardware_requirements: dict[str, Any]
    model_version: str
    license: str
    known_limitations: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "supported_languages": list(self.supported_languages),
            "voice_cloning_support": self.voice_cloning_support,
            "reference_audio_requirements": dict(self.reference_audio_requirements),
            "emotion_control_support": dict(self.emotion_control_support),
            "speaking_rate_support": dict(self.speaking_rate_support),
            "pitch_intensity_support": dict(self.pitch_intensity_support),
            "pause_control_support": dict(self.pause_control_support),
            "sample_rates": list(self.sample_rates),
            "hardware_requirements": dict(self.hardware_requirements),
            "model_version": self.model_version,
            "license": self.license,
            "known_limitations": list(self.known_limitations),
        }


@dataclass(frozen=True)
class ModelMetadata:
    slug: str
    name: str
    version: str
    license_name: str
    supported_languages: list[str]
    supported_sample_rates: list[int]
    supported_cloning_modes: list[str]
    native_expression_controls: list[str]
    hardware_requirements: dict[str, Any]
    known_limitations: list[str] = field(default_factory=list)


class TTSModelAdapter(ABC):
    """Model-independent adapter contract for all TTS & Voice Cloning engines."""

    @abstractmethod
    def get_metadata(self) -> ModelMetadata:
        raise NotImplementedError

    @abstractmethod
    def check_compatibility(self, device: str) -> dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    def load(self, configuration: dict[str, Any]) -> None:
        raise NotImplementedError

    @abstractmethod
    def unload(self) -> None:
        raise NotImplementedError

    @abstractmethod
    def get_capabilities(self) -> dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    def prepare_voice_reference(self, audio: Path, transcript: str | None = None) -> dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    def generate(self, request: dict[str, Any]) -> dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    def validate_output(self, audio: Path) -> bool:
        raise NotImplementedError
