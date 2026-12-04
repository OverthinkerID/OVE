from __future__ import annotations

import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from adapters.base import TTSModelAdapter
from adapters.voxcpm2 import VoxCPM2Adapter
from runtime.downloader import ModelDownloader


@dataclass
class AdapterRuntimeState:
    slug: str
    runtime_status: str = "unloaded"  # unloaded | loading | loaded | error
    active_device: str | None = None
    last_error: str | None = None
    warnings: list[str] = field(default_factory=list)


class ModelRegistry:
    """Manages available model adapters, lazy loading, and safe unloading."""

    def __init__(self, models_root: Path) -> None:
        self._lock = threading.RLock()
        self.downloader = ModelDownloader(models_root)
        self._adapters: dict[str, TTSModelAdapter] = {
            "voxcpm-2": VoxCPM2Adapter(),
        }
        self._states: dict[str, AdapterRuntimeState] = {
            slug: AdapterRuntimeState(slug=slug) for slug in self._adapters
        }
        self._active_slug: str | None = None

    def has_adapter(self, slug: str) -> bool:
        return slug in self._adapters

    def get_adapter(self, slug: str) -> TTSModelAdapter:
        if slug not in self._adapters:
            raise KeyError(f"No adapter registered for model '{slug}'.")
        return self._adapters[slug]

    def get_state(self, slug: str) -> AdapterRuntimeState:
        with self._lock:
            if slug in self._states:
                return self._states[slug]
            return AdapterRuntimeState(
                slug=slug,
                runtime_status="unavailable",
                last_error=f"Adapter for '{slug}' is not implemented yet.",
            )

    def check_compatibility(
        self, slug: str, device: str = "auto", total_ram_bytes: int = 0
    ) -> dict[str, Any]:
        adapter = self.get_adapter(slug)
        if isinstance(adapter, VoxCPM2Adapter):
            return dict(adapter.check_compatibility(device=device, total_ram_bytes=total_ram_bytes))
        return dict(adapter.check_compatibility(device))

    def load_model(
        self, slug: str, device: str = "auto", total_ram_bytes: int = 0
    ) -> AdapterRuntimeState:
        with self._lock:
            adapter = self.get_adapter(slug)
            verification = self.downloader.verify_installation(slug)
            if not verification.valid:
                state = self._states[slug]
                state.runtime_status = "error"
                state.last_error = verification.reason
                raise FileNotFoundError(
                    f"Model '{slug}' is not installed or failed verification: {verification.reason}"
                )

            if self._active_slug and self._active_slug != slug:
                self.unload_model(self._active_slug)

            state = self._states[slug]
            state.runtime_status = "loading"
            state.last_error = None

            compat = self.check_compatibility(slug, device=device, total_ram_bytes=total_ram_bytes)
            state.warnings = list(compat.get("warnings", []))

            try:
                adapter.load(
                    {
                        "model_dir": str(self.downloader.get_model_dir(slug)),
                        "device": device,
                        "total_ram_bytes": total_ram_bytes,
                        "load_denoiser": False,
                    }
                )
                state.runtime_status = "loaded"
                state.active_device = (
                    adapter.active_device if isinstance(adapter, VoxCPM2Adapter) else device
                )
                self._active_slug = slug
                return state
            except Exception as exc:
                state.runtime_status = "error"
                state.last_error = str(exc)
                state.active_device = None
                self._active_slug = None
                raise

    def unload_model(self, slug: str) -> AdapterRuntimeState:
        with self._lock:
            adapter = self.get_adapter(slug)
            adapter.unload()
            state = self._states[slug]
            state.runtime_status = "unloaded"
            state.active_device = None
            if self._active_slug == slug:
                self._active_slug = None
            return state
