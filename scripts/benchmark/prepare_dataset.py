from __future__ import annotations

import json
import random
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import soundfile as sf


class DatasetValidationError(ValueError):
    """Raised when dataset manifest entries fail integrity, consent, or format validation."""


@dataclass(frozen=True)
class DatasetEntry:
    utterance_id: str
    speaker_id: str
    audio_path: str
    transcript: str
    language: str
    consent_status: str
    duration_seconds: float
    sample_rate: int


def validate_dataset_manifest(
    manifest_path: Path,
    dataset_root: Path | None = None,
    min_duration_s: float = 1.0,
    max_duration_s: float = 30.0,
) -> list[DatasetEntry]:
    if not manifest_path.exists():
        raise DatasetValidationError(f"Manifest file not found: {manifest_path}")

    root = dataset_root or manifest_path.parent
    entries: list[DatasetEntry] = []
    seen_ids: set[str] = set()
    seen_paths: set[str] = set()

    for line_no, raw_line in enumerate(
        manifest_path.read_text(encoding="utf-8").splitlines(), start=1
    ):
        line = raw_line.strip()
        if not line:
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            raise DatasetValidationError(f"Line {line_no}: invalid JSON ({exc})") from exc

        uid = str(row.get("utterance_id", "")).strip()
        speaker_id = str(row.get("speaker_id", "")).strip()
        rel_audio = str(row.get("audio_path", "")).strip()
        transcript = str(row.get("transcript", "")).strip()
        language = str(row.get("language", "id-ID")).strip()
        consent_status = str(row.get("consent_status", "")).strip()

        if not uid or not speaker_id:
            raise DatasetValidationError(f"Line {line_no}: utterance_id and speaker_id required.")
        if uid in seen_ids:
            raise DatasetValidationError(f"Line {line_no}: duplicate utterance_id '{uid}'.")
        if consent_status != "authorized":
            raise DatasetValidationError(
                f"Line {line_no}: consent_status must be 'authorized' (got '{consent_status}')."
            )
        if not transcript:
            raise DatasetValidationError(f"Line {line_no}: transcript cannot be empty.")

        audio_path = (root / rel_audio).resolve()
        if not audio_path.exists():
            raise DatasetValidationError(f"Line {line_no}: audio file missing: {audio_path}")
        resolved_str = str(audio_path)
        if resolved_str in seen_paths:
            raise DatasetValidationError(
                f"Line {line_no}: duplicate audio_path '{rel_audio}' across entries."
            )

        try:
            info = sf.info(resolved_str)
        except Exception as exc:
            raise DatasetValidationError(
                f"Line {line_no}: unreadable audio file '{rel_audio}': {exc}"
            ) from exc

        if info.duration < min_duration_s or info.duration > max_duration_s:
            raise DatasetValidationError(
                f"Line {line_no}: duration {info.duration:.2f}s outside "
                f"[{min_duration_s}s, {max_duration_s}s]."
            )

        seen_ids.add(uid)
        seen_paths.add(resolved_str)
        entries.append(
            DatasetEntry(
                utterance_id=uid,
                speaker_id=speaker_id,
                audio_path=resolved_str,
                transcript=transcript,
                language=language,
                consent_status=consent_status,
                duration_seconds=round(float(info.duration), 3),
                sample_rate=int(info.samplerate),
            )
        )

    if not entries:
        raise DatasetValidationError("Dataset manifest contains zero valid entries.")
    return entries


def split_dataset_leak_free(
    entries: list[DatasetEntry],
    seed: int = 42,
    train_ratio: float = 0.8,
    val_ratio: float = 0.1,
) -> dict[str, list[DatasetEntry]]:
    if len(entries) < 3:
        raise DatasetValidationError("At least 3 entries are required for train/val/test split.")

    ordered = sorted(entries, key=lambda e: e.utterance_id)
    rng = random.Random(seed)
    rng.shuffle(ordered)

    n = len(ordered)
    n_train = max(1, int(n * train_ratio))
    n_val = max(1, int(n * val_ratio))
    if n_train + n_val >= n:
        n_train = max(1, n - 2)
        n_val = 1

    return {
        "train": ordered[:n_train],
        "validation": ordered[n_train : n_train + n_val],
        "test": ordered[n_train + n_val :],
    }


def generate_training_config(
    output_dir: Path,
    splits: dict[str, list[DatasetEntry]],
    base_model: str = "openbmb/VoxCPM2",
    seed: int = 42,
    learning_rate: float = 1e-4,
    lora_rank: int = 32,
    epochs: int = 10,
) -> dict[str, Any]:
    output_dir.mkdir(parents=True, exist_ok=True)
    split_files: dict[str, str] = {}
    for split_name, items in splits.items():
        split_file = output_dir / f"{split_name}.jsonl"
        split_file.write_text(
            "\n".join(json.dumps(asdict(item)) for item in items) + "\n",
            encoding="utf-8",
        )
        split_files[split_name] = str(split_file)

    config: dict[str, Any] = {
        "schema_version": "ove-finetune-v1",
        "base_model": base_model,
        "language": "id-ID",
        "sample_rate": 48000,
        "seed": seed,
        "lora": {
            "rank": lora_rank,
            "alpha": lora_rank * 2,
            "target_modules": ["lm_proj", "dit_attn"],
        },
        "training": {
            "learning_rate": learning_rate,
            "epochs": epochs,
            "batch_size": 2,
            "gradient_accumulation_steps": 4,
            "mixed_precision": "bf16",
        },
        "splits": split_files,
        "counts": {k: len(v) for k, v in splits.items()},
    }
    (output_dir / "training_config.json").write_text(json.dumps(config, indent=2), encoding="utf-8")
    return config
