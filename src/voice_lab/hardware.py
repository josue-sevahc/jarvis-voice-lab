import os
import platform
import shutil
import subprocess
import psutil
from .paths import ROOT

def command(args):
    try:
        p = subprocess.run(args, capture_output=True, text=True, timeout=15)
        return (p.stdout or p.stderr).strip()[:16000]
    except (OSError, subprocess.TimeoutExpired) as e:
        return str(e)

def snapshot():
    mem = psutil.virtual_memory()
    swap = psutil.swap_memory()
    return {"ram_total_mb": mem.total / 2**20, "ram_available_mb": mem.available / 2**20,
            "swap_used_mb": swap.used / 2**20, "disk_free_mb": shutil.disk_usage(ROOT).free / 2**20,
            "cpu_percent": psutil.cpu_percent(), "threads": psutil.cpu_count(),
            "rss_mb": psutil.Process().memory_info().rss / 2**20}

def guard(ram_mb=550, disk_mb=250):
    s = snapshot()
    if s["ram_available_mb"] < ram_mb:
        raise RuntimeError(f"RAM guard: {s['ram_available_mb']:.0f} MB available; need {ram_mb}")
    if s["disk_free_mb"] < disk_mb:
        raise RuntimeError(f"Disk guard: {s['disk_free_mb']:.0f} MB available; need {disk_mb}")
    return s

def preflight():
    import onnxruntime as ort
    return {**snapshot(), "os": platform.freedesktop_os_release(), "kernel": platform.release(),
            "python": platform.python_version(), "cpu": command(["lscpu"]),
            "physical_cores": psutil.cpu_count(logical=False), "gpu": command(["lspci", "-nn"]),
            "vulkan": command(["vulkaninfo", "--summary"]),
            "rocm_installed": bool(shutil.which("rocminfo")), "onnx_providers": ort.get_available_providers(),
            "ffmpeg": command(["ffmpeg", "-version"]).splitlines()[:3],
            "energy": {"measured": False, "reason": "No readable calibrated energy sensor configured"},
            "acceleration": "CPUExecutionProvider baseline; Vulkan availability does not imply ONNX support"}
