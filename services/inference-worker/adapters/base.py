from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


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
