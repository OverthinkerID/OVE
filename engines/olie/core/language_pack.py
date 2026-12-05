from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Protocol

from .contracts import OLIEOutputContract


@dataclass(frozen=True)
class LanguagePackInfo:
    language_code: str
    name: str
    native_name: str
    status: str  # "active" | "planned"
    is_default: bool = False
    capabilities: dict[str, bool] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class LanguagePack(Protocol):
    info: LanguagePackInfo

    def list_profiles(self) -> list[dict[str, Any]]: ...

    def normalize_text(
        self,
        text: str,
        *,
        custom_rules: list[dict[str, str]] | None = None,
    ) -> dict[str, Any]: ...

    def run_pipeline(
        self,
        text: str,
        *,
        custom_rules: list[dict[str, Any]] | None = None,
        project_id: str | None = None,
        profile_id: str = "documentary",
        model_slug: str = "voxcpm-2",
    ) -> OLIEOutputContract: ...


class LanguagePackRegistry:
    """Registry managing OLIE Language Packs decoupled from Language Core."""

    def __init__(self) -> None:
        self._packs: dict[str, LanguagePack] = {}

    def register(self, pack: LanguagePack) -> None:
        self._packs[pack.info.language_code] = pack

    def get(self, language_code: str) -> LanguagePack:
        if language_code in self._packs:
            return self._packs[language_code]
        prefix = language_code.split("-")[0].lower()
        for code, pack in self._packs.items():
            if code.split("-")[0].lower() == prefix:
                return pack
        raise KeyError(f"Language pack '{language_code}' is not registered in OLIE.")

    def list_packs(self) -> list[dict[str, Any]]:
        return [pack.info.to_dict() for pack in self._packs.values()]
