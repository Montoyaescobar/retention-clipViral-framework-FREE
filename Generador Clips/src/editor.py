"""Descarga quirúrgica por secciones (yt-dlp) y renderizado vertical con FFmpeg."""

from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Callable, Dict, Iterable, List, Optional, Tuple

from config import PLATFORM_PRESETS, PlatformPreset, get_ffmpeg_path, get_ffprobe_path
from src.analyzer import is_http_url
from src.planner import PlannedClip, format_timestamp


def sanitize_folder_name(name: str) -> str:
    clean = re.sub(r"[^a-zA-Z0-9áéíóúÁÉÍÓÚñÑ\s_-]", "", name)
    clean = re.sub(r"\s+", "_", clean).strip("_")
    return clean[:50] or "gameplay"


def probe_source_info(source: str) -> Tuple[str, Optional[float], str]:
    """Obtiene el título, duración (en segundos) y nombre del canal sin descargar el video completo."""
    if is_http_url(source):
        cmd = [
            sys.executable,
            "-m",
            "yt_dlp",
            "--no-playlist",
            "--skip-download",
            "--dump-single-json",
            "--no-warnings",
            source,
        ]
        try:
            proc = subprocess.run(cmd, check=True, capture_output=True, text=True)
            data = json.loads(proc.stdout)
            title = data.get("title") or data.get("id") or "gameplay"
            duration = data.get("duration")
            channel = (
                data.get("channel")
                or data.get("uploader")
                or data.get("creator")
                or ""
            ).strip()
            return sanitize_folder_name(title), float(duration) if duration else None, channel
        except Exception:
            return "gameplay_remoto", None, ""

    source_path = Path(source)
    title = sanitize_folder_name(source_path.stem)
    ffprobe_bin = get_ffprobe_path()
    if not ffprobe_bin:
        return title, None, ""

    try:
        proc = subprocess.run(
            [
                ffprobe_bin,
                "-v",
                "error",
                "-show_entries",
                "format=duration",
                "-of",
                "default=noprint_wrappers=1:nokey=1",
                str(source_path),
            ],
            check=True,
            capture_output=True,
            text=True,
        )
        return title, float(proc.stdout.strip()), ""
    except Exception:
        return title, None, ""


def _build_filter_complex(preset: PlatformPreset, layout: str) -> str:
    w, h = preset.width, preset.height
    if layout == "crop":
        return (
            f"[0:v]scale={w}:{h}:force_original_aspect_ratio=increase,"
            f"crop={w}:{h},setsar=1[v]"
        )

    if layout == "square":
        # Layout 'square' (por defecto): gameplay 1:1 (1080x1080) centrado sobre fondo difuminado 9:16
        return (
            f"[0:v]scale={w}:{h}:force_original_aspect_ratio=increase,"
            f"crop={w}:{h},boxblur=25:5,eq=brightness=-0.06:saturation=0.9[bg];"
            f"[0:v]scale={w}:{w}:force_original_aspect_ratio=increase,"
            f"crop={w}:{w}[fg];"
            f"[bg][fg]overlay=(W-w)/2:(H-h)/2:shortest=1,setsar=1[v]"
        )

    # Layout 'blur': conserva 100% del gameplay/HUD/estrellas 16:9 centrado + fondo difuminado
    return (
        f"[0:v]scale={w}:{h}:force_original_aspect_ratio=increase,"
        f"crop={w}:{h},boxblur=25:5,eq=brightness=-0.06:saturation=0.9[bg];"
        f"[0:v]scale={w}:-2:force_original_aspect_ratio=decrease[fg];"
        f"[bg][fg]overlay=(W-w)/2:(H-h)/2:shortest=1,setsar=1[v]"
    )


def _download_section(
    url: str,
    start_sec: float,
    end_sec: float,
    tmp_dir: Path,
    ffmpeg_bin: str,
) -> Path:
    """Descarga únicamente el fragmento exacto [start_sec, end_sec] del video remoto."""
    section_spec = f"*{format_timestamp(start_sec)}-{format_timestamp(end_sec)}"
    out_template = str(tmp_dir / "segment.%(ext)s")
    cmd = [
        sys.executable,
        "-m",
        "yt_dlp",
        "--no-playlist",
        "--no-warnings",
        "--ffmpeg-location",
        str(Path(ffmpeg_bin).parent),
        "--download-sections",
        section_spec,
        "--force-keyframes-at-cuts",
        "-f",
        "bestvideo[height<=1080][ext=mp4]+bestaudio[ext=m4a]/bestvideo[height<=1080]+bestaudio/best[height<=1080]/best",
        "--merge-output-format",
        "mp4",
        "-o",
        out_template,
        url,
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(
            f"yt-dlp falló al descargar el tramo {section_spec}:\n{proc.stderr.strip()}"
        )

    candidates = [p for p in tmp_dir.glob("segment.*") if p.is_file() and p.suffix != ".part"]
    if not candidates:
        raise RuntimeError(f"yt-dlp no generó ningún archivo para el tramo {section_spec}.")
    return candidates[0]


def _render_clip_variant(
    input_path: Path,
    output_path: Path,
    preset: PlatformPreset,
    layout: str,
    ffmpeg_bin: str,
    *,
    seek_start: Optional[float] = None,
    clip_duration: Optional[float] = None,
) -> None:
    """Renderiza un clip en 1080x1920 con los parámetros óptimos de la plataforma."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    filter_complex = _build_filter_complex(preset, layout)

    cmd: List[str] = [ffmpeg_bin, "-y"]
    if seek_start is not None:
        cmd.extend(["-ss", f"{seek_start:.2f}"])
    cmd.extend(["-i", str(input_path)])

    # Si excede la duración máxima de la plataforma (ej. 90s en IG Reels), recorta limpiamente
    effective_limit = preset.max_duration
    if clip_duration is not None:
        effective_limit = min(clip_duration, preset.max_duration)
    cmd.extend(["-t", f"{effective_limit:.2f}"])

    cmd.extend(
        [
            "-filter_complex",
            filter_complex,
            "-map",
            "[v]",
            "-map",
            "0:a?",
            "-af",
            "loudnorm=I=-14:TP=-1.5:LRA=11",
            "-c:v",
            "libx264",
            "-preset",
            preset.preset,
            "-crf",
            str(preset.crf),
            "-maxrate",
            preset.maxrate,
            "-bufsize",
            preset.bufsize,
            "-profile:v",
            "high",
            "-level",
            "4.1",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            "-c:a",
            "aac",
            "-b:a",
            preset.audio_bitrate,
            "-ar",
            str(preset.audio_rate),
            "-ac",
            "2",
            str(output_path),
        ]
    )

    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"FFmpeg falló al renderizar {output_path.name}:\n{proc.stderr[-800:]}")


def render_clip_proxy(
    input_path: Path,
    output_path: Path,
    ffmpeg_bin: str,
) -> None:
    """Genera un proxy ultraligero 9:16 (360x640 @ 2 FPS, audio mono 64k) para análisis IA."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        ffmpeg_bin,
        "-y",
        "-i",
        str(input_path),
        "-vf",
        "scale=360:640,fps=2,setsar=1",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "32",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        "-c:a",
        "aac",
        "-ac",
        "1",
        "-b:a",
        "64k",
        str(output_path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"FFmpeg falló al generar proxy {output_path.name}:\n{proc.stderr[-800:]}")


def render_clips(
    source: str,
    clips: List[PlannedClip],
    *,
    output_dir: Path,
    platforms: Iterable[str],
    layout: str = "square",
    create_proxies: bool = True,
    log: Callable[[str], None] = print,
) -> Dict[int, Dict[str, str]]:
    """Descarga quirúrgicamente cada tramo y exporta las versiones de cada plataforma."""
    ffmpeg_bin = get_ffmpeg_path()
    if not ffmpeg_bin:
        raise RuntimeError(
            "No se encontró FFmpeg. Verifica la instalación con `python main.py --check`."
        )

    platform_list = [p.lower() for p in platforms]
    for p in platform_list:
        if p not in PLATFORM_PRESETS:
            raise ValueError(f"Plataforma no soportada: {p}. Usa: {list(PLATFORM_PRESETS)}")

    generated_files: Dict[int, Dict[str, str]] = {}

    for clip in clips:
        clip_source = clip.source or source
        remote = is_http_url(clip_source)
        clip_tag = f"clip_{clip.index:02d}_{clip.slug}"
        log(
            f"[{clip.index}/{len(clips)}] Procesando {clip_tag} "
            f"({format_timestamp(clip.start_sec)} -> {format_timestamp(clip.end_sec)}, "
            f"score {clip.score}/10)..."
        )
        generated_files[clip.index] = {}

        with tempfile.TemporaryDirectory(prefix=f"seg_{clip.index:02d}_") as tmp_dir_str:
            tmp_dir = Path(tmp_dir_str)
            if remote:
                segment_path = _download_section(
                    clip_source, clip.start_sec, clip.end_sec, tmp_dir, ffmpeg_bin
                )
                seek_start = None
                clip_dur = None
            else:
                segment_path = Path(clip_source)
                seek_start = clip.start_sec
                clip_dur = clip.duration

            for platform_key in platform_list:
                preset = PLATFORM_PRESETS[platform_key]
                suffix = "ig" if platform_key == "instagram" else "tt"
                out_file = output_dir / preset.folder / f"{clip_tag}_{suffix}.mp4"
                log(f"   -> Renderizando para {preset.name} ({layout})...")
                _render_clip_variant(
                    segment_path,
                    out_file,
                    preset,
                    layout,
                    ffmpeg_bin,
                    seek_start=seek_start,
                    clip_duration=clip_dur,
                )
                generated_files[clip.index][platform_key] = str(out_file)

            if create_proxies and generated_files[clip.index]:
                hd_source = Path(
                    generated_files[clip.index].get("instagram")
                    or next(iter(generated_files[clip.index].values()))
                )
                proxy_file = output_dir / "proxies" / f"{clip_tag}_proxy.mp4"
                log("   -> Generando proxy ultraligero para análisis IA (360x640 @ 2 FPS)...")
                render_clip_proxy(hd_source, proxy_file, ffmpeg_bin)
                generated_files[clip.index]["proxy"] = str(proxy_file)

    return generated_files


def export_social_copy(
    output_dir: Path,
    *,
    source: str,
    channel_name: str = "",
    game_detected: str,
    video_summary: str,
    clips: List[PlannedClip],
    generated_files: Dict[int, Dict[str, str]],
) -> Tuple[Path, Path]:
    """Guarda metadata.json y copy_redes.txt con captions y hashtags listos para copiar."""
    output_dir.mkdir(parents=True, exist_ok=True)
    metadata_path = output_dir / "metadata.json"
    copy_path = output_dir / "copy_redes.txt"

    payload = {
        "source": source,
        "channel_name": channel_name,
        "game_detected": game_detected,
        "video_summary": video_summary,
        "clips": [
            {
                "index": c.index,
                "scene_order": c.scene_order,
                "title": c.title,
                "hook": c.hook,
                "category": c.category,
                "score": c.score,
                "start": format_timestamp(c.start_sec),
                "end": format_timestamp(c.end_sec),
                "duration_sec": round(c.duration, 1),
                "source": c.source or source,
                "channel_name": c.channel_name or channel_name,
                "reason": c.reason,
                "narration": c.narration,
                "instagram_caption": c.instagram_caption,
                "tiktok_caption": c.tiktok_caption,
                "proxy": generated_files.get(c.index, {}).get("proxy", ""),
                "files": {
                    k: v
                    for k, v in generated_files.get(c.index, {}).items()
                    if k != "proxy"
                },
            }
            for c in clips
        ],
    }
    metadata_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    lines = [
        f"JUEGO: {game_detected}",
        f"CANAL / CRÉDITOS: {channel_name or '(no especificado)'}",
        f"FUENTE: {source}",
        f"RESUMEN: {video_summary}",
        "=" * 72,
        "",
    ]
    for c in clips:
        files = generated_files.get(c.index, {})
        lines.extend(
            [
                f"CLIP #{c.index:02d} — {c.title} [{c.category} | Score {c.score}/10]",
                f"Tramo: {format_timestamp(c.start_sec)} -> {format_timestamp(c.end_sec)} ({c.duration:.0f}s)",
                f"Hook sugerido: {c.hook}",
                f"Por qué destaca: {c.reason}",
                "",
                "--- INSTAGRAM REELS ---",
                f"Archivo: {files.get('instagram', '(no generado)')}",
                c.instagram_caption,
                "",
                "--- TIKTOK ---",
                f"Archivo: {files.get('tiktok', '(no generado)')}",
                c.tiktok_caption,
                "",
                "=" * 72,
                "",
            ]
        )

    copy_path.write_text("\n".join(lines), encoding="utf-8")
    return metadata_path, copy_path
