"""CLI del Locutor TTS para Generador Clips (Kokoro-82M local o Gemini TTS)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from config import DEFAULT_OUTPUT_DIR
from src.locutor_engine import (
    DEFAULT_KOKORO_VOICE,
    check_kokoro_environment,
    load_guion_json,
    resolve_output_dir,
    synthesize_kokoro_segment,
    synthesize_plan,
    _create_kokoro_instance,
)

import soundfile as sf

console = Console()


def run_environment_check() -> int:
    """Verifica Kokoro-82M, soundfile, pesos ONNX y voces en español."""
    info = check_kokoro_environment()
    table = Table(title="Estado del Locutor — Kokoro-82M")
    table.add_column("Componente", style="bold cyan")
    table.add_column("Estado")
    table.add_column("Detalle")

    table.add_row(
        "kokoro-onnx",
        "[green]OK[/green]" if info["kokoro_onnx_ok"] else "[red]FALTA[/red]",
        "Librería ONNX instalada" if info["kokoro_onnx_ok"] else "pip install kokoro-onnx soundfile",
    )
    table.add_row(
        "soundfile",
        "[green]OK[/green]" if info["soundfile_ok"] else "[red]FALTA[/red]",
        "Escritura WAV lista",
    )
    table.add_row(
        "kokoro-v1.0.onnx",
        "[green]OK[/green]" if info["model_exists"] else "[red]FALTA[/red]",
        info["model_path"],
    )
    table.add_row(
        "voices-v1.0.bin",
        "[green]OK[/green]" if info["voices_exists"] else "[red]FALTA[/red]",
        info["voices_path"],
    )
    voices = ", ".join(info["spanish_voices"]) if info["spanish_voices"] else info["error"] or "No cargadas"
    table.add_row(
        "Voces español",
        "[green]OK[/green]" if info["spanish_voices"] else "[red]ERROR[/red]",
        voices,
    )

    console.print(table)
    ready = bool(
        info["kokoro_onnx_ok"]
        and info["soundfile_ok"]
        and info["model_exists"]
        and info["voices_exists"]
        and info["spanish_voices"]
    )
    return 0 if ready else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Genera los audios de locución por escena y locucion.json desde un guion JSON."
    )
    parser.add_argument("--check", action="store_true", help="Verifica Kokoro-82M, pesos y voces en español.")
    parser.add_argument("--plan", help="Ruta al JSON generado por el Guionista (con clips[] y narration).")
    parser.add_argument(
        "--output-dir",
        help="Carpeta raíz del video en output/<video> (guardará en <output-dir>/locucion/).",
    )
    parser.add_argument(
        "--engine",
        choices=["kokoro", "gemini"],
        default="kokoro",
        help="Motor TTS a usar (por defecto: kokoro).",
    )
    parser.add_argument(
        "--voice",
        default=None,
        help=f"Voz a utilizar (Kokoro: em_alex, em_santa, ef_dora; por defecto: {DEFAULT_KOKORO_VOICE}).",
    )
    parser.add_argument("--speed", type=float, default=1.0, help="Velocidad de lectura (por defecto: 1.0).")
    parser.add_argument(
        "--pause",
        type=float,
        default=0.25,
        help="Silencio en segundos entre escenas en locucion_completa.wav (por defecto: 0.25).",
    )
    parser.add_argument(
        "--test-text",
        help="Prueba rápida de síntesis para validar la voz sin necesidad de un plan JSON.",
    )
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    if args.check:
        return run_environment_check()

    if args.test_text:
        voice = args.voice or DEFAULT_KOKORO_VOICE
        out_dir = Path(args.output_dir).resolve() if args.output_dir else (DEFAULT_OUTPUT_DIR / "_test_locutor")
        loc_dir = out_dir / "locucion"
        loc_dir.mkdir(parents=True, exist_ok=True)
        wav_out = loc_dir / "test_locutor.wav"
        kokoro = _create_kokoro_instance()
        samples, sr = synthesize_kokoro_segment(kokoro, args.test_text, voice=voice, speed=args.speed, lang="es")
        sf.write(str(wav_out), samples, sr)
        dur = len(samples) / sr
        console.print(f"[green]Audio de prueba generado:[/green] {wav_out} ({dur:.2f}s, {sr} Hz)")
        return 0

    if not args.plan:
        parser.error("Debes pasar --plan <guion.json>, --test-text \"...\" o --check.")

    plan_path = Path(args.plan).resolve()
    if not plan_path.is_file():
        console.print(f"[red]No existe el archivo de plan: {plan_path}[/red]")
        return 1

    plan_data = load_guion_json(plan_path)
    target_output_dir = resolve_output_dir(plan_path, args.output_dir)

    payload = synthesize_plan(
        plan_data,
        plan_file=str(plan_path),
        output_dir=target_output_dir,
        engine=args.engine,
        voice=args.voice,
        speed=args.speed,
        pause_sec=args.pause,
        log=lambda msg: console.print(f"[dim]{msg}[/dim]"),
    )

    table = Table(title=f"Locución generada ({payload['engine']} | voz: {payload['voice']})")
    table.add_column("#", justify="right", style="bold")
    table.add_column("Fase", style="cyan")
    table.add_column("Duración", justify="right", style="green")
    table.add_column("Línea de tiempo")
    table.add_column("Archivo")

    for seg in payload["segments"]:
        table.add_row(
            str(seg["scene_order"]),
            seg["phase"],
            f"{seg['duration_sec']:.2f}s",
            f"{seg['timeline_start_sec']:.2f}s -> {seg['timeline_end_sec']:.2f}s",
            Path(seg["audio_path"]).name,
        )
    console.print(table)

    console.print(
        Panel.fit(
            f"[bold green]¡Locución lista! {len(payload['segments'])} escenas ({payload['total_duration_sec']:.2f}s totales).[/bold green]\n"
            f"Audio maestro: {payload['full_audio_path']}\n"
            f"Manifiesto JSON: {Path(payload['full_audio_path']).parent / 'locucion.json'}",
            title="Locutor Completado",
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
