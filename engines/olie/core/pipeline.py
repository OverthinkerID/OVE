from __future__ import annotations

from typing import Any

from ..packs.english import EnglishLanguagePack
from ..packs.indonesian import IndonesianLanguagePack
from .contracts import OLIEOutputContract
from .language_pack import LanguagePackRegistry

_DEFAULT_REGISTRY = LanguagePackRegistry()
_DEFAULT_REGISTRY.register(IndonesianLanguagePack())
_DEFAULT_REGISTRY.register(EnglishLanguagePack())


def get_language_pack_registry() -> LanguagePackRegistry:
    return _DEFAULT_REGISTRY


def run_olie_pipeline(
    text: str,
    *,
    language: str = "id-ID",
    custom_rules: list[dict[str, Any]] | None = None,
    project_id: str | None = None,
    profile_id: str = "documentary",
    model_slug: str = "voxcpm-2",
    registry: LanguagePackRegistry | None = None,
) -> OLIEOutputContract:
    """Model-agnostic OLIE entry point dispatching to the requested Language Pack."""
    reg = registry or _DEFAULT_REGISTRY
    pack = reg.get(language)
    if pack.info.status != "active":
        raise NotImplementedError(
            f"Language pack '{pack.info.language_code}' ({pack.info.name}) has status "
            f"'{pack.info.status}' and is not active yet."
        )
    return pack.run_pipeline(
        text,
        custom_rules=custom_rules,
        project_id=project_id,
        profile_id=profile_id,
        model_slug=model_slug,
    )
