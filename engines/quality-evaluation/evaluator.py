from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from typing import Any

import soundfile as sf

_REPO_ROOT = Path(__file__).resolve().parents[2]


def _load_module(name: str, path: Path) -> Any:
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load module {name} from {path}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def evaluate_audio_quality(
    audio_path: Path,
    reference_path: Path | None = None,
) -> dict[str, Any]:
    """Evaluate technical audio quality, loudness, and optional speaker similarity."""
    if not audio_path.exists():
        raise FileNotFoundError(f"Audio file not found: {audio_path}")

    analyzer = _load_module(
        "ove_voice_analyzer",
        _REPO_ROOT / "engines" / "voice-cloning" / "analyzer.py",
    )
    composer = _load_module(
        "ove_audio_composer",
        _REPO_ROOT / "engines" / "audio-composer" / "composer.py",
    )

    analysis = analyzer.analyze_audio_file(audio_path)
    data, _sr = sf.read(str(audio_path), dtype="float32", always_2d=False)
    loudness = composer.measure_loudness(data)

    result: dict[str, Any] = {
        "audio_path": str(audio_path),
        "sample_rate": analysis.sample_rate,
        "channels": analysis.channels,
        "duration_seconds": analysis.duration_seconds,
        "estimated_snr_db": analysis.estimated_snr_db,
        "is_clipping": analysis.is_clipping,
        "quality_score": analysis.quality_score,
        "readiness": analysis.readiness,
        "loudness": loudness,
        "warnings": list(analysis.warnings),
    }

    if reference_path is not None and reference_path.exists():
        identity = _load_module(
            "ove_voice_identity",
            _REPO_ROOT / "engines" / "voice-cloning" / "identity.py",
        )
        id_res = identity.evaluate_speaker_identity(reference_path, audio_path)
        result["speaker_identity"] = id_res.to_dict()

    return result


def evaluate_nlp_quality(fixture_path: Path | None = None) -> dict[str, Any]:
    """Run Indonesian NLP 500-sentence evaluation benchmark."""
    target = fixture_path or (_REPO_ROOT / "tests" / "fixtures" / "indonesian_nlp_eval_500.json")
    if not target.exists():
        return {
            "available": False,
            "fixture_path": str(target),
            "total": 0,
            "passed": 0,
            "pass_rate": 0.0,
            "avg_latency_ms": 0.0,
        }

    eval_mod = _load_module(
        "ove_id_evaluation",
        _REPO_ROOT / "engines" / "indonesian-nlp" / "evaluation.py",
    )
    report = eval_mod.run_nlp_evaluation(target)
    total = int(report.total_cases)
    passed = int(report.passed_cases)
    return {
        "available": True,
        "fixture_path": str(target),
        "total": total,
        "passed": passed,
        "pass_rate": round(float(passed / max(1, total)), 4),
        "avg_latency_ms": round(float(report.average_latency_ms), 4),
        "categories": dict(report.category_breakdown),
    }


def evaluate_system_quality(
    audio_path: Path | None = None,
    reference_path: Path | None = None,
    include_nlp_eval: bool = True,
    runtime_metrics: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Produce unified quality evaluation report across audio, NLP, and runtime."""
    audio_report = (
        evaluate_audio_quality(audio_path, reference_path=reference_path)
        if audio_path is not None
        else None
    )
    nlp_report = evaluate_nlp_quality() if include_nlp_eval else None

    issues: list[str] = []
    if audio_report is not None:
        if audio_report["is_clipping"]:
            issues.append("Audio contains clipped samples.")
        if float(audio_report["quality_score"]) < 60.0:
            issues.append("Audio quality score below 60.0.")
        speaker = audio_report.get("speaker_identity")
        if isinstance(speaker, dict) and float(speaker.get("similarity_score", 1.0)) < 0.55:
            issues.append("Speaker identity similarity below 0.55.")

    if nlp_report is not None and nlp_report.get("available"):
        if float(nlp_report.get("pass_rate", 0.0)) < 0.95:
            issues.append("Indonesian NLP pass rate below 95%.")

    overall_status = "pass" if not issues else "warning"
    return {
        "overall_status": overall_status,
        "issues": issues,
        "audio_evaluation": audio_report,
        "nlp_evaluation": nlp_report,
        "runtime_metrics": runtime_metrics or {},
    }
