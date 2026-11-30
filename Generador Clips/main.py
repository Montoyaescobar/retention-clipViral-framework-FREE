"""CLI principal del Generador de Clips con Gemini + FFmpeg."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import List

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from config import (
    DEFAULT_LAYOUT,
    DEFAULT_MODEL,
    DEFAULT_OUTPUT_DIR,
    DEFAULT_PLATFORMS,
    FAST_MODEL,
    get_ffmpeg_path,
    get_ffprobe_path,
)
from src.analyzer import analyze_gameplay
from src.editor import export_social_copy, probe_source_info, render_clips
from src.planner import build_clip_schedule, format_timestamp
from src.schemas import ClipPlan

console = Console()


def run_environment_check() -> int:
    """Verifica que FFmpeg, FFprobe, yt-dlp, google-genai y GEMINI_API_KEY estén listos."""
    table = Table(title="Estado del entorno — Generador de Clips")
    table.add_column("Componente", style="bold cyan")
    table.add_column("Estado")
    table.add_column("Detalle")

    ffmpeg_path = get_ffmpeg_path()
    ffprobe_path = get_ffprobe_path()
    api_key = os.getenv("GEMINI_API_KEY", "").strip()

    try:
        import google.genai as _genai  # noqa: F401

        genai_ok = True
    except Exception:
        genai_ok = False

    try:
        import yt_dlp as _yt_dlp  # noqa: F401

        ytdlp_ok = True
    except Exception:
        ytdlp_ok = False

    table.add_row(
        "FFmpeg",
        "[green]OK[/green]" if ffmpeg_path else "[red]FALTA[/red]",
        ffmpeg_path or "Instala con: winget install Gyan.FFmpeg",
    )
    table.add_row(
        "FFprobe",
        "[green]OK[/green]" if ffprobe_path else "[red]FALTA[/red]",
        ffprobe_path or "Viene incluido con FFmpeg",
    )
    table.add_row(
        "google-genai",
        "[green]OK[/green]" if genai_ok else "[red]FALTA[/red]",
        "SDK oficial instalado" if genai_ok else "pip install -r requirements.txt",
    )
    table.add_row(
        "yt-dlp",
        "[green]OK[/green]" if ytdlp_ok else "[red]FALTA[/red]",
        "Descarga quirúrgica lista" if ytdlp_ok else "pip install -r requirements.txt",
    )
    table.add_row(
        "GEMINI_API_KEY",
        "[green]CONFIGURADA[/green]" if api_key else "[cyan]OPCIONAL[/cyan]",
        "Lista en .env / entorno"
        if api_key
        else "No requerida si usas --from-plan (Opción C con JSON externo)",
    )

    console.print(table)
    ready = bool(ffmpeg_path and ffprobe_path and genai_ok and ytdlp_ok)
    return 0 if ready else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Genera clips ilimitados para Instagram Reels y TikTok desde un link de gameplay con Gemini + FFmpeg."
    )
    parser.add_argument("--check", action="store_true", help="Verifica FFmpeg, dependencias y GEMINI_API_KEY.")
    parser.add_argument("--url", help="URL del gameplay (YouTube recomendado) o ruta de video local.")
    parser.add_argument(
        "--prompt",
        default="Los mejores momentos de acción, persecuciones, muertes, disparos, jugadas épicas y fails graciosos.",
        help="Instrucción de qué momentos debe buscar Gemini.",
    )
    parser.add_argument(
        "--platforms",
        nargs="+",
        choices=["instagram", "tiktok"],
        default=list(DEFAULT_PLATFORMS),
        help="Formatos de salida a generar (por defecto: instagram tiktok).",
    )
    parser.add_argument(
        "--layout",
        choices=["square", "blur", "crop"],
        default=DEFAULT_LAYOUT,
        help="Encuadre 9:16: 'square' (gameplay 1:1 1080x1080 centrado + fondo blur 9:16), 'blur' (gameplay 16:9 + blur) o 'crop' (zoom 9:16).",
    )
    parser.add_argument(
        "--model",
        default=DEFAULT_MODEL,
        help=f"Modelo Gemini a usar (por defecto: {DEFAULT_MODEL}).",
    )
    parser.add_argument(
        "--fast",
        action="store_true",
        help=f"Usa {FAST_MODEL} para análisis más económico/masivo.",
    )
    parser.add_argument(
        "--static-video",
        action="store_true",
        help="Desactiva processing='agentic' y usa modo estático (útil para videos cortos < 5 min).",
    )
    parser.add_argument("--min-score", type=int, default=7, help="Puntaje mínimo (1-10) para exportar un clip.")
    parser.add_argument(
        "--max-clips",
        type=int,
        default=0,
        help="Máximo de clips a exportar (0 = ilimitados, todos los que superen --min-score).",
    )
    parser.add_argument("--pad-before", type=float, default=2.0, help="Segundos extra antes de cada clip.")
    parser.add_argument("--pad-after", type=float, default=2.0, help="Segundos extra después de cada clip.")
    parser.add_argument("--output-dir", default=str(DEFAULT_OUTPUT_DIR), help="Carpeta raíz de salida.")
    parser.add_argument(
        "--analyze-only",
        action="store_true",
        help="Solo analiza el video con Gemini y guarda analysis.json sin descargar ni renderizar clips.",
    )
    parser.add_argument(
        "--from-plan",
        help="Ruta a un analysis.json existente para renderizar clips sin volver a llamar a Gemini.",
    )
    return parser


def print_clips_table(plan: ClipPlan, planned_clips: List) -> None:
    table = Table(title=f"Clips detectados — {plan.game_detected}")
    table.add_column("#", justify="right", style="bold")
    table.add_column("Tramo")
    table.add_column("Duración", justify="right")
    table.add_column("Categoría", style="cyan")
    table.add_column("Score", justify="center", style="green")
    table.add_column("Título / Hook")

    for c in planned_clips:
        table.add_row(
            str(c.index),
            f"{format_timestamp(c.start_sec)} -> {format_timestamp(c.end_sec)}",
            f"{c.duration:.0f}s",
            c.category,
            f"{c.score}/10",
            f"{c.title}\n[dim]{c.hook}[/dim]",
        )
    console.print(table)


def _load_plan_file(plan_path: Path) -> tuple[ClipPlan, str | None]:
    """Carga un plan JSON (acepta formato plano, checkpoint o envuelto en bloque ```json)."""
    raw_text = plan_path.read_text(encoding="utf-8").strip()
    if raw_text.startswith("```"):
        lines = raw_text.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip().startswith("```"):
            lines = lines[:-1]
        raw_text = "\n".join(lines).strip()

    data = json.loads(raw_text)
    if isinstance(data, list):
        return ClipPlan.model_validate({"clips": data}), None

    source_url = data.get("source") or data.get("url")
    if "plan" in data and isinstance(data["plan"], dict):
        return ClipPlan.model_validate(data["plan"]), source_url
    return ClipPlan.model_validate(data), source_url


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    if args.check:
        return run_environment_check()

    if not args.url and not args.from_plan:
        parser.error("Debes pasar --url <link_o_archivo> o --from-plan <plan.json>.")

    model = FAST_MODEL if args.fast else args.model
    source = args.url

    if args.from_plan:
        plan_path = Path(args.from_plan)
        if not plan_path.is_file():
            console.print(f"[red]No existe el archivo de plan: {plan_path}[/red]")
            return 1
        plan, plan_source = _load_plan_file(plan_path)
        source = source or plan_source
        if not source:
            console.print(
                "[red]El JSON no incluye el campo 'source' (URL del video). "
                "Pasa también --url <link_del_video>.[/red]"
            )
            return 1
        video_slug, video_duration, detected_channel = probe_source_info(source)
        run_dir = Path(args.output_dir) / video_slug
        run_dir.mkdir(parents=True, exist_ok=True)
        console.print(
            Panel.fit(
                f"[bold]Modo:[/bold] Plan JSON externo (sin API Key)\n"
                f"[bold]Plan:[/bold] {plan_path}\n"
                f"[bold]Fuente:[/bold] {source}\n"
                f"[bold]Plataformas:[/bold] {', '.join(args.platforms)} | [bold]Encuadre:[/bold] {args.layout}",
                title="Generador de Clips — FFmpeg + yt-dlp",
            )
        )
    else:
        video_slug, video_duration, detected_channel = probe_source_info(source)
        run_dir = Path(args.output_dir) / video_slug
        run_dir.mkdir(parents=True, exist_ok=True)

        console.print(
            Panel.fit(
                f"[bold]Fuente:[/bold] {source}\n"
                f"[bold]Modelo líder:[/bold] {model} ({'static' if args.static_video else 'agentic'})\n"
                f"[bold]Criterio:[/bold] {args.prompt}\n"
                f"[bold]Plataformas:[/bold] {', '.join(args.platforms)} | [bold]Encuadre:[/bold] {args.layout}",
                title="Generador de Clips — Gemini + FFmpeg",
            )
        )

        plan = analyze_gameplay(
            source,
            args.prompt,
            model=model,
            use_agentic=not args.static_video,
            log=lambda msg: console.print(f"[dim]{msg}[/dim]"),
        )

        # Guardar checkpoint para poder re-renderizar sin volver a gastar tokens
        checkpoint_path = run_dir / "analysis.json"
        checkpoint_path.write_text(
            json.dumps(
                {
                    "source": source,
                    "prompt": args.prompt,
                    "model": model,
                    "plan": plan.model_dump(),
                },
                indent=2,
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
        console.print(f"[green]Análisis guardado en checkpoint:[/green] {checkpoint_path}")

    planned = build_clip_schedule(
        plan.clips,
        min_score=args.min_score,
        pad_before=args.pad_before,
        pad_after=args.pad_after,
        video_duration=video_duration,
        max_clips=args.max_clips,
    )

    if not planned:
        console.print(
            f"[yellow]No se encontraron clips con score >= {args.min_score}. "
            "Prueba bajar --min-score o ampliar el --prompt.[/yellow]"
        )
        return 0

    print_clips_table(plan, planned)

    if args.analyze_only:
        console.print("[cyan]Modo --analyze-only activado. Usa --from-plan para renderizar después.[/cyan]")
        return 0

    generated = render_clips(
        source,
        planned,
        output_dir=run_dir,
        platforms=args.platforms,
        layout=args.layout,
        log=lambda msg: console.print(msg),
    )

    resolved_channel = (plan.channel_name or "").strip() or detected_channel

    metadata_path, copy_path = export_social_copy(
        run_dir,
        source=source,
        channel_name=resolved_channel,
        game_detected=plan.game_detected,
        video_summary=plan.video_summary,
        clips=planned,
        generated_files=generated,
    )

    console.print(
        Panel.fit(
            f"[bold green]¡Listo! {len(planned)} clips generados.[/bold green]\n"
            f"Carpeta de salida: {run_dir}\n"
            f"Captions y hashtags: {copy_path}\n"
            f"Metadata JSON: {metadata_path}",
            title="Exportación completada",
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
