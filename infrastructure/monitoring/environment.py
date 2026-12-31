"""Collect a real environment report for FASE 0 diagnostics."""

from __future__ import annotations

import os
import platform
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

from infrastructure.configuration.loader import find_models_dir


def _run(command: list[str]) -> tuple[int, str]:
    try:
        completed = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired) as exc:
        return 1, str(exc)
    output = (completed.stdout or completed.stderr or "").strip()
    return completed.returncode, output


def _which(name: str) -> str | None:
    return shutil.which(name)


@dataclass
class CheckResult:
    name: str
    ok: bool
    detail: str
    required_for_phase_1: bool = False


@dataclass
class EnvironmentReport:
    checks: list[CheckResult] = field(default_factory=list)

    @property
    def ready_for_phase_1(self) -> bool:
        return all(check.ok for check in self.checks if check.required_for_phase_1)

    def render(self) -> str:
        lines = ["PIXEL — diagnóstico de ambiente", ""]
        for check in self.checks:
            status = "OK" if check.ok else "PENDENTE"
            lines.append(f"[{status}] {check.name}: {check.detail}")
        lines.append("")
        if self.ready_for_phase_1:
            lines.append("Ambiente mínimo da FASE 1: pronto.")
        else:
            lines.append("Ambiente mínimo da FASE 1: ainda há pendências.")
        return "\n".join(lines)


def collect_environment_report() -> EnvironmentReport:
    report = EnvironmentReport()

    python_ok = sys.version_info[:2] == (3, 12)
    report.checks.append(
        CheckResult(
            name="Python",
            ok=python_ok,
            detail=f"{platform.python_version()} ({sys.executable})",
            required_for_phase_1=True,
        )
    )

    report.checks.append(
        CheckResult(
            name="Sistema",
            ok=platform.system() == "Windows",
            detail=f"{platform.system()} {platform.release()} ({platform.machine()})",
            required_for_phase_1=True,
        )
    )

    gpu_code, gpu_out = _run(
        [
            "nvidia-smi",
            "--query-gpu=name,driver_version,memory.total,memory.used,memory.free",
            "--format=csv,noheader",
        ]
    )
    report.checks.append(
        CheckResult(
            name="GPU NVIDIA",
            ok=gpu_code == 0 and bool(gpu_out),
            detail=gpu_out or "nvidia-smi indisponível",
            required_for_phase_1=True,
        )
    )

    from ai.runtime.ollama import find_ollama_executable

    ollama_path = find_ollama_executable()
    ollama_detail = "não encontrado"
    ollama_ok = False
    if ollama_path:
        code, output = _run([str(ollama_path), "--version"])
        ollama_ok = code == 0
        ollama_detail = output or str(ollama_path)
    report.checks.append(
        CheckResult(
            name="Ollama",
            ok=ollama_ok,
            detail=ollama_detail,
            required_for_phase_1=True,
        )
    )

    nvcc_path = _which("nvcc")
    report.checks.append(
        CheckResult(
            name="CUDA Toolkit (nvcc)",
            ok=True,
            detail=nvcc_path or "não instalado; o Ollama usa o runtime CUDA do driver",
            required_for_phase_1=False,
        )
    )

    ram_detail = "indisponível"
    ram_ok = False
    if platform.system() == "Windows":
        code, output = _run(
            [
                "powershell",
                "-NoProfile",
                "-Command",
                "(Get-CimInstance Win32_OperatingSystem | "
                "Select-Object TotalVisibleMemorySize,FreePhysicalMemory | ConvertTo-Json)",
            ]
        )
        if code == 0 and output:
            ram_ok = True
            ram_detail = output.replace("\n", " ")
    report.checks.append(
        CheckResult(
            name="RAM",
            ok=ram_ok,
            detail=ram_detail,
            required_for_phase_1=False,
        )
    )

    disk_lines = []
    for letter in ("C", "D", "E"):
        root = Path(f"{letter}:/")
        if root.exists():
            usage = shutil.disk_usage(root)
            free_gb = usage.free / (1024**3)
            disk_lines.append(f"{letter}: {free_gb:.1f} GB livres")
    report.checks.append(
        CheckResult(
            name="Disco",
            ok=bool(disk_lines),
            detail="; ".join(disk_lines) if disk_lines else "nenhum volume encontrado",
            required_for_phase_1=False,
        )
    )

    mic_detail = "não consultado"
    mic_ok = False
    if platform.system() == "Windows":
        code, output = _run(
            [
                "powershell",
                "-NoProfile",
                "-Command",
                "Get-PnpDevice -Class AudioEndpoint -Status OK | "
                "Where-Object { $_.FriendlyName -match 'Microfone|Headset|Microphone' } | "
                "Select-Object -ExpandProperty FriendlyName",
            ]
        )
        names = [line.strip() for line in output.splitlines() if line.strip()]
        mic_ok = code == 0 and bool(names)
        mic_detail = "; ".join(names) if names else (output or "nenhum microfone ativo")
    report.checks.append(
        CheckResult(
            name="Microfone",
            ok=mic_ok,
            detail=mic_detail,
            required_for_phase_1=False,
        )
    )

    models_dir = find_models_dir("E:/PIXEL-models")
    report.checks.append(
        CheckResult(
            name="Diretório de modelos",
            ok=True,
            detail=f"{models_dir} ({'existe' if models_dir.exists() else 'ainda não criado'})",
            required_for_phase_1=False,
        )
    )

    return report
