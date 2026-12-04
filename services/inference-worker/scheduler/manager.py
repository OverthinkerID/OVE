from __future__ import annotations

import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import soundfile as sf
from database.schemas.models import (
    AudioAsset,
    GenerationJob,
    ModelInstallation,
    ModelRecord,
    VoiceReference,
)
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from runtime.registry import ModelRegistry


class InferenceManager:
    """Runs model downloads and neural TTS generation in a background worker thread."""

    def __init__(
        self,
        registry: ModelRegistry,
        session_factory: sessionmaker,
        projects_root: Path,
        exports_root: Path,
    ) -> None:
        self.registry = registry
        self.session_factory = session_factory
        self.projects_root = projects_root
        self.exports_root = exports_root
        self._executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="ove-infer")

    def shutdown(self) -> None:
        self._executor.shutdown(wait=False)

    def submit_install(self, model_id: str, slug: str) -> None:
        with self.session_factory() as session:
            install = ModelInstallation(
                model_id=model_id,
                install_path=str(self.registry.downloader.get_model_dir(slug)),
                status="downloading",
            )
            session.add(install)
            session.commit()
            install_id = install.id

        self._executor.submit(self._run_install, install_id, slug)

    def _run_install(self, install_id: str, slug: str) -> None:
        try:
            verification = self.registry.downloader.download_model(slug)
            with self.session_factory() as session:
                install = session.execute(
                    select(ModelInstallation).where(ModelInstallation.id == install_id)
                ).scalar_one()
                install.status = "installed"
                install.checksum_sha256 = verification.manifest_sha256
                install.size_bytes = verification.total_size_bytes
                install.verified_at = datetime.now(UTC)
                install.error_message = None
                session.commit()
        except Exception as exc:
            with self.session_factory() as session:
                install = session.execute(
                    select(ModelInstallation).where(ModelInstallation.id == install_id)
                ).scalar_one()
                install.status = "error"
                install.error_message = str(exc)
                session.commit()

    def submit_generation(
        self,
        model_slug: str,
        text: str,
        project_id: str | None = None,
        voice_profile_id: str | None = None,
        voice_design_prompt: str | None = None,
        cfg_value: float = 2.0,
        inference_timesteps: int = 10,
        seed: int = 42,
    ) -> GenerationJob:
        state = self.registry.get_state(model_slug)
        if state.runtime_status != "loaded":
            raise RuntimeError(
                f"Model '{model_slug}' is not loaded (current status: {state.runtime_status}). "
                "Install and load the model in AI Engine Manager before generating."
            )

        conditioning: dict[str, Any] = {}
        if voice_profile_id:
            with self.session_factory() as session:
                ref = (
                    session.execute(
                        select(VoiceReference)
                        .where(VoiceReference.voice_profile_id == voice_profile_id)
                        .order_by(
                            VoiceReference.is_primary.desc(), VoiceReference.created_at.desc()
                        )
                    )
                    .scalars()
                    .first()
                )
                if ref is None:
                    raise RuntimeError(
                        f"VoiceProfile '{voice_profile_id}' has no reference audio attached."
                    )
                adapter = self.registry.get_adapter(model_slug)
                conditioning = adapter.prepare_voice_reference(
                    Path(ref.storage_path), transcript=ref.transcript
                )

        request_payload: dict[str, Any] = {
            "text": text,
            "voice_design_prompt": voice_design_prompt,
            "cfg_value": cfg_value,
            "inference_timesteps": inference_timesteps,
            "seed": seed,
            **conditioning,
        }

        with self.session_factory() as session:
            job = GenerationJob(
                project_id=project_id,
                voice_profile_id=voice_profile_id,
                model_slug=model_slug,
                execution_route="local",
                status="queued",
                progress_percent=0.0,
                request_payload=request_payload,
            )
            session.add(job)
            session.commit()
            session.refresh(job)
            job_id = job.id

        self._executor.submit(self._run_generation, job_id)
        return job

    def _run_generation(self, job_id: str) -> None:
        with self.session_factory() as session:
            job = session.execute(
                select(GenerationJob).where(GenerationJob.id == job_id)
            ).scalar_one()
            job.status = "running"
            job.progress_percent = 15.0
            job.started_at = datetime.now(UTC)
            payload: dict[str, Any] = dict(job.request_payload or {})
            model_slug = job.model_slug
            project_id = job.project_id
            session.commit()

        try:
            adapter = self.registry.get_adapter(model_slug)
            result = adapter.generate(payload)

            audio_data = result["audio"]
            sample_rate = int(result["sample_rate"])
            duration_seconds = float(result["duration_seconds"])

            asset_id = str(uuid.uuid4())
            if project_id:
                target_dir = self.projects_root / project_id / "audio"
            else:
                target_dir = self.exports_root
            target_dir.mkdir(parents=True, exist_ok=True)
            out_path = target_dir / f"{asset_id}.wav"

            sf.write(str(out_path), audio_data, sample_rate, subtype="PCM_16")
            if not adapter.validate_output(out_path):
                raise RuntimeError("Generated WAV file failed output integrity validation.")

            size_bytes = out_path.stat().st_size

            with self.session_factory() as session:
                asset = AudioAsset(
                    id=asset_id,
                    project_id=project_id,
                    generation_job_id=job_id,
                    asset_type="tts_generation",
                    storage_path=str(out_path),
                    audio_format="wav",
                    sample_rate=sample_rate,
                    channels=1,
                    duration_seconds=duration_seconds,
                    size_bytes=size_bytes,
                )
                session.add(asset)

                job = session.execute(
                    select(GenerationJob).where(GenerationJob.id == job_id)
                ).scalar_one()
                job.status = "completed"
                job.progress_percent = 100.0
                job.completed_at = datetime.now(UTC)
                job.error_message = None
                session.commit()
        except Exception as exc:
            with self.session_factory() as session:
                job = session.execute(
                    select(GenerationJob).where(GenerationJob.id == job_id)
                ).scalar_one()
                job.status = "failed"
                job.error_message = str(exc)
                job.completed_at = datetime.now(UTC)
                session.commit()

    def sync_installed_models_on_boot(self) -> None:
        """Reconcile registry.json / local model directories with DB without loading weights."""
        with self.session_factory() as session:
            models = session.execute(select(ModelRecord)).scalars().all()
            for model in models:
                if not self.registry.has_adapter(model.slug):
                    continue
                verification = self.registry.downloader.verify_installation(model.slug)
                latest = (
                    session.execute(
                        select(ModelInstallation)
                        .where(ModelInstallation.model_id == model.id)
                        .order_by(ModelInstallation.updated_at.desc())
                    )
                    .scalars()
                    .first()
                )
                if verification.valid and (latest is None or latest.status != "installed"):
                    session.add(
                        ModelInstallation(
                            model_id=model.id,
                            install_path=str(self.registry.downloader.get_model_dir(model.slug)),
                            status="installed",
                            checksum_sha256=verification.manifest_sha256,
                            size_bytes=verification.total_size_bytes,
                            verified_at=datetime.now(UTC),
                        )
                    )
            session.commit()
