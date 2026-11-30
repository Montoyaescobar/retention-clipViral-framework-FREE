import json
import os
import subprocess
import tempfile
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import config
from src.overlay_renderer import classify_word_color, is_money_word
from src.schemas import PublicationJob


def probe_video_info(video_path: Path) -> Tuple[float, int, int]:
    """Obtiene (duración_seg, ancho, alto) del vídeo usando ffprobe."""
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-select_streams",
        "v:0",
        "-show_entries",
        "stream=width,height:format=duration",
        "-of",
        "json",
        str(video_path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    data = json.loads(res.stdout)
    duration = float(data["format"]["duration"])
    stream = data["streams"][0]
    width = int(stream["width"])
    height = int(stream["height"])
    return duration, width, height


def _probe_media_duration(media_path: Path) -> float:
    """Obtiene la duración real en segundos de cualquier archivo de audio o vídeo con ffprobe."""
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "json",
        str(media_path),
    ]
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, check=True)
        data = json.loads(res.stdout)
        return float(data.get("format", {}).get("duration", 0.0) or 0.0)
    except Exception:
        return 0.0


def _probe_video_fps(video_path: Path) -> float:
    """Obtiene el framerate real del vídeo con ffprobe (fallback 30 fps)."""
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-select_streams",
        "v:0",
        "-show_entries",
        "stream=r_frame_rate",
        "-of",
        "json",
        str(video_path),
    ]
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, check=True)
        data = json.loads(res.stdout)
        rate = data["streams"][0].get("r_frame_rate", "30/1")
        if "/" in rate:
            num, den = rate.split("/")
            val = float(num) / max(1.0, float(den))
        else:
            val = float(rate)
        return round(val) if 20 <= val <= 65 else 30.0
    except Exception:
        return 30.0


def _build_styled_tokens(text: str, base_color: str = "#FFFFFF") -> List[Dict[str, str]]:
    """Convierte texto en tokens coloreados dinámicamente según el contexto (dinero, peligro, gaming, impacto)."""
    if not text or not text.strip():
        return []
    words = text.strip().split()
    tokens: List[Dict[str, str]] = []
    any_colored = False

    for idx, w in enumerate(words):
        color = classify_word_color(w, default_color=base_color)
        if w.upper() in {"6", "VI", "6:"} and idx > 0 and words[idx - 1].lower().startswith("gta"):
            color = config.COLOR_GAMING
        if color != base_color:
            any_colored = True
        tokens.append({"text": w, "color": color})

    if not any_colored and tokens:
        longest_idx = max(range(len(tokens)), key=lambda i: len(tokens[i]["text"]))
        tokens[longest_idx]["color"] = config.COLOR_IMPACT

    return tokens


def _sanitize_magnifier_window(
    target_x_pct: float,
    target_y_pct: float,
    width_px: int,
    height_px: int,
    hook_enabled: bool,
    is_square_1x1: bool = False,
) -> Tuple[float, float, int, int]:
    """Evita que una lupa/PiP invada el Hook superior o el gameplay (16:9: y<68%; 1:1: y<80%)."""
    if is_square_1x1:
        # En formato 1:1 (gameplay y=420..1500 = 21.9%..78.1%), la lupa va entre 80% y 86% debajo del cuadro 1:1
        if target_y_pct < 80.0 or target_y_pct > 86.5:
            safe_h = min(height_px, 195)
            safe_w = min(width_px, 430)
            return 48.0, 83.5, safe_w, safe_h
        return target_x_pct, target_y_pct, min(width_px, 440), min(height_px, 210)
    if hook_enabled and target_y_pct < 68.0:
        # Reubicar automáticamente en la zona difuminada inferior segura (libre de Hook, gameplay y créditos)
        safe_h = min(height_px, 230)
        safe_w = min(width_px, 460)
        return 48.0, 79.5, safe_w, safe_h
    return target_x_pct, target_y_pct, width_px, height_px


def _resolve_channel_name(job: PublicationJob, json_path: Optional[Path] = None) -> Optional[str]:
    """Resuelve channel_name desde el JSON del clip o automáticamente desde ../metadata.json."""
    if job.channel_name and job.channel_name.strip():
        return job.channel_name.strip()

    candidates: List[Path] = []
    if json_path is not None:
        candidates.append(Path(json_path).resolve().parent.parent / "metadata.json")
    try:
        candidates.append(job.resolved_video_path().parent.parent / "metadata.json")
    except Exception:
        pass

    for meta_path in candidates:
        if meta_path.exists():
            try:
                meta = json.loads(meta_path.read_text(encoding="utf-8"))
                ch = str(meta.get("channel_name") or "").strip()
                if ch:
                    return ch
            except Exception:
                continue
    return None


def render_clip_remotion(
    job: PublicationJob,
    timed_words: List[dict],
    output_path: Path,
    concurrency: int = 4,
    frames: Optional[str] = None,
    log_level: str = "info",
    json_path: Optional[Path] = None,
) -> Tuple[Path, float, int, int]:
    """Compone y renderiza el clip final mediante Remotion (React + Chromium + FFmpeg) y valida con ffprobe."""
    if not config.NODE_EXE.exists():
        raise FileNotFoundError(f"Node.js no encontrado en: {config.NODE_EXE}")
    if not config.REMOTION_RENDER_SCRIPT.exists():
        raise FileNotFoundError(f"Script de Remotion no encontrado en: {config.REMOTION_RENDER_SCRIPT}")

    output_path = Path(output_path).resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)

    is_story = job.is_narrative_story() and bool(job.scenes)
    scenes_payload = []
    voiceover_payload = None

    if is_story:
        cursor_sec = 0.0
        for idx, sc in enumerate(job.scenes, start=1):
            sc_path = job.resolved_scene_video_path(sc)
            if not sc_path.exists():
                raise FileNotFoundError(f"Escena {idx} no encontrada en disco: {sc_path}")
            scenes_payload.append(
                {
                    "videoUrl": str(sc_path),
                    "startSec": round(cursor_sec, 4),
                    "durationSec": float(sc.duration_sec),
                    "trimStartSec": float(sc.trim_start_sec),
                    "playbackRate": float(sc.playback_rate),
                    "transitionIn": sc.transition_in,
                }
            )
            cursor_sec += float(sc.duration_sec)

        video_path = Path(scenes_payload[0]["videoUrl"])
        fps = min(30, int(round(_probe_video_fps(video_path))))
        duration = cursor_sec

        vo_path = job.resolved_voiceover_path()
        if vo_path is not None:
            if not vo_path.exists():
                raise FileNotFoundError(f"Audio voiceover no encontrado: {vo_path}")
            vo_dur = _probe_media_duration(vo_path)
            if vo_dur > duration + 0.1 and scenes_payload:
                # Extiende suavemente la última escena para no cortar antes de terminar la locución
                extra = vo_dur - duration
                scenes_payload[-1]["durationSec"] = round(scenes_payload[-1]["durationSec"] + extra, 4)
                duration = vo_dur
            voiceover_payload = {
                "audioUrl": str(vo_path),
                "volume": float(job.voiceover_track.volume if job.voiceover_track else 1.0),
            }

        gameplay_audio_volume = (
            float(job.gameplay_audio_volume) if job.gameplay_audio_volume is not None else 0.18
        )
    else:
        video_path = job.resolved_video_path()
        if not video_path.exists():
            raise FileNotFoundError(f"Vídeo base no encontrado: {video_path}")
        duration, _, _ = probe_video_info(video_path)
        fps = min(30, int(round(_probe_video_fps(video_path))))
        gameplay_audio_volume = (
            float(job.gameplay_audio_volume) if job.gameplay_audio_volume is not None else 1.0
        )

    duration_in_frames = max(1, int(round(duration * fps)))

    font_file = job.resolved_font_file()
    is_bebas = "bebas" in font_file.name.lower()
    font_family = "Bebas Neue" if is_bebas else config.DEFAULT_FONT_NAME

    is_square_1x1 = job.is_square_1x1()

    # Créditos: usa `credits` explícito o genera automáticamente desde `channel_name` (JSON o ../metadata.json)
    credits_payload = None
    if job.credits is not None:
        credits_payload = {
            "text": job.credits.text,
            "xPct": job.credits.x_pct,
            "yPct": job.credits.y_pct,
            "fontSizePx": job.credits.font_size_px,
            "opacity": job.credits.opacity,
            "color": job.credits.color,
        }
    else:
        resolved_channel = _resolve_channel_name(job, json_path=json_path)
        if resolved_channel:
            credits_payload = {
                "text": f"Créditos: {resolved_channel}",
                "xPct": 94.0,
                "yPct": 78.8 if is_square_1x1 else 76.0,
                "fontSizePx": 18,
                "opacity": 0.75,
                "color": "#FFFFFF",
            }

    # Subtítulos enriquecidos con flag `isMoney` para resaltar verde neón en dinero/victoria
    words_payload = [
        {
            "word": str(w["word"]),
            "start": float(w["start"]),
            "end": float(w["end"]),
            "isMoney": is_money_word(str(w["word"])),
        }
        for w in timed_words
    ]

    callouts_payload = []
    for co in job.resolved_callouts():
        react_payload = None
        if co.reaction is not None and co.reaction.image_path:
            react_payload = {
                "imageUrl": str(Path(co.reaction.image_path).resolve()),
                "position": co.reaction.position,
                "sizePx": co.reaction.size_px,
            }
        callouts_payload.append(
            {
                "type": co.type,
                "label": co.label,
                "start": float(co.start),
                "end": float(co.end),
                "xPct": float(co.x_pct),
                "yPct": float(co.y_pct),
                "widthPct": float(co.width_pct),
                "heightPct": float(co.height_pct),
                "color": co.color,
                "reaction": react_payload,
            }
        )

    hook_active = job.hook_enabled and bool(job.overlay_text.strip())
    magnifiers_payload = []
    for m in job.magnifiers:
        tx, ty, bw, bh = _sanitize_magnifier_window(
            float(m.target_x_pct), float(m.target_y_pct), int(m.size_px), int(m.size_px), hook_active, is_square_1x1
        )
        magnifiers_payload.append(
            {
                "start": float(m.start),
                "end": float(m.end),
                "label": m.label,
                "sourceXPct": float(m.source_x_pct),
                "sourceYPct": float(m.source_y_pct),
                "targetXPct": tx,
                "targetYPct": ty,
                "widthPx": bw,
                "heightPx": bh,
                "zoom": float(m.zoom),
                "shape": m.shape,
                "color": m.color,
                "showConnector": True,
            }
        )
    for pz in job.pip_zooms:
        raw_w = max(160, int(round((pz.window_width_pct / 100.0) * config.VIDEO_WIDTH)))
        raw_h = max(140, int(round((pz.window_height_pct / 100.0) * config.VIDEO_HEIGHT)))
        tx, ty, bw, bh = _sanitize_magnifier_window(
            float(pz.window_x_pct), float(pz.window_y_pct), raw_w, raw_h, hook_active, is_square_1x1
        )
        magnifiers_payload.append(
            {
                "start": float(pz.start),
                "end": float(pz.end),
                "label": pz.label,
                "sourceXPct": float(pz.source_x_pct),
                "sourceYPct": float(pz.source_y_pct),
                "targetXPct": tx,
                "targetYPct": ty,
                "widthPx": bw,
                "heightPx": bh,
                "zoom": float(pz.zoom_scale),
                "shape": "rounded",
                "color": pz.border_color,
                "showConnector": bool(pz.show_connector),
            }
        )

    camera_effects_payload = [
        {
            "type": ce.type,
            "start": float(ce.start),
            "end": float(ce.end),
            "intensity": ce.intensity,
        }
        for ce in job.camera_effects
    ]

    sfx_payload = []
    for item in job.sfx:
        raw_p = Path(item.path)
        sfx_path = raw_p if raw_p.is_absolute() else (config.GENERATOR_BASE_DIR / raw_p)
        if not sfx_path.exists():
            print(f"[Remotion][WARN] SFX no encontrado en disco, se omite: {item.path}")
            continue
        sfx_payload.append(
            {
                "audioUrl": str(sfx_path.resolve()),
                "start": float(item.start),
                "volume": float(item.volume),
                "purpose": item.purpose,
            }
        )

    cta_text = job.resolved_cta() if job.cta_enabled else ""
    if is_story:
        # En narrative_story dejar correr la tarjeta visual CTA sobre el respiro final sin voz (~2s) sin pisar la locución
        last_spoken_sec = max((float(w["end"]) for w in timed_words), default=0.0)
        silent_tail = max(0.0, duration - last_spoken_sec) if last_spoken_sec > 0 else 0.0
        if silent_tail >= 2.0:
            eff_cta_duration = round(min(silent_tail, max(2.0, min(4.0, float(job.cta_duration)))), 3)
        elif last_spoken_sec > 0:
            eff_cta_duration = 2.0
        else:
            eff_cta_duration = max(2.0, min(4.0, float(job.cta_duration)))
    else:
        eff_cta_duration = max(4.0, float(job.cta_duration))
    hook_reaction_payload = None
    if job.overlay_style and job.overlay_style.reaction and job.overlay_style.reaction.image_path:
        hr_path = job._resolve_media_path(job.overlay_style.reaction.image_path)
        if hr_path.exists():
            hook_reaction_payload = {
                "imageUrl": str(hr_path),
                "position": job.overlay_style.reaction.position,
                "sizePx": int(job.overlay_style.reaction.size_px),
            }
        else:
            print(f"[Remotion][WARN] Hook reaction PNG no encontrado: {hr_path}")

    props = {
        "mode": "narrative_story" if is_story else "clip",
        "isSquareLayout": is_square_1x1,
        "videoUrl": str(video_path),
        "scenes": scenes_payload,
        "gameplayAudioVolume": gameplay_audio_volume,
        "voiceover": voiceover_payload,
        "fps": fps,
        "durationInFrames": duration_in_frames,
        "width": config.VIDEO_WIDTH,
        "height": config.VIDEO_HEIGHT,
        "fontUrl": str(font_file),
        "fontFamily": font_family,
        "isBebas": is_bebas,
        "montserratFontUrl": str(config.HOOK_FONT_FILE) if config.HOOK_FONT_FILE.exists() else None,
        "emojiFontUrl": None,
        "hookEnabled": job.hook_enabled and bool(job.overlay_text.strip()),
        "hookTokens": _build_styled_tokens(job.overlay_text, base_color="#FFFFFF"),
        "hookY": job.resolved_hook_y(),
        "hookFontSize": job.resolved_hook_font_size(),
        "hookMaxWidth": job.resolved_hook_max_width(),
        "hookReaction": hook_reaction_payload,
        "brandWatermark": {
            "enabled": job.brand_watermark and config.BRAND_LOGO_PATH.exists(),
            "imageUrl": str(config.BRAND_LOGO_PATH) if config.BRAND_LOGO_PATH.exists() else None,
            "handle": job.brand_handle,
            "sizePx": config.BRAND_WATERMARK_SIZE_PX,
            "xPx": config.BRAND_WATERMARK_X_PX,
            "yPx": config.BRAND_WATERMARK_Y_PX,
            "opacity": config.BRAND_WATERMARK_OPACITY,
        },
        "bottomLogo": (
            {
                "imageUrl": str(Path(job.bottom_logo.image_path).resolve()),
                "xPx": job.bottom_logo.x_px,
                "yPx": job.bottom_logo.y_px,
                "maxWidthPx": job.bottom_logo.max_width_px,
                "opacity": job.bottom_logo.opacity,
            }
            if job.bottom_logo is not None
            else None
        ),
        "credits": credits_payload,
        "subtitlesEnabled": job.subtitles_enabled,
        "words": words_payload,
        "subtitleY": job.subtitle_style.resolved_y(),
        "subtitleFontSize": job.subtitle_style.resolved_font_size(),
        "subtitleShortFontSize": job.subtitle_style.resolved_short_font_size(),
        "subtitleMarginX": job.subtitle_style.resolved_margin_x(),
        "subtitleHighlightColor": job.subtitle_style.highlight_color,
        "subtitleMoneyColor": job.subtitle_style.money_highlight_color,
        "wordsPerChunk": job.subtitle_style.words_per_chunk,
        "subtitleUppercase": job.subtitle_style.uppercase,
        "zooms": [
            {
                "start": float(z.start),
                "end": float(z.end),
                "scale": float(z.scale),
                "focus": z.focus,
            }
            for z in job.resolved_zooms()
        ],
        "callouts": callouts_payload,
        "magnifiers": magnifiers_payload,
        "cameraEffects": camera_effects_payload,
        "seriesBadge": job.series_badge,
        "cta": {
            "enabled": job.cta_enabled and bool(cta_text),
            "tokens": _build_styled_tokens(cta_text, base_color=config.COLOR_IMPACT),
            "durationSec": eff_cta_duration,
            "blurPx": config.CTA_BLUR_RADIUS,
        },
        "epicMusic": (
            {
                "audioUrl": str(Path(job.epic_music.music_path).resolve()),
                "startSec": float(job.epic_music.start_sec),
                "musicOffsetSec": float(job.epic_music.music_offset_sec),
                "volume": float(job.epic_music.volume),
                "fadeInSec": float(job.epic_music.fade_in_sec),
                "epicFilter": bool(job.epic_music.epic_filter),
            }
            if job.epic_music is not None and Path(job.epic_music.music_path).exists()
            else None
        ),
        "bgm": (
            {
                "audioUrl": str(Path(job.bgm_path).resolve()),
                "volume": float(job.bgm_volume),
                "startSec": max(0.0, float(job.bgm_start_sec)),
            }
            if job.bgm_path and Path(job.bgm_path).exists()
            else None
        ),
        "sfx": sfx_payload,
    }

    with tempfile.TemporaryDirectory(prefix="remotion_props_") as tmpdir:
        props_file = Path(tmpdir) / "props.json"
        props_file.write_text(json.dumps(props, ensure_ascii=False, indent=2), encoding="utf-8")

        cmd = [
            str(config.NODE_EXE),
            str(config.REMOTION_RENDER_SCRIPT),
            "--props",
            str(props_file),
            "--out",
            str(output_path),
            "--concurrency",
            str(concurrency),
            "--log",
            log_level,
        ]
        if frames:
            cmd.extend(["--frames", frames])

        env = os.environ.copy()
        node_dir = str(config.NODE_EXE.parent)
        env["PATH"] = f"{node_dir}{os.pathsep}{env.get('PATH', '')}"
        # Heredar stdout/stderr directamente (sin capture_output/PIPE) para ver progreso en vivo y evitar deadlocks
        proc = subprocess.run(cmd, cwd=str(config.REMOTION_DIR), env=env)
        if proc.returncode != 0:
            raise RuntimeError(f"Remotion falló con código de salida {proc.returncode}")

    out_dur, out_w, out_h = probe_video_info(output_path)
    if out_w != config.VIDEO_WIDTH or out_h != config.VIDEO_HEIGHT or out_dur <= 0:
        raise RuntimeError(
            f"Validación ffprobe falló para {output_path}: {out_w}x{out_h}, duración {out_dur:.2f}s"
        )

    return output_path, out_dur, out_w, out_h
