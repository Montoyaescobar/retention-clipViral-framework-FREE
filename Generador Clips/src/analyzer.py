"""Analizador multimodal de gameplay usando Gemini Interactions API (google-genai)."""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Callable, Dict, Optional
from urllib.parse import urlparse

from google import genai

from config import DEFAULT_MODEL, get_ffmpeg_path
from src.schemas import ClipPlan

YOUTUBE_HOSTS = {
    "youtube.com",
    "www.youtube.com",
    "m.youtube.com",
    "youtu.be",
    "www.youtu.be",
}


def is_youtube_url(source: str) -> bool:
    try:
        parsed = urlparse(source)
        return parsed.scheme in ("http", "https") and parsed.netloc.lower() in YOUTUBE_HOSTS
    except Exception:
        return False


def is_http_url(source: str) -> bool:
    try:
        parsed = urlparse(source)
        return parsed.scheme in ("http", "https") and bool(parsed.netloc)
    except Exception:
        return False


def _build_analysis_prompt(user_criteria: str, target_clip_seconds: str = "15 a 60 segundos") -> str:
    return (
        "Eres un director experto de edición de videojuegos para Instagram Reels y TikTok.\n"
        "Analiza el gameplay completo con máxima atención tanto a lo VISUAL (acción, HUD, "
        "estrellas de policía, bajas/kills, persecuciones, explosiones, muertes, fails) "
        "como al AUDIO (disparos, sirenas, reacciones, risas, gritos).\n\n"
        f"OBJETIVO DEL USUARIO:\n{user_criteria}\n\n"
        "REGLAS ESTRICTAS:\n"
        "1. Encuentra TODOS los momentos memorables y virales que cumplan el objetivo "
        "(no te limites a 3 o 5 si el video tiene muchos buenos momentos).\n"
        f"2. Cada clip debe tener una duración ideal de {target_clip_seconds}, iniciando un par de "
        "segundos antes del clímax y terminando justo tras la resolución para que tenga contexto.\n"
        "3. Los timestamps (`start_time` y `end_time`) deben ser precisos en formato HH:MM:SS o MM:SS "
        "correspondientes al tiempo real del video.\n"
        "4. No inventes escenas que no existan en el video y evita repetir exactamente el mismo tramo.\n"
        "5. Redacta `title`, `hook`, `reason`, `instagram_caption` y `tiktok_caption` en español "
        "natural, directo y atractivo para redes sociales.\n"
        "6. Devuelve ÚNICAMENTE el JSON que cumple exactamente el esquema solicitado."
    )


def _create_lightweight_proxy(source: str, work_dir: Path, log: Callable[[str], None]) -> Path:
    """Crea un video proxy ligero (360p, 1 FPS, audio mono) para enlaces no-YouTube o archivos locales."""
    ffmpeg_bin = get_ffmpeg_path()
    if not ffmpeg_bin:
        raise RuntimeError(
            "FFmpeg no está disponible para crear el proxy ligero. Instala FFmpeg primero."
        )

    raw_input = source
    downloaded_low = None

    if is_http_url(source):
        log("Enlace fuera de YouTube detectado: descargando versión ligera (baja calidad) para proxy...")
        downloaded_low = work_dir / "source_low.mp4"
        cmd = [
            sys.executable,
            "-m",
            "yt_dlp",
            "--no-playlist",
            "--ffmpeg-location",
            str(Path(ffmpeg_bin).parent),
            "-f",
            "worstvideo[height>=360]+worstaudio/worst[height>=360]/worst",
            "--merge-output-format",
            "mp4",
            "-o",
            str(downloaded_low),
            source,
        ]
        subprocess.run(cmd, check=True)
        raw_input = str(downloaded_low)

    proxy_path = work_dir / "proxy_analysis.mp4"
    log("Comprimiendo proxy ligero (360p @ 1 FPS, audio mono 64k) para subir rápido a Gemini...")
    ffmpeg_cmd = [
        ffmpeg_bin,
        "-y",
        "-i",
        raw_input,
        "-vf",
        "scale=-2:360,fps=1",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "32",
        "-ac",
        "1",
        "-b:a",
        "64k",
        "-c:a",
        "aac",
        str(proxy_path),
    ]
    subprocess.run(ffmpeg_cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

    if downloaded_low and downloaded_low.exists():
        downloaded_low.unlink(missing_ok=True)

    return proxy_path


def _poll_interaction(
    client: genai.Client,
    interaction: Any,
    *,
    poll_interval: float = 5.0,
    log: Callable[[str], None],
) -> Any:
    elapsed = 0.0
    while getattr(interaction, "status", None) in ("in_progress", "queued"):
        time.sleep(poll_interval)
        elapsed += poll_interval
        interaction = client.interactions.get(interaction.id)
        log(f"Gemini analizando video... estado={interaction.status} ({int(elapsed)}s)")

    if getattr(interaction, "status", None) != "completed":
        err = getattr(interaction, "error", None)
        raise RuntimeError(
            f"El análisis de Gemini terminó con estado '{interaction.status}': {err}"
        )
    return interaction


def _run_video_interaction(
    client: genai.Client,
    *,
    model: str,
    video_part: Dict[str, Any],
    prompt_text: str,
    use_agentic: bool,
    log: Callable[[str], None],
) -> ClipPlan:
    part = dict(video_part)
    if use_agentic:
        part["processing"] = "agentic"

    request_kwargs: Dict[str, Any] = {
        "model": model,
        "input": [
            part,
            {"type": "text", "text": prompt_text},
        ],
        "response_format": {
            "type": "text",
            "mime_type": "application/json",
            "schema": ClipPlan.model_json_schema(),
        },
        "background": True,
    }

    try:
        interaction = client.interactions.create(**request_kwargs)
    except Exception as exc:
        if use_agentic and ("processing" in str(exc).lower() or "agentic" in str(exc).lower()):
            log("Modo agentic no disponible para esta fuente/modelo; cambiando a modo estático...")
            part.pop("processing", None)
            request_kwargs["input"] = [part, {"type": "text", "text": prompt_text}]
            interaction = client.interactions.create(**request_kwargs)
        else:
            raise

    interaction = _poll_interaction(client, interaction, log=log)
    output_text = getattr(interaction, "output_text", None)
    if not output_text:
        raise RuntimeError("Gemini completó la solicitud pero devolvió una respuesta vacía.")

    return ClipPlan.model_validate_json(output_text)


def analyze_gameplay(
    source: str,
    user_criteria: str,
    *,
    model: str = DEFAULT_MODEL,
    use_agentic: bool = True,
    log: Callable[[str], None] = print,
) -> ClipPlan:
    """Analiza un enlace de YouTube directamente en la nube o usa proxy ligero para otras fuentes."""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError(
            "Falta GEMINI_API_KEY. Agrégala en el archivo .env (copia de .env.example) "
            "o como variable de entorno."
        )

    client = genai.Client(api_key=api_key)
    prompt_text = _build_analysis_prompt(user_criteria)

    # Caso 1: YouTube público -> Gemini lee la URL directo en la nube (0 MB descargados)
    if is_youtube_url(source):
        log(f"Enviando URL de YouTube directamente a {model} (sin descarga previa)...")
        video_part = {
            "type": "video",
            "uri": source,
        }
        return _run_video_interaction(
            client,
            model=model,
            video_part=video_part,
            prompt_text=prompt_text,
            use_agentic=use_agentic,
            log=log,
        )

    # Caso 2: Archivo local o URL fuera de YouTube -> Proxy ligero + Files API
    uploaded_file = None
    with tempfile.TemporaryDirectory(prefix="clip_proxy_") as tmp_dir_str:
        tmp_dir = Path(tmp_dir_str)
        source_path = Path(source)

        if source_path.is_file() and source_path.stat().st_size <= 18 * 1024 * 1024:
            file_to_upload = source_path
        else:
            file_to_upload = _create_lightweight_proxy(source, tmp_dir, log=log)

        log(f"Subiendo proxy ({file_to_upload.stat().st_size / (1024 * 1024):.1f} MB) a Gemini Files API...")
        uploaded_file = client.files.upload(file=str(file_to_upload))

        try:
            while True:
                state = getattr(uploaded_file.state, "name", str(uploaded_file.state))
                if state == "ACTIVE":
                    break
                if state == "FAILED":
                    raise RuntimeError("Gemini Files API falló al procesar el video proxy.")
                time.sleep(3)
                uploaded_file = client.files.get(name=uploaded_file.name)

            log(f"Archivo listo en Gemini. Ejecutando análisis con {model}...")
            video_part = {
                "type": "video",
                "uri": uploaded_file.uri,
                "mime_type": uploaded_file.mime_type or "video/mp4",
            }
            return _run_video_interaction(
                client,
                model=model,
                video_part=video_part,
                prompt_text=prompt_text,
                use_agentic=use_agentic,
                log=log,
            )
        finally:
            if uploaded_file and getattr(uploaded_file, "name", None):
                try:
                    client.files.delete(name=uploaded_file.name)
                except Exception:
                    pass
