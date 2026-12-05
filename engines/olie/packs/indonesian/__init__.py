from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from typing import Any

from ...core.contracts import (
    OLIE_PROCESSING_VERSION,
    OLIE_SCHEMA_VERSION,
    OLIEOutputContract,
)
from ...core.language_pack import LanguagePackInfo

_ID_ENGINE_DIR = Path(__file__).resolve().parents[3] / "indonesian-nlp"


def _load_id_module(name: str, filename: str) -> Any:
    if name in sys.modules:
        return sys.modules[name]
    if str(_ID_ENGINE_DIR) not in sys.path:
        sys.path.insert(0, str(_ID_ENGINE_DIR))
    spec = importlib.util.spec_from_file_location(name, _ID_ENGINE_DIR / filename)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load Indonesian Language Pack module: {filename}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


class IndonesianLanguagePack:
    """Primary OLIE Language Pack for Bahasa Indonesia (id-ID)."""

    info = LanguagePackInfo(
        language_code="id-ID",
        name="Indonesian Language Pack",
        native_name="Bahasa Indonesia",
        status="active",
        is_default=True,
        capabilities={
            "text_cleaning": True,
            "text_normalization": True,
            "semantic_segmentation": True,
            "g2p_phoneme": True,
            "contextual_disambiguation": True,
            "pronunciation_dictionary": True,
            "mixed_language": True,
            "style_profiles": True,
            "prosody_planning": True,
        },
    )

    def list_profiles(self) -> list[dict[str, Any]]:
        prosody = _load_id_module("ove_id_prosody", "prosody_planner.py")
        return [p.to_dict() for p in prosody.CONTENT_PROFILES.values()]

    def normalize_text(
        self,
        text: str,
        *,
        custom_rules: list[dict[str, str]] | None = None,
    ) -> dict[str, Any]:
        normalizer = _load_id_module("ove_id_normalizer", "normalizer.py")
        res = normalizer.normalize_indonesian_text(text, custom_rules=custom_rules)
        return dict(res.to_dict())

    def run_pipeline(
        self,
        text: str,
        *,
        custom_rules: list[dict[str, Any]] | None = None,
        project_id: str | None = None,
        profile_id: str = "documentary",
        model_slug: str = "voxcpm-2",
    ) -> OLIEOutputContract:
        pipe = _load_id_module("ove_id_pipeline", "pipeline.py")
        dict_mod = _load_id_module("ove_id_dict", "pronunciation_dict.py")

        dictionary = dict_mod.PronunciationDictionary()
        if custom_rules:
            for r in custom_rules:
                dictionary.add_or_update(
                    dict_mod.PronunciationEntry(
                        pattern=str(r.get("pattern", "")),
                        replacement=str(r.get("replacement", "")),
                        rule_type=str(r.get("rule_type", "custom")),
                        language=str(r.get("language", "id-ID")),
                        category=str(r.get("category", "umum")),
                        source=str(r.get("source", "manual")),
                        verification_status=str(r.get("verification_status", "verified")),
                        variants=list(r.get("variants") or []),
                        context_before=list(r.get("context_before") or []),
                        context_after=list(r.get("context_after") or []),
                        project_id=r.get("project_id") or None,
                        is_enabled=bool(r.get("is_enabled", True)),
                        notes=r.get("notes"),
                    )
                )

        res = pipe.run_indonesian_nlp_pipeline(
            text,
            dictionary=dictionary,
            project_id=project_id,
            profile_id=profile_id,
            model_slug=model_slug,
        )

        flagged = list(res.flagged_for_review or [])
        resolutions = list(res.ambiguous_resolutions or [])
        review_required = len(flagged) > 0 or len(res.unknown_foreign_tokens or []) > 0

        min_conf = 1.0
        if resolutions:
            min_conf = min(float(item.get("confidence", 1.0)) for item in resolutions)

        segments = [
            {
                "segment_id": seg.get("segment_id"),
                "original_text": seg.get("original_text"),
                "text": seg.get("processed_text"),
                "language": "id-ID",
                "pronunciation_status": "needs_review" if review_required else "verified",
                "prosody": seg.get("prosody", {}),
            }
            for seg in (res.adapted_segments or [])
        ]

        cleaner_mod = _load_id_module("ove_id_text_cleaner", "text_cleaner.py")
        clean_info = cleaner_mod.clean_text(text)

        from .style_engine import detect_language_style

        detected_style = detect_language_style(text).to_dict()

        return OLIEOutputContract(
            schema_version=OLIE_SCHEMA_VERSION,
            processing_version=OLIE_PROCESSING_VERSION,
            language="id-ID",
            original_text=res.original_text,
            cleaned_text=res.cleaned_text,
            normalized_text=res.normalized_text,
            context_resolved_text=res.context_resolved_text,
            final_tts_text=res.final_tts_text,
            segments=segments,
            pronunciation_overrides=[{"rule": rule} for rule in (res.applied_rules or [])],
            phoneme_data={
                "ipa": res.g2p_ipa,
                "syllables": res.g2p_syllables,
            },
            language_metadata={
                "pack": self.info.language_code,
                "pack_name": self.info.name,
                "cleaning_mode": clean_info.cleaning_mode,
                "detected_urls": clean_info.detected_urls,
                "detected_emails": clean_info.detected_emails,
                "detected_emojis": clean_info.detected_emojis,
                "copy_paste_artifacts": clean_info.copy_paste_artifacts,
                "detected_style": detected_style,
                "foreign_tokens": res.foreign_tokens,
                "proper_names": res.proper_names,
                "unknown_foreign_tokens": res.unknown_foreign_tokens,
            },
            prosody_metadata={
                "profile_id": res.profile_id,
                "model_slug": res.model_slug,
                "adapted_segments": res.adapted_segments,
            },
            confidence_scores={
                "min_disambiguation_confidence": round(min_conf, 4),
            },
            warnings=list(res.warnings or []),
            review_required=review_required,
            g2p_ipa=res.g2p_ipa,
            g2p_syllables=res.g2p_syllables,
            profile_id=res.profile_id,
            model_slug=res.model_slug,
            ambiguous_resolutions=resolutions,
            flagged_for_review=flagged,
            foreign_tokens=list(res.foreign_tokens or []),
            proper_names=list(res.proper_names or []),
            unknown_foreign_tokens=list(res.unknown_foreign_tokens or []),
            adapted_segments=list(res.adapted_segments or []),
            applied_rules=list(res.applied_rules or []),
        )
