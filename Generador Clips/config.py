"""Configuración central, presets de redes sociales y resolución de binarios."""

from __future__ import annotations

import os
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Optional

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

DEFAULT_MODEL = os.getenv("GEMINI_MODEL", "gemini-4-argon")
FAST_MODEL = "gemini-3.5-flash-lite"
DEFAULT_LAYOUT = os.getenv("DEFAULT_LAYOUT", "square")
DEFAULT_PLATFORMS = ("instagram",)
DEFAULT_OUTPUT_DIR = BASE_DIR / "output"


@dataclass(frozen=True)
class PlatformPreset:
    name: str
    folder: str
    width: int
    height: int
    crf: int
    maxrate: str
    bufsize: str
    audio_bitrate: str
    audio_rate: int
    min_duration: float
    max_duration: float
    preset: str = "medium"


PLATFORM_PRESETS: Dict[str, PlatformPreset] = {
    "instagram": PlatformPreset(
        name="Instagram Reels",
        folder="instagram",
        width=1080,
        height=1920,
        crf=20,
        maxrate="10M",
        bufsize="20M",
        audio_bitrate="160k",
        audio_rate=48000,
        min_duration=10.0,
        max_duration=90.0,
        preset="medium",
    ),
    "tiktok": PlatformPreset(
        name="TikTok",
        folder="tiktok",
        width=1080,
        height=1920,
        crf=18,
        maxrate="14M",
        bufsize="28M",
        audio_bitrate="192k",
        audio_rate=48000,
        min_duration=10.0,
        max_duration=120.0,
        preset="medium",
    ),
}


def find_binary(name: str) -> Optional[str]:
    """Busca un binario (ffmpeg/ffprobe) en PATH o en ubicaciones típicas de WinGet."""
    found = shutil.which(name)
    if found:
        return found

    exe_name = f"{name}.exe" if os.name == "nt" and not name.endswith(".exe") else name
    candidates = []

    local_appdata = os.environ.get("LOCALAPPDATA")
    if local_appdata:
        winget_links = Path(local_appdata) / "Microsoft" / "WinGet" / "Links" / exe_name
        candidates.append(winget_links)
        winget_pkgs = Path(local_appdata) / "Microsoft" / "WinGet" / "Packages"
        if winget_pkgs.exists():
            candidates.extend(winget_pkgs.glob(f"Gyan.FFmpeg*/**/bin/{exe_name}"))

    for extra in (
        Path("C:/ffmpeg/bin") / exe_name,
        Path("C:/Program Files/ffmpeg/bin") / exe_name,
    ):
        candidates.append(extra)

    for candidate in candidates:
        if candidate.is_file():
            return str(candidate)

    return None


def get_ffmpeg_path() -> Optional[str]:
    return find_binary("ffmpeg")


def get_ffprobe_path() -> Optional[str]:
    return find_binary("ffprobe")
