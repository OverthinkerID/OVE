from __future__ import annotations

import base64
import importlib.util
import sys
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx
import soundfile as sf
from database.schemas.models import (
    AudioAsset,
    AuditLog,
    GenerationJob,
    ModelInstallation,
    ModelRecord,
    PronunciationRule,
    ScriptSegment,
    VoiceReference,
)
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from runtime.registry import ModelRegistry
from scheduler.router import HybridConfig, select_execution_route


def _load_director_module():
    director_path = (
        Path(__file__).resolve().parents[3] / "engines" / "voice-direction" / "director.py"
    )
    if "ove_voice_director" not in sys.modules:
        spec = importlib.util.spec_from_file_location("ove_voice_director", director_path)
        if spec is not None and spec.loader is not None:
            mod = importlib.util.module_from_spec(spec)
            sys.modules["ove_voice_director"] = mod
            spec.loader.exec_module(mod)
    return sys.modules.get("ove_voice_director")


class InferenceManager:
    """Runs model downloads and hybrid local/cloud TTS generation in background threads."""

    def __init__(
        self,
        registry: ModelRegistry,
        session_factory: sessionmaker,
        projects_root: Path,
        exports_root: Path,
        hybrid_config: HybridConfig | None = None,
    ) -> None:
        self.registry = registry
        self.session_factory = session_factory
        self.projects_root = projects_root
        self.exports_root = exports_root
        self.hybrid_config = hybrid_config or HybridConfig()
        self.cloud_transport: httpx.BaseTransport | None = None
        self._cancelled_jobs: set[str] = set()
        self._cancel_lock = threading.Lock()
        self._install_executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="ove-install")
        self._executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="ove-infer")

    def shutdown(self) -> None:
        self._install_executor.shutdown(wait=False)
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

        self._install_executor.submit(self._run_install, install_id, slug)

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

    def _load_nlp_pipeline_module(self):
        pipe_path = (
            Path(__file__).resolve().parents[3] / "engines" / "indonesian-nlp" / "pipeline.py"
        )
        if "ove_id_pipeline" not in sys.modules:
            spec = importlib.util.spec_from_file_location("ove_id_pipeline", pipe_path)
            if spec is not None and spec.loader is not None:
                mod = importlib.util.module_from_spec(spec)
                sys.modules["ove_id_pipeline"] = mod
                spec.loader.exec_module(mod)
        return sys.modules.get("ove_id_pipeline")

    def _run_nlp_pipeline(
        self,
        text: str,
        project_id: str | None = None,
        profile_id: str = "documentary",
        model_slug: str = "voxcpm-2",
    ) -> dict[str, Any]:
        repo_root = str(Path(__file__).resolve().parents[3])
        if repo_root not in sys.path:
            sys.path.insert(0, repo_root)

        with self.session_factory() as session:
            rules = (
                session.execute(
                    select(PronunciationRule).where(
                        PronunciationRule.is_enabled.is_(True),
                        PronunciationRule.language == "id-ID",
                        PronunciationRule.verification_status == "verified",
                    )
                )
                .scalars()
                .all()
            )
            custom_rules = [
                {
                    "pattern": r.pattern,
                    "replacement": r.replacement,
                    "rule_type": r.rule_type,
                    "language": r.language,
                    "category": r.category,
                    "source": r.source,
                    "verification_status": r.verification_status,
                    "project_id": r.project_id or "",
                }
                for r in rules
                if r.project_id is None or (project_id is not None and r.project_id == project_id)
            ]

        try:
            from engines.olie import run_olie_pipeline

            olie_res = run_olie_pipeline(
                text,
                language="id-ID",
                custom_rules=custom_rules,
                project_id=project_id,
                profile_id=profile_id,
                model_slug=model_slug,
            )
            return dict(olie_res.to_dict())
        except Exception:
            pipe_mod = self._load_nlp_pipeline_module()
            if pipe_mod is None:
                return {"final_tts_text": text, "adapted_segments": []}
            res = pipe_mod.run_indonesian_nlp_pipeline(
                text,
                custom_rules=custom_rules,
                project_id=project_id,
                profile_id=profile_id,
                model_slug=model_slug,
            )
            return dict(res.to_dict())

    def _normalize_text(self, text: str) -> str:
        return str(self._run_nlp_pipeline(text).get("final_tts_text", text))

    def submit_generation(
        self,
        model_slug: str,
        text: str,
        project_id: str | None = None,
        segment_id: str | None = None,
        voice_profile_id: str | None = None,
        voice_design_prompt: str | None = None,
        direction_settings: dict[str, Any] | None = None,
        cfg_value: float = 2.0,
        inference_timesteps: int = 10,
        seed: int = 42,
        normalize_indonesian: bool = True,
        profile_id: str = "documentary",
        execution_route: str = "local",
    ) -> GenerationJob:
        decision = select_execution_route(
            requested_route=execution_route,
            model_slug=model_slug,
            has_private_audio=bool(voice_profile_id),
            config=self.hybrid_config,
            registry=self.registry,
        )

        nlp_metadata: dict[str, Any] | None = None
        if normalize_indonesian:
            nlp_res = self._run_nlp_pipeline(
                text,
                project_id=project_id,
                profile_id=profile_id,
                model_slug=model_slug,
            )
            effective_text = str(nlp_res.get("final_tts_text", text))
            nlp_metadata = {
                "profile_id": nlp_res.get("profile_id", profile_id),
                "normalized_text": nlp_res.get("normalized_text", effective_text),
                "g2p_ipa": nlp_res.get("g2p_ipa", ""),
                "ambiguous_resolutions": nlp_res.get("ambiguous_resolutions", []),
                "flagged_for_review": nlp_res.get("flagged_for_review", []),
                "adapted_segments": nlp_res.get("adapted_segments", []),
            }
        else:
            effective_text = text

        effective_prompt = voice_design_prompt
        effective_cfg = cfg_value
        direction_plan_dict: dict[str, Any] | None = None

        if direction_settings:
            director_mod = _load_director_module()
            if director_mod is not None:
                plan = director_mod.resolve_direction_plan(model_slug, direction_settings)
                direction_plan_dict = plan.to_dict()
                if not effective_prompt and plan.native_prompt:
                    effective_prompt = plan.native_prompt
                effective_cfg = plan.cfg_value
        elif not effective_prompt and nlp_metadata:
            adapted_segs = nlp_metadata.get("adapted_segments") or []
            if adapted_segs and isinstance(adapted_segs[0], dict):
                native_style = adapted_segs[0].get("native_style_prompt")
                if native_style:
                    effective_prompt = str(native_style)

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
                if decision.route == "local":
                    adapter = self.registry.get_adapter(model_slug)
                    conditioning = adapter.prepare_voice_reference(
                        Path(ref.storage_path), transcript=ref.transcript
                    )
                elif self.hybrid_config.allow_cloud_upload:
                    conditioning = {
                        "reference_wav_path": ref.storage_path,
                        "prompt_text": ref.transcript,
                    }

        request_payload: dict[str, Any] = {
            "text": effective_text,
            "raw_text": text,
            "nlp_metadata": nlp_metadata,
            "voice_design_prompt": effective_prompt,
            "direction_plan": direction_plan_dict,
            "cfg_value": effective_cfg,
            "inference_timesteps": inference_timesteps,
            "seed": seed,
            "route_reason": decision.reason,
            **conditioning,
        }

        with self.session_factory() as session:
            job = GenerationJob(
                project_id=project_id,
                segment_id=segment_id,
                voice_profile_id=voice_profile_id,
                model_slug=model_slug,
                execution_route=decision.route,
                status="queued",
                progress_percent=0.0,
                request_payload=request_payload,
            )
            session.add(job)
            session.flush()
            session.add(
                AuditLog(
                    action="inference.routed",
                    resource_type="generation_job",
                    resource_id=job.id,
                    details={
                        "route": decision.route,
                        "reason": decision.reason,
                        "local_only": self.hybrid_config.local_only,
                        "has_private_audio": bool(voice_profile_id),
                    },
                )
            )
            if segment_id:
                seg = session.execute(
                    select(ScriptSegment).where(ScriptSegment.id == segment_id)
                ).scalar_one_or_none()
                if seg is not None:
                    seg.status = "queued"
            session.commit()
            session.refresh(job)
            job_id = job.id

        self._executor.submit(self._run_generation, job_id)
        return job

    def cancel_job(self, job_id: str) -> GenerationJob:
        with self._cancel_lock:
            self._cancelled_jobs.add(job_id)

        with self.session_factory() as session:
            job: GenerationJob | None = session.execute(
                select(GenerationJob).where(GenerationJob.id == job_id)
            ).scalar_one_or_none()
            if job is None:
                raise KeyError(job_id)
            if job.status in ("queued", "running"):
                job.status = "cancelled"
                job.completed_at = datetime.now(UTC)
                job.error_message = "Cancelled by user."
                if job.segment_id:
                    seg = session.execute(
                        select(ScriptSegment).where(ScriptSegment.id == job.segment_id)
                    ).scalar_one_or_none()
                    if seg is not None:
                        seg.status = "pending"
                session.commit()
                session.refresh(job)
            return job

    def retry_job(self, job_id: str) -> GenerationJob:
        with self.session_factory() as session:
            job: GenerationJob | None = session.execute(
                select(GenerationJob).where(GenerationJob.id == job_id)
            ).scalar_one_or_none()
            if job is None:
                raise KeyError(job_id)
            if job.status not in ("failed", "cancelled"):
                raise RuntimeError(
                    f"Only failed or cancelled jobs can be retried (status: {job.status})."
                )
            with self._cancel_lock:
                self._cancelled_jobs.discard(job_id)
            job.status = "queued"
            job.progress_percent = 0.0
            job.error_message = None
            job.completed_at = None
            if job.segment_id:
                seg = session.execute(
                    select(ScriptSegment).where(ScriptSegment.id == job.segment_id)
                ).scalar_one_or_none()
                if seg is not None:
                    seg.status = "queued"
            session.commit()
            session.refresh(job)

        self._executor.submit(self._run_generation, job_id)
        return job

    def _is_cancelled(self, job_id: str) -> bool:
        with self._cancel_lock:
            return job_id in self._cancelled_jobs

    def _run_cloud_wav_bytes(
        self,
        model_slug: str,
        payload: dict[str, Any],
        voice_profile_id: str | None = None,
    ) -> bytes:
        endpoint = self.hybrid_config.cloud_endpoint.rstrip("/")
        headers: dict[str, str] = {"Content-Type": "application/json"}
        if self.hybrid_config.cloud_auth_token:
            headers["Authorization"] = f"Bearer {self.hybrid_config.cloud_auth_token}"

        cloud_body: dict[str, Any] = {
            "model_slug": model_slug,
            "text": payload["text"],
            "voice_profile_id": voice_profile_id,
            "cfg_value": payload.get("cfg_value", 2.0),
            "direction_plan": payload.get("direction_plan"),
        }
        if self.hybrid_config.allow_cloud_upload and payload.get("reference_wav_path"):
            ref_path = Path(str(payload["reference_wav_path"]))
            if ref_path.exists():
                cloud_body["reference_wav_base64"] = base64.b64encode(ref_path.read_bytes()).decode(
                    "ascii"
                )
                cloud_body["prompt_text"] = payload.get("prompt_text")

        last_exc: Exception | None = None
        attempts = 1 + max(0, self.hybrid_config.max_retries)
        for _ in range(attempts):
            try:
                client_kwargs: dict[str, Any] = {
                    "timeout": self.hybrid_config.request_timeout_seconds
                }
                if self.cloud_transport is not None:
                    client_kwargs["transport"] = self.cloud_transport
                with httpx.Client(**client_kwargs) as client:
                    resp = client.post(
                        f"{endpoint}/api/v1/cloud/synthesize",
                        headers=headers,
                        json=cloud_body,
                    )
                    resp.raise_for_status()
                    return resp.content
            except Exception as exc:
                last_exc = exc
        raise RuntimeError(f"Cloud inference failed after {attempts} attempt(s): {last_exc}")

    def _run_generation(self, job_id: str) -> None:
        if self._is_cancelled(job_id):
            return

        with self.session_factory() as session:
            job = session.execute(
                select(GenerationJob).where(GenerationJob.id == job_id)
            ).scalar_one()
            if job.status == "cancelled":
                return
            job.status = "running"
            job.progress_percent = 15.0
            job.started_at = datetime.now(UTC)
            payload: dict[str, Any] = dict(job.request_payload or {})
            model_slug = job.model_slug
            project_id = job.project_id
            segment_id = job.segment_id
            voice_profile_id = job.voice_profile_id
            route = job.execution_route
            if segment_id:
                seg = session.execute(
                    select(ScriptSegment).where(ScriptSegment.id == segment_id)
                ).scalar_one_or_none()
                if seg is not None:
                    seg.status = "running"
            session.commit()

        out_path: Path | None = None
        try:
            if self._is_cancelled(job_id):
                return

            asset_id = str(uuid.uuid4())
            target_dir = (
                self.projects_root / project_id / "audio" if project_id else self.exports_root
            )
            target_dir.mkdir(parents=True, exist_ok=True)
            out_path = target_dir / f"{asset_id}.wav"

            if route == "cloud":
                try:
                    wav_bytes = self._run_cloud_wav_bytes(
                        model_slug, payload, voice_profile_id=voice_profile_id
                    )
                    out_path.write_bytes(wav_bytes)
                    info = sf.info(str(out_path))
                    sample_rate = int(info.samplerate)
                    duration_seconds = float(info.duration)
                except Exception as cloud_exc:
                    if (
                        self.hybrid_config.fallback_to_local
                        and self.registry.get_state(model_slug).runtime_status == "loaded"
                    ):
                        route = "local_fallback"
                        with self.session_factory() as audit_session:
                            audit_session.add(
                                AuditLog(
                                    action="inference.fallback_to_local",
                                    resource_type="generation_job",
                                    resource_id=job_id,
                                    details={
                                        "model_slug": model_slug,
                                        "reason": str(cloud_exc),
                                    },
                                )
                            )
                            audit_session.commit()
                    else:
                        raise

            if route in ("local", "local_fallback"):
                adapter = self.registry.get_adapter(model_slug)
                result = adapter.generate(payload)

                if self._is_cancelled(job_id):
                    return

                audio_data = result["audio"]
                sample_rate = int(result["sample_rate"])

                plan_dict = payload.get("direction_plan")
                if isinstance(plan_dict, dict):
                    director_mod = _load_director_module()
                    if director_mod is not None:
                        plan = director_mod.DirectionPlan(**plan_dict)
                        audio_data = director_mod.apply_post_processing(
                            audio_data, sample_rate, plan
                        )

                duration_seconds = float(len(audio_data)) / float(sample_rate)
                sf.write(str(out_path), audio_data, sample_rate, subtype="PCM_16")
                if not adapter.validate_output(out_path):
                    raise RuntimeError("Generated WAV file failed output integrity validation.")

            if self._is_cancelled(job_id):
                out_path.unlink(missing_ok=True)
                return

            size_bytes = out_path.stat().st_size

            with self.session_factory() as session:
                asset = AudioAsset(
                    id=asset_id,
                    project_id=project_id,
                    generation_job_id=job_id,
                    asset_type="segment_audio" if segment_id else "tts_generation",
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
                job.execution_route = route
                job.status = "completed"
                job.progress_percent = 100.0
                job.completed_at = datetime.now(UTC)
                job.error_message = None

                if segment_id:
                    seg = session.execute(
                        select(ScriptSegment).where(ScriptSegment.id == segment_id)
                    ).scalar_one_or_none()
                    if seg is not None:
                        seg.status = "completed"
                        seg.duration_seconds = round(duration_seconds, 3)

                session.commit()
        except Exception as exc:
            if out_path is not None and out_path.exists():
                out_path.unlink(missing_ok=True)
            with self.session_factory() as session:
                job = session.execute(
                    select(GenerationJob).where(GenerationJob.id == job_id)
                ).scalar_one()
                if job.status != "cancelled":
                    job.status = "failed"
                    job.error_message = str(exc)
                    job.completed_at = datetime.now(UTC)
                    if segment_id:
                        seg = session.execute(
                            select(ScriptSegment).where(ScriptSegment.id == segment_id)
                        ).scalar_one_or_none()
                        if seg is not None:
                            seg.status = "failed"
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
