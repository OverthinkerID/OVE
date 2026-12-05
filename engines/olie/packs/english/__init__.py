from __future__ import annotations

from typing import Any

from ...core.contracts import OLIEOutputContract
from ...core.language_pack import LanguagePackInfo


class EnglishLanguagePack:
    """Future extension placeholder for English Language Pack (en-US)."""

    info = LanguagePackInfo(
        language_code="en-US",
        name="English Language Pack",
        native_name="English",
        status="planned",
        is_default=False,
        capabilities={
            "text_cleaning": False,
            "text_normalization": False,
            "semantic_segmentation": False,
            "g2p_phoneme": False,
            "contextual_disambiguation": False,
            "pronunciation_dictionary": False,
            "mixed_language": False,
            "style_profiles": False,
            "prosody_planning": False,
        },
    )

    def list_profiles(self) -> list[dict[str, Any]]:
        return []

    def normalize_text(
        self,
        text: str,
        *,
        custom_rules: list[dict[str, str]] | None = None,
    ) -> dict[str, Any]:
        raise NotImplementedError("English Language Pack is planned for a future release.")

    def run_pipeline(
        self,
        text: str,
        *,
        custom_rules: list[dict[str, Any]] | None = None,
        project_id: str | None = None,
        profile_id: str = "documentary",
        model_slug: str = "voxcpm-2",
    ) -> OLIEOutputContract:
        raise NotImplementedError("English Language Pack is planned for a future release.")
