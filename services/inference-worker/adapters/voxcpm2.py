from __future__ import annotations

import gc
import platform
from pathlib import Path
from typing import Any

import numpy as np

from adapters.base import ModelMetadata, TTSModelAdapter


class VoxCPM2Adapter(TTSModelAdapter):
    """Model adapter for OpenBMB VoxCPM 2 (Apache-2.0, 48 kHz, 30 languages)."""

    def __init__(self) -> None:
        self._model: Any = None
        self._device: str = "cpu"
        self._sample_rate: int = 48000

    @property
    def is_loaded(self) -> bool:
        return self._model is not None

    @property
    def active_device(self) -> str:
        return self._device

    def get_metadata(self) -> ModelMetadata:
        return ModelMetadata(
            slug="voxcpm-2",
            name="VoxCPM 2",
            version="2.0.0",
            license_name="Apache-2.0",
            supported_languages=["id-ID", "en-US", "zh-CN", "ms-MY"],
            supported_sample_rates=[48000],
            supported_cloning_modes=["voice_design", "controllable_cloning", "ultimate_cloning"],
            native_expression_controls=["voice_design_prompt", "cfg_value", "inference_timesteps"],
            hardware_requirements={
                "min_ram_gb": 12,
                "recommended_vram_gb": 8,
                "supports_cuda": True,
                "supports_mps": True,
                "supports_cpu": True,
                "unsupported_platforms": ["Darwin-x86_64"],
            },
            known_limitations=[
                "Intel macOS (x86_64) is not supported (requires PyTorch >= 2.5).",
                "CPU fallback inference is significantly slower than CUDA or Apple Silicon MPS.",
                "Very long inputs may require sentence chunking (handled in Phase 07).",
            ],
        )

    def check_compatibility(self, device: str, total_ram_bytes: int = 0) -> dict[str, Any]:
        system = platform.system()
        arch = platform.machine()
        warnings: list[str] = []

        if system == "Darwin" and arch == "x86_64":
            return {
                "compatible": False,
                "recommended_device": "unsupported",
                "warnings": ["Intel macOS (x86_64) is not supported by VoxCPM 2 / PyTorch >= 2.5."],
            }

        ram_gb = total_ram_bytes / (1024**3) if total_ram_bytes > 0 else 0.0
        if 0 < ram_gb < 12:
            warnings.append(
                f"Detected {ram_gb:.1f} GB RAM; >= 12 GB is recommended for 2B-parameter VoxCPM 2."
            )

        selected = device
        try:
            import torch

            if device == "auto":
                if torch.cuda.is_available():
                    selected = "cuda"
                elif hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
                    selected = "mps"
                else:
                    selected = "cpu"
            elif device == "cuda" and not torch.cuda.is_available():
                warnings.append("CUDA requested but unavailable; falling back to CPU.")
                selected = "cpu"
            elif device == "mps" and not (
                hasattr(torch.backends, "mps") and torch.backends.mps.is_available()
            ):
                warnings.append("Apple MPS requested but unavailable; falling back to CPU.")
                selected = "cpu"
        except ImportError:
            return {
                "compatible": False,
                "recommended_device": "cpu",
                "warnings": ["PyTorch is not installed in the active Python environment."],
            }

        if selected == "cpu":
            warnings.append("Running on CPU fallback; synthesis will take longer than GPU/MPS.")

        return {
            "compatible": True,
            "recommended_device": selected,
            "warnings": warnings,
        }

    def load(self, configuration: dict[str, Any]) -> None:
        model_dir = Path(str(configuration["model_dir"]))
        if not model_dir.exists():
            raise FileNotFoundError(f"VoxCPM 2 model directory does not exist: {model_dir}")

        device = str(configuration.get("device", "auto"))
        compat = self.check_compatibility(
            device=device,
            total_ram_bytes=int(configuration.get("total_ram_bytes", 0)),
        )
        if not compat["compatible"]:
            raise RuntimeError("; ".join(compat["warnings"]))

        resolved_device = str(compat["recommended_device"])
        load_denoiser = bool(configuration.get("load_denoiser", False))

        from voxcpm import VoxCPM

        try:
            self._model = VoxCPM.from_pretrained(
                hf_model_id=str(model_dir),
                load_denoiser=load_denoiser,
                local_files_only=True,
                optimize=False,
                device=resolved_device,
            )
            self._device = resolved_device
            tts_model = getattr(self._model, "tts_model", None)
            self._sample_rate = int(getattr(tts_model, "sample_rate", 48000))
        except Exception:
            self.recover_from_error()
            raise

    def unload(self) -> None:
        was_device = self._device
        self._model = None
        self._device = "cpu"
        gc.collect()
        try:
            import torch

            if was_device == "cuda" and torch.cuda.is_available():
                torch.cuda.empty_cache()
            elif (
                was_device == "mps"
                and hasattr(torch.backends, "mps")
                and torch.backends.mps.is_available()
                and hasattr(torch, "mps")
                and hasattr(torch.mps, "empty_cache")
            ):
                torch.mps.empty_cache()
        except Exception:
            pass

    def recover_from_error(self) -> None:
        self.unload()

    def get_capabilities(self) -> dict[str, Any]:
        meta = self.get_metadata()
        from adapters.base import ModelCapabilityDeclaration

        declaration = ModelCapabilityDeclaration(
            supported_languages=meta.supported_languages,
            voice_cloning_support=True,
            reference_audio_requirements={
                "min_duration_seconds": 1.5,
                "max_duration_seconds": 120.0,
                "recommended_sample_rate": 16000,
                "formats": ["wav", "flac", "mp3"],
                "transcript_optional": True,
            },
            emotion_control_support={
                "supported": True,
                "mode": "prompt_guided",
                "native_tags": False,
                "notes": "Guided via voice_design_prompt; no discrete SSML emotion tags.",
            },
            speaking_rate_support={
                "supported": True,
                "mode": "dsp_post_processing",
                "min_rate": 0.75,
                "max_rate": 1.35,
            },
            pitch_intensity_support={
                "supported": True,
                "mode": "cfg_and_prompt",
                "cfg_range": [0.5, 5.0],
                "direct_pitch_hz": False,
            },
            pause_control_support={
                "supported": True,
                "mode": "segment_silence_padding",
                "inline_ssml_break": False,
            },
            sample_rates=meta.supported_sample_rates,
            hardware_requirements=meta.hardware_requirements,
            model_version=meta.version,
            license=meta.license_name,
            known_limitations=meta.known_limitations,
        )
        return {
            **declaration.to_dict(),
            "cloning_modes": meta.supported_cloning_modes,
            "native_expression_controls": meta.native_expression_controls,
            "supports_streaming": True,
        }

    def prepare_voice_reference(self, audio: Path, transcript: str | None = None) -> dict[str, Any]:
        if not audio.exists():
            raise FileNotFoundError(f"Reference audio not found: {audio}")
        return {
            "reference_wav_path": str(audio),
            "prompt_wav_path": str(audio) if transcript else None,
            "prompt_text": transcript,
        }

    def generate(self, request: dict[str, Any]) -> dict[str, Any]:
        if self._model is None:
            raise RuntimeError("VoxCPM 2 model is not loaded. Load the model before generating.")

        text = str(request.get("text", "")).strip()
        if not text:
            raise ValueError("Generation text cannot be empty.")

        voice_design_prompt = str(request.get("voice_design_prompt") or "").strip()
        formatted_text = f"({voice_design_prompt}){text}" if voice_design_prompt else text

        wav = self._model.generate(
            text=formatted_text,
            reference_wav_path=request.get("reference_wav_path"),
            prompt_wav_path=request.get("prompt_wav_path"),
            prompt_text=request.get("prompt_text"),
            cfg_value=float(request.get("cfg_value", 2.0)),
            inference_timesteps=int(request.get("inference_timesteps", 10)),
            seed=int(request.get("seed", 42)),
        )

        audio_array = np.asarray(wav, dtype=np.float32)
        if audio_array.ndim > 1:
            audio_array = audio_array.squeeze()

        if audio_array.size == 0 or not np.all(np.isfinite(audio_array)):
            raise RuntimeError("VoxCPM 2 produced empty or non-finite audio output.")

        duration_seconds = float(audio_array.shape[0]) / float(self._sample_rate)
        return {
            "audio": audio_array,
            "sample_rate": self._sample_rate,
            "duration_seconds": duration_seconds,
        }

    def validate_output(self, audio: Path) -> bool:
        if not audio.exists() or audio.stat().st_size <= 44:
            return False
        try:
            import soundfile as sf

            data, sr = sf.read(str(audio))
            return sr > 0 and len(data) > 0
        except Exception:
            return False
