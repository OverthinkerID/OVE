from __future__ import annotations

import platform
import subprocess
from dataclasses import asdict, dataclass
from pathlib import Path

from app.core.storage import get_disk_usage_bytes


@dataclass(frozen=True)
class HardwareProfile:
    os_name: str
    os_version: str
    architecture: str
    cpu_model: str
    cpu_cores: int
    total_ram_bytes: int
    gpu_backend: str
    gpu_name: str | None
    cuda_available: bool
    mps_available: bool
    disk_free_bytes: int
    disk_total_bytes: int

    def to_dict(self) -> dict:
        return asdict(self)


def _detect_total_ram_bytes() -> int:
    system = platform.system()
    if system == "Darwin":
        try:
            output = subprocess.check_output(["sysctl", "-n", "hw.memsize"], text=True).strip()
            return int(output)
        except Exception:
            return 0
    if system == "Linux":
        try:
            with open("/proc/meminfo", encoding="utf-8") as handle:
                for line in handle:
                    if line.startswith("MemTotal:"):
                        kb = int(line.split()[1])
                        return kb * 1024
        except Exception:
            return 0
    return 0


def _detect_cpu_model() -> str:
    if platform.system() == "Darwin":
        try:
            output = subprocess.check_output(
                ["sysctl", "-n", "machdep.cpu.brand_string"], text=True
            ).strip()
            if output:
                return output
        except Exception:
            pass
    return platform.processor() or platform.machine()


def detect_hardware(storage_root: Path) -> HardwareProfile:
    import os

    disk = get_disk_usage_bytes(storage_root)
    arch = platform.machine()
    system = platform.system()

    cuda_available = False
    mps_available = False
    gpu_backend = "cpu"
    gpu_name: str | None = None

    try:
        import torch  # type: ignore[import-not-found]

        cuda_available = bool(torch.cuda.is_available())
        if cuda_available:
            gpu_backend = "cuda"
            gpu_name = torch.cuda.get_device_name(0)
        elif hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
            mps_available = True
            gpu_backend = "mps"
            gpu_name = "Apple Silicon GPU (MPS)"
    except ImportError:
        if system == "Darwin" and arch == "arm64":
            gpu_backend = "mps_capable_torch_not_installed"
            gpu_name = "Apple Silicon (PyTorch not installed yet)"

    return HardwareProfile(
        os_name=system,
        os_version=platform.release(),
        architecture=arch,
        cpu_model=_detect_cpu_model(),
        cpu_cores=os.cpu_count() or 1,
        total_ram_bytes=_detect_total_ram_bytes(),
        gpu_backend=gpu_backend,
        gpu_name=gpu_name,
        cuda_available=cuda_available,
        mps_available=mps_available,
        disk_free_bytes=disk["free_bytes"],
        disk_total_bytes=disk["total_bytes"],
    )
