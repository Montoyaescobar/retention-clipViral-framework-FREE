import subprocess
import tempfile
from pathlib import Path
from typing import List, Optional

from PIL import Image, ImageDraw, ImageFont

import config
from src.overlay_renderer import render_branding_png, render_callout_png, render_styled_text_png
from src.schemas import CalloutEffect, PublicationJob


def _hex_to_rgb(hex_color: str):
    c = hex_color.strip().lstrip("#")
    return int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)


def _draw_calibration_preview(
    img: Image.Image,
    co: CalloutEffect,
    idx: int,
    total: int,
    ts: float,
    callout_png: Optional[Path],
    hook_png: Optional[Path],
    branding_png: Optional[Path] = None,
    is_square_1x1: bool = False,
) -> Image.Image:
    """Compone cuadrícula porcentual + Hook real + Callout Pillow real (paridad 1:1 con el render final)."""
    base = img.convert("RGBA")
    overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    w, h = base.size

    try:
        font_sm = ImageFont.truetype(str(config.HOOK_FONT_FILE), 24)
        font_md = ImageFont.truetype(str(config.HOOK_FONT_FILE), 28)
    except Exception:
        font_sm = ImageFont.load_default()
        font_md = ImageFont.load_default()

    # Líneas secundarias cada 5%
    for pct in range(5, 100, 5):
        if pct % 10 == 0:
            continue
        gx = int(round((pct / 100.0) * w))
        gy = int(round((pct / 100.0) * h))
        draw.line([(gx, 0), (gx, h)], fill=(255, 255, 255, 38), width=1)
        draw.line([(0, gy), (w, gy)], fill=(255, 255, 255, 38), width=1)

    # Líneas principales cada 10%
    for pct in range(10, 100, 10):
        gx = int(round((pct / 100.0) * w))
        gy = int(round((pct / 100.0) * h))
        draw.line([(gx, 0), (gx, h)], fill=(255, 230, 0, 100), width=2)
        draw.line([(0, gy), (w, gy)], fill=(255, 230, 0, 100), width=2)
        draw.text((gx + 4, 118), f"X:{pct}%", font=font_sm, fill=(255, 230, 0, 220), stroke_width=3, stroke_fill=(0, 0, 0, 255))
        draw.text((10, gy + 4), f"Y:{pct}%", font=font_sm, fill=(255, 230, 0, 220), stroke_width=3, stroke_fill=(0, 0, 0, 255))

    # Límites seguros laterales (6%) y del vídeo central (1:1 y=420..1500 o 16:9 y=656..1264)
    safe_x = int(round(w * config.CALLOUT_SAFE_MARGIN_X_PCT))
    draw.line([(safe_x, 0), (safe_x, h)], fill=(0, 255, 102, 130), width=2)
    draw.line([(w - safe_x, 0), (w - safe_x, h)], fill=(0, 255, 102, 130), width=2)
    gp_top, gp_bot = (420, 1500) if is_square_1x1 else (656, 1264)
    draw.line([(0, gp_top), (w, gp_top)], fill=(0, 229, 255, 195), width=3)
    draw.line([(0, gp_bot), (w, gp_bot)], fill=(0, 229, 255, 195), width=3)
    if is_square_1x1:
        # Banda de subtítulos (1540..1620) en magenta sutil para verificar que nada la invada
        draw.rectangle([safe_x, 1540, w - safe_x, 1620], outline=(255, 0, 200, 160), width=2)

    # Si es box o highlight, dibujar el recuadro exacto (circle está desactivado por defecto)
    cx = int(round((co.x_pct / 100.0) * w))
    cy = int(round((co.y_pct / 100.0) * h))
    bw = max(20, int(round((co.width_pct / 100.0) * w)))
    bh = max(20, int(round((co.height_pct / 100.0) * h)))
    x0, y0 = cx - bw // 2, cy - bh // 2
    x1, y1 = cx + bw // 2, cy + bh // 2
    r, g, b = _hex_to_rgb(co.color)

    if co.type == "box":
        draw.rectangle([x0, y0, x1, y1], outline=(r, g, b, 255), width=7)
    elif co.type == "highlight":
        draw.rectangle([x0, y0, x1, y1], fill=(r, g, b, 75), outline=(r, g, b, 255), width=5)

    # Componer cuadrícula + Hook real + Callout Pillow real (paridad 1:1)
    composed = Image.alpha_composite(base, overlay)
    if hook_png and hook_png.exists():
        with Image.open(hook_png) as h_im:
            composed = Image.alpha_composite(composed, h_im.convert("RGBA"))
    if branding_png and branding_png.exists():
        with Image.open(branding_png) as b_im:
            composed = Image.alpha_composite(composed, b_im.convert("RGBA"))
    if callout_png and callout_png.exists():
        with Image.open(callout_png) as c_im:
            composed = Image.alpha_composite(composed, c_im.convert("RGBA"))

    # Banner superior informativo
    banner = Image.new("RGBA", base.size, (0, 0, 0, 0))
    bdraw = ImageDraw.Draw(banner)
    bdraw.rectangle([0, 0, w, 108], fill=(0, 0, 0, 215))
    eff_label = "LABEL (circle off)" if (co.type == "circle" and config.DISABLE_CIRCLE_CALLOUT) else co.type.upper()
    header1 = f"CALLOUT {idx}/{total} | t={ts:.2f}s [{co.start:.1f}s - {co.end:.1f}s] | {eff_label}"
    header2 = f"x_pct={co.x_pct}  y_pct={co.y_pct}  w_pct={co.width_pct}  h_pct={co.height_pct}  (margen 6% verde)"
    bdraw.text((20, 14), header1, font=font_md, fill=(255, 255, 255, 255))
    bdraw.text((20, 56), header2, font=font_md, fill=(0, 255, 102, 255))

    return Image.alpha_composite(composed, banner).convert("RGB")


def _draw_pip_calibration_preview(
    img: Image.Image,
    idx: int,
    total: int,
    ts: float,
    start: float,
    end: float,
    source_x_pct: float,
    source_y_pct: float,
    zoom: float,
    window_x_pct: float,
    window_y_pct: float,
    box_w: int,
    box_h: int,
    color: str,
    label: Optional[str],
    hook_png: Optional[Path],
    branding_png: Optional[Path] = None,
    is_square_1x1: bool = False,
) -> Image.Image:
    """Dibuja preview 1:1 de una lupa/PiP: cuadrícula porcentual + mira en origen + recorte ampliado real."""
    base = img.convert("RGBA")
    overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    w, h = base.size

    try:
        font_sm = ImageFont.truetype(str(config.HOOK_FONT_FILE), 24)
        font_md = ImageFont.truetype(str(config.HOOK_FONT_FILE), 28)
        font_lbl = ImageFont.truetype(str(config.HOOK_FONT_FILE), 32)
    except Exception:
        font_sm = ImageFont.load_default()
        font_md = ImageFont.load_default()
        font_lbl = ImageFont.load_default()

    # Cuadrícula porcentual (cada 5% sutil, cada 10% etiquetada)
    for pct in range(5, 100, 5):
        if pct % 10 == 0:
            continue
        gx = int(round((pct / 100.0) * w))
        gy = int(round((pct / 100.0) * h))
        draw.line([(gx, 0), (gx, h)], fill=(255, 255, 255, 38), width=1)
        draw.line([(0, gy), (w, gy)], fill=(255, 255, 255, 38), width=1)

    for pct in range(10, 100, 10):
        gx = int(round((pct / 100.0) * w))
        gy = int(round((pct / 100.0) * h))
        draw.line([(gx, 0), (gx, h)], fill=(255, 230, 0, 100), width=2)
        draw.line([(0, gy), (w, gy)], fill=(255, 230, 0, 100), width=2)
        draw.text((gx + 4, 118), f"X:{pct}%", font=font_sm, fill=(255, 230, 0, 220), stroke_width=3, stroke_fill=(0, 0, 0, 255))
        draw.text((10, gy + 4), f"Y:{pct}%", font=font_sm, fill=(255, 230, 0, 220), stroke_width=3, stroke_fill=(0, 0, 0, 255))

    # Límites del gameplay (1:1 y=420..1500 o 16:9 y=656..1264)
    gp_top, gp_bot = (420, 1500) if is_square_1x1 else (656, 1264)
    draw.line([(0, gp_top), (w, gp_top)], fill=(0, 229, 255, 195), width=3)
    draw.line([(0, gp_bot), (w, gp_bot)], fill=(0, 229, 255, 195), width=3)
    if is_square_1x1:
        safe_x = int(round(w * config.CALLOUT_SAFE_MARGIN_X_PCT))
        draw.rectangle([safe_x, 1540, w - safe_x, 1620], outline=(255, 0, 200, 160), width=2)

    src_x = int(round((source_x_pct / 100.0) * w))
    src_y = int(round((source_y_pct / 100.0) * h))
    dst_x = int(round((window_x_pct / 100.0) * w))
    dst_y = int(round((window_y_pct / 100.0) * h))
    r, g, b = _hex_to_rgb(color or "#00E5FF")

    # Área real muestreada en el vídeo origen
    half_src_w = (box_w / 2.0) / max(1.1, zoom)
    half_src_h = (box_h / 2.0) / max(1.1, zoom)
    sx0 = int(round(src_x - half_src_w))
    sy0 = int(round(src_y - half_src_h))
    sx1 = int(round(src_x + half_src_w))
    sy1 = int(round(src_y + half_src_h))

    # Línea conectora + caja origen + mira
    draw.line([(src_x, src_y), (dst_x, dst_y)], fill=(r, g, b, 230), width=5)
    draw.rectangle([sx0, sy0, sx1, sy1], outline=(r, g, b, 255), width=4)
    draw.ellipse([src_x - 14, src_y - 14, src_x + 14, src_y + 14], fill=(r, g, b, 255), outline=(0, 0, 0, 255), width=4)

    composed = Image.alpha_composite(base, overlay)
    if hook_png and hook_png.exists():
        with Image.open(hook_png) as h_im:
            composed = Image.alpha_composite(composed, h_im.convert("RGBA"))
    if branding_png and branding_png.exists():
        with Image.open(branding_png) as b_im:
            composed = Image.alpha_composite(composed, b_im.convert("RGBA"))

    # Recorte real ampliado dentro de la ventana flotante (simula exactamente Remotion)
    crop_box = (max(0, sx0), max(0, sy0), min(w, sx1), min(h, sy1))
    if crop_box[2] > crop_box[0] and crop_box[3] > crop_box[1]:
        cropped = base.crop(crop_box).resize((box_w, box_h), Image.Resampling.LANCZOS)
        wx0 = dst_x - box_w // 2
        wy0 = dst_y - box_h // 2
        composed.paste(cropped, (wx0, wy0))
        cdraw = ImageDraw.Draw(composed)
        cdraw.rectangle([wx0, wy0, wx0 + box_w, wy0 + box_h], outline=(r, g, b, 255), width=6)
        if label:
            cdraw.text(
                (dst_x, wy0 + box_h + 26),
                label.upper(),
                font=font_lbl,
                fill=(255, 255, 255, 255),
                anchor="mm",
                stroke_width=4,
                stroke_fill=(0, 0, 0, 255),
            )

    # Banner superior informativo
    banner = Image.new("RGBA", base.size, (0, 0, 0, 0))
    bdraw = ImageDraw.Draw(banner)
    bdraw.rectangle([0, 0, w, 108], fill=(0, 0, 0, 215))
    header1 = f"LUPA/PIP {idx}/{total} | t={ts:.2f}s [{start:.1f}s - {end:.1f}s] | zoom={zoom:.1f}x"
    header2 = f"src=({source_x_pct}%, {source_y_pct}%) -> win=({window_x_pct}%, {window_y_pct}%) [{box_w}x{box_h}px]"
    bdraw.text((20, 14), header1, font=font_md, fill=(255, 255, 255, 255))
    bdraw.text((20, 56), header2, font=font_md, fill=(0, 229, 255, 255))

    return Image.alpha_composite(composed, banner).convert("RGB")


def _resolve_frame_source(job: PublicationJob, timeline_ts: float) -> tuple[Path, float]:
    """Resuelve (ruta_video, timestamp_interno) soportando tanto vídeo único como escenas secuenciales."""
    if job.is_narrative_story() and job.scenes:
        cursor = 0.0
        for sc in job.scenes:
            end_sec = cursor + float(sc.duration_sec)
            if timeline_ts < end_sec or sc is job.scenes[-1]:
                local_offset = max(0.0, timeline_ts - cursor) * float(sc.playback_rate)
                return job.resolved_scene_video_path(sc), max(0.0, float(sc.trim_start_sec) + local_offset)
            cursor = end_sec
    return job.resolved_video_path(), max(0.0, timeline_ts)


def _build_temporal_storyboard(
    job: PublicationJob,
    timestamps: List[float],
    labels: List[str],
    title: str,
    tmpdir: Path,
    prefix: str,
    is_square_1x1: bool = False,
) -> Image.Image:
    """Genera una tira 2x2 (Antes -> Durante -> Fin -> +2.5s) para verificar profundidad 3D y evitar errores de perspectiva."""
    cell_w, cell_h = (460, 460) if is_square_1x1 else (540, 320)
    crop_filter = f"crop={config.VIDEO_WIDTH}:1080:0:420" if is_square_1x1 else f"crop={config.VIDEO_WIDTH}:608:0:656"
    header_h = 68
    canvas = Image.new("RGB", (cell_w * 2, cell_h * 2 + header_h), (14, 14, 18))
    draw = ImageDraw.Draw(canvas)
    try:
        font_hdr = ImageFont.truetype(str(config.HOOK_FONT_FILE), 24)
        font_lbl = ImageFont.truetype(str(config.HOOK_FONT_FILE), 22)
    except Exception:
        font_hdr = ImageFont.load_default()
        font_lbl = ImageFont.load_default()

    draw.rectangle([0, 0, cell_w * 2, header_h], fill=(0, 0, 0))
    draw.text((18, 18), title, font=font_hdr, fill=(0, 229, 255))

    for i, (ts, lbl) in enumerate(zip(timestamps[:4], labels[:4])):
        raw_p = tmpdir / f"{prefix}_sb_{i}.png"
        src_vid, src_ts = _resolve_frame_source(job, ts)
        cmd = [
            "ffmpeg",
            "-y",
            "-ss",
            f"{max(0.0, src_ts):.3f}",
            "-i",
            str(src_vid),
            "-frames:v",
            "1",
            "-vf",
            f"scale={config.VIDEO_WIDTH}:{config.VIDEO_HEIGHT}:flags=lanczos,{crop_filter},scale={cell_w}:{cell_h}:flags=lanczos",
            "-loglevel",
            "error",
            str(raw_p),
        ]
        subprocess.run(cmd, check=False)
        col = i % 2
        row = i // 2
        ox = col * cell_w
        oy = header_h + row * cell_h
        if raw_p.exists():
            with Image.open(raw_p) as cell_im:
                canvas.paste(cell_im.convert("RGB"), (ox, oy))
        draw.rectangle([ox, oy, ox + cell_w - 1, oy + cell_h - 1], outline=(255, 230, 0), width=3)
        draw.rectangle([ox + 6, oy + 6, ox + 270, oy + 40], fill=(0, 0, 0))
        draw.text((ox + 14, oy + 11), f"{lbl} ({ts:.1f}s)", font=font_lbl, fill=(255, 230, 0))

    return canvas


def generate_callout_previews(job: PublicationJob, json_path: Path, project_name: str) -> List[Path]:
    """Genera 1 PNG con cuadrícula porcentual + Hook + Callout/Lupa real por cada callout y pip_zoom del JSON."""
    callouts = job.resolved_callouts()
    has_pips = bool(job.pip_zooms or job.magnifiers)
    if not callouts and not has_pips:
        return []

    video_path = job.resolved_video_path()
    if not video_path.exists():
        raise FileNotFoundError(f"Vídeo base no encontrado: {video_path}")

    out_dir = config.PREVIEWS_DIR / project_name
    out_dir.mkdir(parents=True, exist_ok=True)
    generated: List[Path] = []

    is_square_1x1 = job.is_square_1x1()

    with tempfile.TemporaryDirectory(prefix="callout_prev_") as tmpdir:
        tmp = Path(tmpdir)
        font_file = job.resolved_font_file()

        # Renderizar el Hook real para validar que ningún callout lo solape
        hook_png: Optional[Path] = None
        if job.hook_enabled and job.overlay_text.strip():
            hook_png = render_styled_text_png(
                output_path=tmp / "hook.png",
                text=job.overlay_text,
                center_y=job.resolved_hook_y(),
                font_size=job.resolved_hook_font_size(),
                max_width=job.resolved_hook_max_width(),
                stroke_width=config.HOOK_STROKE_WIDTH,
                uppercase=True,
                dynamic_colors=True,
                base_color="#FFFFFF",
                font_file=font_file,
            )

        branding_png: Optional[Path] = None
        if job.brand_watermark or job.bottom_logo is not None or job.credits is not None:
            branding_png = render_branding_png(
                output_path=tmp / "branding.png",
                bottom_logo=job.bottom_logo,
                credits=job.credits,
                brand_watermark=job.brand_watermark,
            )

        for idx, co in enumerate(callouts, start=1):
            ts = round(min(co.end - 0.1, co.start + min(0.35, max(0.05, (co.end - co.start) * 0.3))), 3)
            ts = max(0.0, ts)
            src_vid, src_ts = _resolve_frame_source(job, ts)
            raw_frame = tmp / f"raw_{idx:02d}.png"
            cmd = [
                "ffmpeg",
                "-y",
                "-ss",
                f"{src_ts:.3f}",
                "-i",
                str(src_vid),
                "-frames:v",
                "1",
                "-vf",
                f"scale={config.VIDEO_WIDTH}:{config.VIDEO_HEIGHT}:flags=lanczos",
                "-loglevel",
                "error",
                str(raw_frame),
            ]
            subprocess.run(cmd, check=True)

            callout_png = render_callout_png(
                output_path=tmp / f"callout_{idx:02d}.png",
                callout_type=co.type,
                label=co.label,
                x_pct=co.x_pct,
                y_pct=co.y_pct,
                width_pct=co.width_pct,
                height_pct=co.height_pct,
                color=co.color,
                reaction=co.reaction,
                font_file=font_file,
            )

            with Image.open(raw_frame) as im:
                annotated = _draw_calibration_preview(
                    im, co, idx, len(callouts), ts, callout_png, hook_png, branding_png, is_square_1x1=is_square_1x1
                )
                out_png = out_dir / f"{json_path.stem}_callout_{idx:02d}.png"
                annotated.save(out_png, format="PNG")
                generated.append(out_png)

        # Previews de lupas / pip_zooms (calibración obligatoria del punto de zoom y la ventana flotante)
        pips_to_preview = []
        for m in job.magnifiers:
            pips_to_preview.append(
                (m.start, m.end, m.source_x_pct, m.source_y_pct, m.zoom, m.target_x_pct, m.target_y_pct, m.size_px, m.size_px, m.color, m.label)
            )
        for pz in job.pip_zooms:
            bw = max(160, int(round((pz.window_width_pct / 100.0) * config.VIDEO_WIDTH)))
            bh = max(140, int(round((pz.window_height_pct / 100.0) * config.VIDEO_HEIGHT)))
            pips_to_preview.append(
                (pz.start, pz.end, pz.source_x_pct, pz.source_y_pct, pz.zoom_scale, pz.window_x_pct, pz.window_y_pct, bw, bh, pz.border_color, pz.label)
            )

        for idx, (st, en, sx, sy, zm, wx, wy, bw, bh, col, lbl) in enumerate(pips_to_preview, start=1):
            ts = round(max(0.0, (st + en) / 2.0), 3)
            src_vid, src_ts = _resolve_frame_source(job, ts)
            raw_frame = tmp / f"raw_pip_{idx:02d}.png"
            cmd = [
                "ffmpeg",
                "-y",
                "-ss",
                f"{src_ts:.3f}",
                "-i",
                str(src_vid),
                "-frames:v",
                "1",
                "-vf",
                f"scale={config.VIDEO_WIDTH}:{config.VIDEO_HEIGHT}:flags=lanczos",
                "-loglevel",
                "error",
                str(raw_frame),
            ]
            subprocess.run(cmd, check=True)
            with Image.open(raw_frame) as im:
                annotated = _draw_pip_calibration_preview(
                    im, idx, len(pips_to_preview), ts, st, en, sx, sy, zm, wx, wy, bw, bh, col, lbl, hook_png, branding_png, is_square_1x1=is_square_1x1
                )
                out_png = out_dir / f"{json_path.stem}_pip_{idx:02d}.png"
                annotated.save(out_png, format="PNG")
                generated.append(out_png)

            # Storyboard temporal 2x2 (Antes -> Durante -> Fin -> +2.5s) para evitar ilusiones de perspectiva 3D
            sb_ts = [st, (st + en) / 2.0, en, en + 2.5]
            sb_lbls = ["1. INICIO", "2. MITAD", "3. FIN", "4. +2.5s DESPUES"]
            sb_img = _build_temporal_storyboard(
                job=job,
                timestamps=sb_ts,
                labels=sb_lbls,
                title=f"STORYBOARD 2x2 LUPA {idx}: {lbl or 'PIP'} [{st:.1f}s - {en:.1f}s]",
                tmpdir=tmp,
                prefix=f"pip_{idx:02d}",
                is_square_1x1=is_square_1x1,
            )
            sb_out = out_dir / f"{json_path.stem}_pip_{idx:02d}_storyboard.png"
            sb_img.save(sb_out, format="PNG")
            generated.append(sb_out)

    return generated
