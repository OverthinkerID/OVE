from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True)
class RegionalPronunciationProfile:
    id: str
    label: str
    region: str
    description: str
    preserves_cloned_voice_identity: bool = True
    lexical_hints: dict[str, str] = field(default_factory=dict)
    supported_models_native_accent: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


REGIONAL_PROFILES: dict[str, RegionalPronunciationProfile] = {
    "id-ID-standard": RegionalPronunciationProfile(
        id="id-ID-standard",
        label="Bahasa Indonesia Standar (EYD V)",
        region="Nasional",
        description="Pelafalan baku nasional untuk dokumenter, berita, dan edukasi.",
        preserves_cloned_voice_identity=True,
        lexical_hints={},
        supported_models_native_accent=["voxcpm-2", "fish-speech"],
    ),
    "id-ID-jawa": RegionalPronunciationProfile(
        id="id-ID-jawa",
        label="Variasi Pelafalan Jawa (Kontekstual)",
        region="Jawa Tengah / DIY / Jawa Timur",
        description=(
            "Profil pelafalan kosakata serapan Jawa tanpa mengubah identitas suara hasil cloning."
        ),
        preserves_cloned_voice_identity=True,
        lexical_hints={"monggo": "monggo", "matur nuwun": "matur nuwun"},
        supported_models_native_accent=[],
    ),
    "id-ID-sumatera": RegionalPronunciationProfile(
        id="id-ID-sumatera",
        label="Variasi Pelafalan Sumatera / Medan",
        region="Sumatera Utara",
        description=(
            "Profil penekanan konsonan tegas dan kosakata daerah tanpa mengubah identitas speaker."
        ),
        preserves_cloned_voice_identity=True,
        lexical_hints={"horas": "horas", "bah": "bah"},
        supported_models_native_accent=[],
    ),
    "id-ID-betawi": RegionalPronunciationProfile(
        id="id-ID-betawi",
        label="Variasi Pelafalan Betawi / Jakarta",
        region="DKI Jakarta",
        description=(
            "Profil percakapan kasual Jakarta tanpa memaksa aksen native "
            "jika model tidak mendukung."
        ),
        preserves_cloned_voice_identity=True,
        lexical_hints={"gue": "gue", "lo": "lo"},
        supported_models_native_accent=[],
    ),
    "id-ID-custom": RegionalPronunciationProfile(
        id="id-ID-custom",
        label="Custom Pronunciation Profile",
        region="Custom / Proyek",
        description="Profil pelafalan kustom berbasis aturan kamus proyek.",
        preserves_cloned_voice_identity=True,
        lexical_hints={},
        supported_models_native_accent=[],
    ),
}


def list_regional_profiles(model_slug: str = "voxcpm-2") -> list[dict[str, Any]]:
    slug = model_slug.strip().lower()
    results: list[dict[str, Any]] = []
    for prof in REGIONAL_PROFILES.values():
        native_supported = slug in prof.supported_models_native_accent
        results.append(
            {
                **prof.to_dict(),
                "model_slug": model_slug,
                "native_accent_supported": native_supported,
                "lexical_and_prosody_hint_supported": True,
                "capability_note": (
                    "Model mendukung pelafalan standar secara native."
                    if native_supported
                    else (
                        f"Model '{model_slug}' tidak mendukung sintesis aksen regional secara "
                        "native; OLIE hanya menerapkan aturan leksikal/kamus dan tetap menjaga "
                        "identitas suara hasil cloning."
                    )
                ),
            }
        )
    return results
