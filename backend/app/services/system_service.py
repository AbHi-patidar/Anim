from __future__ import annotations

import json
import os
import platform
import shutil
import subprocess
from pathlib import Path
from typing import Optional

from app.config import SYSTEM_SETTINGS_FILE, TOOLS_DIR
from app.models.project import HardwareInfo, SystemProfileId, SystemProfileSettings


PROFILE_PRESETS: dict[SystemProfileId, SystemProfileSettings] = {
    "eco_laptop": SystemProfileSettings(
        profile_id="eco_laptop",
        engine="EEVEE",
        compute_device="CPU",
        draft_scale=50,
        final_scale=100,
        eevee_samples=12,
        cycles_samples=16,
        default_fps=24,
        shadow_resolution=1024,
        subdivision_level=1,
        whisper_model="tiny",
        max_concurrent_renders=1,
        local_voice_clone_allowed=False,
    ),
    "balanced_workstation": SystemProfileSettings(
        profile_id="balanced_workstation",
        engine="EEVEE",
        compute_device="CPU",
        draft_scale=75,
        final_scale=100,
        eevee_samples=32,
        cycles_samples=64,
        default_fps=30,
        shadow_resolution=2048,
        subdivision_level=2,
        whisper_model="small",
        max_concurrent_renders=1,
        local_voice_clone_allowed=True,
    ),
    "studio_gpu": SystemProfileSettings(
        profile_id="studio_gpu",
        engine="CYCLES",
        compute_device="OPTIX",
        draft_scale=75,
        final_scale=100,
        eevee_samples=64,
        cycles_samples=128,
        default_fps=30,
        shadow_resolution=4096,
        subdivision_level=2,
        whisper_model="medium",
        max_concurrent_renders=2,
        local_voice_clone_allowed=True,
    ),
    "custom": SystemProfileSettings(profile_id="custom"),
}


def find_blender_executable() -> Optional[str]:
    env_path = os.environ.get("BLENDER_PATH")
    if env_path and Path(env_path).exists():
        return env_path

    in_path = shutil.which("blender")
    if in_path:
        return in_path

    candidates: list[Path] = []
    for base in [
        Path(r"C:\Program Files\Blender Foundation"),
        Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Blender Foundation",
    ]:
        if base.exists():
            candidates.extend(sorted(base.glob("Blender*/blender.exe"), reverse=True))

    for c in candidates:
        if c.exists():
            return str(c)
    return None


def find_ffmpeg_executable() -> Optional[str]:
    env_path = os.environ.get("FFMPEG_PATH")
    if env_path and Path(env_path).exists():
        return env_path

    in_path = shutil.which("ffmpeg")
    if in_path:
        return in_path

    local_app = Path(os.environ.get("LOCALAPPDATA", ""))
    winget_pkgs = local_app / "Microsoft" / "WinGet" / "Packages"
    if winget_pkgs.exists():
        for exe in sorted(winget_pkgs.glob("Gyan.FFmpeg*/**/bin/ffmpeg.exe"), reverse=True):
            return str(exe)

    winget_links = local_app / "Microsoft" / "WinGet" / "Links" / "ffmpeg.exe"
    if winget_links.exists():
        return str(winget_links)

    for fallback in [Path(r"C:\ffmpeg\bin\ffmpeg.exe"), Path(r"C:\Program Files\ffmpeg\bin\ffmpeg.exe")]:
        if fallback.exists():
            return str(fallback)
    return None


def find_ffprobe_executable() -> Optional[str]:
    ffmpeg_path = find_ffmpeg_executable()
    if ffmpeg_path:
        probe = Path(ffmpeg_path).with_name("ffprobe.exe" if os.name == "nt" else "ffprobe")
        if probe.exists():
            return str(probe)
    return shutil.which("ffprobe")


def find_rhubarb_executable() -> Optional[str]:
    env_path = os.environ.get("RHUBARB_PATH")
    if env_path and Path(env_path).exists():
        return env_path

    in_path = shutil.which("rhubarb")
    if in_path:
        return in_path

    rhubarb_dir = TOOLS_DIR / "rhubarb"
    if rhubarb_dir.exists():
        for exe in rhubarb_dir.rglob("rhubarb.exe" if os.name == "nt" else "rhubarb"):
            return str(exe)
    return None


def _run_quick(cmd: list[str]) -> Optional[str]:
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=8)
        out = (res.stdout or res.stderr or "").strip()
        return out.splitlines()[0] if out else None
    except Exception:
        return None


def _detect_windows_specs() -> tuple[str, int, int, float, str, bool]:
    cpu_name = platform.processor() or "Unknown CPU"
    cpu_threads = os.cpu_count() or 2
    cpu_cores = max(1, cpu_threads // 2)
    ram_gb = 8.0
    gpu_name = "Integrated Graphics"
    has_nvidia = False

    if os.name == "nt":
        ps_cmd = (
            "$cpu = Get-CimInstance Win32_Processor | Select-Object -First 1 Name,NumberOfCores,NumberOfLogicalProcessors;"
            "$cs = Get-CimInstance Win32_ComputerSystem | Select-Object -First 1 TotalPhysicalMemory;"
            "$gpu = Get-CimInstance Win32_VideoController | Select-Object -ExpandProperty Name;"
            "@{cpu=$cpu; ram=$cs.TotalPhysicalMemory; gpu=@($gpu)} | ConvertTo-Json -Compress"
        )
        try:
            res = subprocess.run(
                ["powershell", "-NoProfile", "-Command", ps_cmd],
                capture_output=True,
                text=True,
                timeout=8,
            )
            if res.returncode == 0 and res.stdout.strip():
                data = json.loads(res.stdout.strip())
                c = data.get("cpu") or {}
                cpu_name = c.get("Name") or cpu_name
                cpu_cores = int(c.get("NumberOfCores") or cpu_cores)
                cpu_threads = int(c.get("NumberOfLogicalProcessors") or cpu_threads)
                ram_bytes = float(data.get("ram") or 0)
                if ram_bytes > 0:
                    ram_gb = round(ram_bytes / (1024 ** 3), 2)
                gpus = [g for g in (data.get("gpu") or []) if g]
                if gpus:
                    gpu_name = ", ".join(gpus)
                    has_nvidia = any("nvidia" in g.lower() or "rtx" in g.lower() or "gtx" in g.lower() for g in gpus)
        except Exception:
            pass

    if shutil.which("nvidia-smi"):
        has_nvidia = True

    return cpu_name, cpu_cores, cpu_threads, ram_gb, gpu_name, has_nvidia


def recommend_profile(ram_gb: float, cpu_cores: int, has_nvidia: bool) -> SystemProfileId:
    if has_nvidia and ram_gb >= 14.0:
        return "studio_gpu"
    if ram_gb >= 14.0 and cpu_cores >= 4:
        return "balanced_workstation"
    return "eco_laptop"


def load_active_settings(recommended: SystemProfileId) -> SystemProfileSettings:
    if SYSTEM_SETTINGS_FILE.exists():
        try:
            data = json.loads(SYSTEM_SETTINGS_FILE.read_text(encoding="utf-8"))
            return SystemProfileSettings.model_validate(data)
        except Exception:
            pass
    settings = PROFILE_PRESETS[recommended].model_copy(deep=True)
    save_active_settings(settings)
    return settings


def save_active_settings(settings: SystemProfileSettings) -> SystemProfileSettings:
    SYSTEM_SETTINGS_FILE.write_text(settings.model_dump_json(indent=2), encoding="utf-8")
    return settings


_CACHED_HW_PROBE: Optional[tuple] = None


def get_hardware_info() -> HardwareInfo:
    global _CACHED_HW_PROBE
    if _CACHED_HW_PROBE is None:
        cpu_name, cpu_cores, cpu_threads, ram_gb, gpu_name, has_nvidia = _detect_windows_specs()
        blender_path = find_blender_executable()
        ffmpeg_path = find_ffmpeg_executable()
        rhubarb_path = find_rhubarb_executable()
        blender_ver = _run_quick([blender_path, "--version"]) if blender_path else None
        ffmpeg_ver = _run_quick([ffmpeg_path, "-version"]) if ffmpeg_path else None
        recommended = recommend_profile(ram_gb, cpu_cores, has_nvidia)
        _CACHED_HW_PROBE = (
            cpu_name,
            cpu_cores,
            cpu_threads,
            ram_gb,
            gpu_name,
            has_nvidia,
            blender_path,
            ffmpeg_path,
            rhubarb_path,
            blender_ver,
            ffmpeg_ver,
            recommended,
        )

    (
        cpu_name,
        cpu_cores,
        cpu_threads,
        ram_gb,
        gpu_name,
        has_nvidia,
        blender_path,
        ffmpeg_path,
        rhubarb_path,
        blender_ver,
        ffmpeg_ver,
        recommended,
    ) = _CACHED_HW_PROBE
    active = load_active_settings(recommended)

    return HardwareInfo(
        cpu_name=cpu_name,
        cpu_cores=cpu_cores,
        cpu_threads=cpu_threads,
        ram_gb=ram_gb,
        gpu_name=gpu_name,
        has_nvidia_gpu=has_nvidia,
        blender_path=blender_path,
        blender_version=blender_ver,
        ffmpeg_path=ffmpeg_path,
        ffmpeg_version=ffmpeg_ver,
        rhubarb_path=rhubarb_path,
        recommended_profile=recommended,
        active_settings=active,
    )
