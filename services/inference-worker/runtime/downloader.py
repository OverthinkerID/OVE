from __future__ import annotations

import hashlib
import json
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

HF_REPO_BY_SLUG: dict[str, str] = {
    "voxcpm-2": "openbmb/VoxCPM2",
}


@dataclass(frozen=True)
class InstallationVerification:
    valid: bool
    reason: str
    file_count: int
    total_size_bytes: int
    manifest_sha256: str | None = None


def _compute_file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


class ModelDownloader:
    """Downloads and verifies model snapshots into OVE-Data/models/."""

    def __init__(self, models_root: Path) -> None:
        self.models_root = models_root
        self.models_root.mkdir(parents=True, exist_ok=True)
        self.registry_file = self.models_root / "registry.json"

    def get_model_dir(self, slug: str) -> Path:
        return self.models_root / slug

    def verify_installation(self, slug: str) -> InstallationVerification:
        model_dir = self.get_model_dir(slug)
        if not model_dir.exists():
            return InstallationVerification(
                valid=False,
                reason=f"Model directory not found at {model_dir}",
                file_count=0,
                total_size_bytes=0,
            )

        files = [
            p
            for p in model_dir.rglob("*")
            if p.is_file() and not p.name.startswith(".") and ".cache" not in p.parts
        ]
        if not files:
            return InstallationVerification(
                valid=False,
                reason="Model directory contains no downloaded files.",
                file_count=0,
                total_size_bytes=0,
            )

        has_config = any(
            p.name in ("config.json", "model_config.json", "hparams.yaml") for p in files
        )
        has_weights = any(
            p.suffix in (".safetensors", ".pt", ".pth", ".bin", ".ckpt") and p.stat().st_size > 0
            for p in files
        )
        total_bytes = sum(p.stat().st_size for p in files)

        if not has_config or not has_weights:
            return InstallationVerification(
                valid=False,
                reason="Incomplete model installation: missing config or weight files.",
                file_count=len(files),
                total_size_bytes=total_bytes,
            )

        manifest_hash = hashlib.sha256(
            "|".join(
                f"{p.relative_to(model_dir)}:{p.stat().st_size}" for p in sorted(files)
            ).encode()
        ).hexdigest()

        return InstallationVerification(
            valid=True,
            reason="Verified config and weight files present.",
            file_count=len(files),
            total_size_bytes=total_bytes,
            manifest_sha256=manifest_hash,
        )

    def download_model(
        self,
        slug: str,
        progress_cb: Callable[[str], None] | None = None,
    ) -> InstallationVerification:
        repo_id = HF_REPO_BY_SLUG.get(slug)
        if not repo_id:
            raise ValueError(f"No Hugging Face repository configured for model '{slug}'.")

        target_dir = self.get_model_dir(slug)
        target_dir.mkdir(parents=True, exist_ok=True)

        if progress_cb:
            progress_cb(f"Downloading {repo_id} to {target_dir}...")

        from huggingface_hub import snapshot_download

        snapshot_download(
            repo_id=repo_id,
            local_dir=str(target_dir),
        )

        verification = self.verify_installation(slug)
        if not verification.valid:
            raise RuntimeError(f"Model verification failed after download: {verification.reason}")

        self._update_registry_manifest(slug, repo_id, target_dir, verification)
        return verification

    def _update_registry_manifest(
        self,
        slug: str,
        repo_id: str,
        target_dir: Path,
        verification: InstallationVerification,
    ) -> None:
        data: dict[str, dict] = {}
        if self.registry_file.exists():
            try:
                data = json.loads(self.registry_file.read_text(encoding="utf-8"))
            except Exception:
                data = {}

        data[slug] = {
            "repo_id": repo_id,
            "install_path": str(target_dir),
            "file_count": verification.file_count,
            "total_size_bytes": verification.total_size_bytes,
            "manifest_sha256": verification.manifest_sha256,
            "verified_at": datetime.now(UTC).isoformat(),
        }
        self.registry_file.write_text(json.dumps(data, indent=2), encoding="utf-8")
