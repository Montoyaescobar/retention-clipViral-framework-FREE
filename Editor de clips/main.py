import argparse
import json
import re
import shutil
import sys
from pathlib import Path
from typing import List, Optional

from rich.console import Console
from rich.table import Table

import config
from src.callout_preview import generate_callout_previews
from src.remotion_renderer import render_clip_remotion
from src.scanner import discover_projects, find_project_json_dir, resolve_project_name_from_json
from src.schemas import PublicationJob
from src.transcriber import transcribe_video
from src.translator import align_words_with_reference_manifest, prepare_timed_words

console = Console()


def _build_output_filename(json_path: Path, platform_folder: str) -> str:
    """Genera nombre limpio: <base>_editado_ig.mp4 o <base>_editado_tt.mp4."""
    stem = json_path.stem
    stem = re.sub(r"_(edicion|instagram|tiktok|ig|tt)+$", "", stem, flags=re.IGNORECASE)
    suffix = "ig" if platform_folder == "instagram" else "tt"
    return f"{stem}_editado_{suffix}.mp4"


def run_check() -> int:
    """Verifica FFmpeg, ffprobe, fuente Montserrat, librerías Python y conexión con Generador Clips."""
    table = Table(title="Verificación del Entorno — Editor de Clips")
    table.add_column("Componente", style="cyan")
    table.add_column("Estado", style="bold")
    table.add_column("Detalle")

    ok = True

    for binary in ("ffmpeg", "ffprobe"):
        path = shutil.which(binary)
        if path:
            table.add_row(binary, "[green]OK[/green]", path)
        else:
            table.add_row(binary, "[red]FALTA[/red]", "No encontrado en PATH")
            ok = False

    for mod_name in ("faster_whisper", "deep_translator", "pydantic", "rich", "PIL"):
        try:
            __import__(mod_name)
            table.add_row(f"Python: {mod_name}", "[green]OK[/green]", "Instalado")
        except ImportError:
            table.add_row(f"Python: {mod_name}", "[red]FALTA[/red]", "Ejecuta pip install -r requirements.txt")
            ok = False

    font_black = config.FONTS_DIR / "Montserrat-Black.ttf"
    if font_black.exists():
        table.add_row("Fuente Montserrat", "[green]OK[/green]", str(font_black))
    else:
        table.add_row("Fuente Montserrat", "[red]FALTA[/red]", f"Esperada en {font_black}")
        ok = False

    if config.EMOJI_FONT_PATH.exists():
        table.add_row("Fuente Emojis (Apple)", "[green]OK[/green]", str(config.EMOJI_FONT_PATH))
    else:
        table.add_row("Fuente Emojis (Apple)", "[yellow]AVISO[/yellow]", f"No encontrada en {config.EMOJI_FONT_PATH}")

    if config.NODE_EXE.exists():
        table.add_row("Node.js LTS", "[green]OK[/green]", str(config.NODE_EXE))
    else:
        table.add_row("Node.js LTS", "[red]FALTA[/red]", str(config.NODE_EXE))
        ok = False

    if config.REMOTION_RENDER_SCRIPT.exists():
        table.add_row("Remotion 4.0.242", "[green]OK[/green]", str(config.REMOTION_RENDER_SCRIPT))
    else:
        table.add_row("Remotion 4.0.242", "[red]FALTA[/red]", str(config.REMOTION_RENDER_SCRIPT))
        ok = False

    projects = discover_projects()
    if config.GENERATOR_OUTPUT_DIR.exists():
        total_jsons = sum(len(p.json_files) for p in projects)
        sources = ", ".join(sorted({p.source_subdir for p in projects})) or "ninguna"
        table.add_row(
            "Generador Clips/output",
            "[green]OK[/green]",
            f"{len(projects)} proyecto(s), {total_jsons} JSON(s) en {sources}/",
        )
    else:
        table.add_row("Generador Clips/output", "[yellow]AVISO[/yellow]", str(config.GENERATOR_OUTPUT_DIR))

    console.print(table)
    return 0 if ok else 1


def run_scan() -> int:
    """Lista los proyectos y archivos JSON disponibles en Generador Clips/output/*/edicion/ (o publicaciones/)."""
    projects = discover_projects()
    if not projects:
        console.print(
            f"[yellow]No se encontraron proyectos con edicion/ o publicaciones/ en {config.GENERATOR_OUTPUT_DIR}[/yellow]"
        )
        return 0

    for proj in projects:
        table = Table(title=f"Proyecto: {proj.name} (carpeta: {proj.source_subdir}/)")
        table.add_column("Archivo JSON", style="cyan")
        table.add_column("Plataforma", style="magenta")
        table.add_column("Clip #", justify="right")
        table.add_column("Zooms/Callouts", justify="center")
        table.add_column("Overlay / Hook")
        for jf in proj.json_files:
            try:
                data = json.loads(jf.read_text(encoding="utf-8"))
                job = PublicationJob(**data)
                fx_info = f"{len(job.resolved_zooms())}z / {len(job.resolved_callouts())}c"
                table.add_row(
                    jf.name,
                    job.platform,
                    str(job.clip_index),
                    fx_info,
                    job.overlay_text[:50],
                )
            except Exception as exc:
                table.add_row(jf.name, "[red]ERROR[/red]", "-", "-", str(exc))
        console.print(table)
    return 0


def process_json_file(
    json_path: Path,
    source_lang_override: Optional[str] = None,
    whisper_model: str = config.DEFAULT_WHISPER_MODEL,
    force_retranscribe: bool = False,
    engine: str = config.DEFAULT_RENDER_ENGINE,
    frames: Optional[str] = None,
    log_level: str = "info",
) -> Path:
    """Procesa un archivo JSON de edición y genera su MP4 en Editor de clips/output/<proyecto>/(instagram|tiktok)/."""
    json_path = Path(json_path).resolve()
    raw = json.loads(json_path.read_text(encoding="utf-8"))
    job = PublicationJob(**raw)

    platform_folder = job.normalized_platform()  # "instagram" o "tiktok"
    project_name = resolve_project_name_from_json(json_path)

    out_dir = config.OUTPUT_DIR / project_name / platform_folder
    out_file = out_dir / _build_output_filename(json_path, platform_folder)

    voiceover_path = job.resolved_voiceover_path()
    use_voiceover_subs = (
        job.subtitles_source == "voiceover"
        or (job.is_narrative_story() and voiceover_path is not None)
    )
    if use_voiceover_subs and voiceover_path is not None:
        effective_source_lang = "es"
        effective_target_lang = "es"
        whisper_input_path = voiceover_path
        audio_label = "voiceover: es"
    else:
        effective_source_lang = source_lang_override or job.source_lang or config.DEFAULT_SOURCE_LANG
        effective_target_lang = job.target_lang
        whisper_input_path = job.resolved_video_path()
        audio_label = f"audio: {effective_source_lang} → {effective_target_lang}"

    mode_tag = f" | modo: [cyan]{job.mode}[/cyan] ({len(job.scenes)} escenas)" if job.is_narrative_story() else ""
    console.print(
        f"\n[bold cyan]▶ Editando ({engine}):[/bold cyan] {json_path.name} "
        f"([magenta]{platform_folder}[/magenta]{mode_tag} | [yellow]{audio_label}[/yellow])"
    )

    timed_words: List[dict] = []
    if job.subtitles_enabled:
        console.print("  [dim]1/3 Transcribiendo con Whisper (o cargando caché)...[/dim]")
        transcript = transcribe_video(
            video_path=whisper_input_path,
            source_lang=effective_source_lang,
            model_size=whisper_model,
            force=force_retranscribe,
        )
        console.print("  [dim]2/3 Preparando subtítulos dinámicos flotantes...[/dim]")
        timed_words = prepare_timed_words(
            transcript=transcript,
            source_lang=effective_source_lang,
            target_lang=effective_target_lang,
            force=force_retranscribe,
        )
        manifest_path = job.resolved_subtitles_manifest_path()
        if manifest_path is not None:
            if manifest_path.exists():
                timed_words = align_words_with_reference_manifest(timed_words, manifest_path)
                console.print(f"  [dim]   ✓ Ortografía alineada con {manifest_path.name} ({len(timed_words)} palabras)[/dim]")
            else:
                console.print(f"  [yellow]Aviso: subtitles_reference_manifest no encontrado: {manifest_path}[/yellow]")

    console.print(f"  [dim]3/3 Componiendo y renderizando con Remotion → {out_file}[/dim]")
    result_path, out_dur, out_w, out_h = render_clip_remotion(
        job=job,
        timed_words=timed_words,
        output_path=out_file,
        frames=frames,
        log_level=log_level,
        json_path=json_path,
    )
    console.print(
        f"  [bold green]✓ Listo y verificado (ffprobe):[/bold green] {result_path} "
        f"([cyan]{out_w}x{out_h}[/cyan], {out_dur:.1f}s)"
    )
    return result_path


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Editor Técnico de Clips (Python + Whisper + FFmpeg) para Instagram Reels y TikTok."
    )
    parser.add_argument("--check", action="store_true", help="Verifica entorno, FFmpeg, ffprobe, Whisper y fuentes.")
    parser.add_argument("--scan", action="store_true", help="Lista los JSON detectados en Generador Clips/output.")
    parser.add_argument("--job", type=str, help="Ruta a un archivo JSON específico de edicion/ (o publicaciones/).")
    parser.add_argument("--project", type=str, help="Nombre de carpeta de proyecto en Generador Clips/output.")
    parser.add_argument("--all", action="store_true", help="Procesa todos los proyectos detectados.")
    parser.add_argument(
        "--source-lang",
        type=str,
        default=None,
        help="Idioma del audio del clip ('es' por defecto, 'en' para gameplays en inglés, o 'auto').",
    )
    parser.add_argument(
        "--whisper-model",
        type=str,
        default=config.DEFAULT_WHISPER_MODEL,
        help=f"Modelo de faster-whisper (tiny, base, small, medium). Por defecto: {config.DEFAULT_WHISPER_MODEL}.",
    )
    parser.add_argument("--force", action="store_true", help="Ignora caché de Whisper/traducción y reprocesa.")
    parser.add_argument(
        "--engine",
        type=str,
        choices=("remotion",),
        default=config.DEFAULT_RENDER_ENGINE,
        help="Motor de composición y renderizado (Remotion 4.0.242).",
    )
    parser.add_argument(
        "--frames",
        type=str,
        default=None,
        help="Rango de frames para prueba rápida en Remotion (ej. '0-90' para 3 segundos).",
    )
    parser.add_argument(
        "--log",
        type=str,
        choices=("error", "warn", "info", "verbose"),
        default="info",
        help="Nivel de log de Remotion (usa 'verbose' para diagnóstico).",
    )
    parser.add_argument(
        "--preview-callouts",
        action="store_true",
        help="Genera frames PNG con cuadrícula porcentual (0%-100%) para calibrar visualmente cada callout antes de renderizar.",
    )
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    if args.check:
        return run_check()
    if args.scan:
        return run_scan()

    json_targets: List[Path] = []
    if args.job:
        json_targets.append(Path(args.job))
    elif args.project:
        project_root = config.GENERATOR_OUTPUT_DIR / args.project
        found = find_project_json_dir(project_root)
        if not found:
            console.print(f"[red]No existe carpeta edicion/ ni publicaciones/ con JSONs en: {project_root}[/red]")
            return 1
        subdir_name, json_dir = found
        console.print(f"[dim]Leyendo JSONs desde {project_root.name}/{subdir_name}/[/dim]")
        json_targets.extend(sorted(json_dir.glob("*.json")))
    elif args.all:
        for proj in discover_projects():
            json_targets.extend(proj.json_files)
    else:
        parser.print_help()
        return 0

    if not json_targets:
        console.print("[yellow]No hay archivos JSON para procesar.[/yellow]")
        return 0

    if args.preview_callouts:
        total_previews = 0
        for jf in json_targets:
            try:
                raw = json.loads(jf.read_text(encoding="utf-8"))
                job = PublicationJob(**raw)
                project_name = resolve_project_name_from_json(jf)
                pngs = generate_callout_previews(job=job, json_path=jf, project_name=project_name)
                total_previews += len(pngs)
                console.print(f"[cyan]▶ {jf.name}[/cyan]: {len(pngs)} preview(s) en {config.PREVIEWS_DIR / project_name}")
            except Exception as exc:
                console.print(f"[bold red]✗ Error generando previews para {jf.name}:[/bold red] {exc}")
        console.print(f"\n[bold green]Resumen previews:[/bold green] {total_previews} imagen(es) generadas para calibración.")
        return 0

    success = 0
    for jf in json_targets:
        try:
            process_json_file(
                json_path=jf,
                source_lang_override=args.source_lang,
                whisper_model=args.whisper_model,
                force_retranscribe=args.force,
                engine=args.engine,
                frames=args.frames,
                log_level=args.log,
            )
            success += 1
        except Exception as exc:
            console.print(f"[bold red]✗ Error procesando {jf.name}:[/bold red] {exc}")

    console.print(f"\n[bold green]Resumen:[/bold green] {success}/{len(json_targets)} clips editados y verificados.")
    return 0 if success == len(json_targets) else 1


if __name__ == "__main__":
    sys.exit(main())
