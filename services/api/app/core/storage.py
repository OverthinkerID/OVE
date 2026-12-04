from __future__ import annotations

import os
import shutil
import tempfile
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class StoragePaths:
    root: Path
    database: Path
    models: Path
    voices: Path
    projects: Path
    exports: Path
    cache: Path
    logs: Path
    backups: Path


def ensure_storage_layout(root: Path) -> StoragePaths:
    paths = StoragePaths(
        root=root,
        database=root / "database",
        models=root / "models",
        voices=root / "voices",
        projects=root / "projects",
        exports=root / "exports",
        cache=root / "cache",
        logs=root / "logs",
        backups=root / "backups",
    )
    for directory in (
        paths.root,
        paths.database,
        paths.models,
        paths.voices,
        paths.projects,
        paths.exports,
        paths.cache,
        paths.logs,
        paths.backups,
    ):
        directory.mkdir(parents=True, exist_ok=True)
    return paths


def get_disk_usage_bytes(path: Path) -> dict[str, int]:
    target = path if path.exists() else path.parent
    usage = shutil.disk_usage(target)
    return {
        "total_bytes": usage.total,
        "used_bytes": usage.used,
        "free_bytes": usage.free,
    }


def atomic_write_bytes(destination: Path, data: bytes) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(dir=str(destination.parent), prefix=".tmp_ove_")
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_path, destination)
    except Exception:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)
        raise
