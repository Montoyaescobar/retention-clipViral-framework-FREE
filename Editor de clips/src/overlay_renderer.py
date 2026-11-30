import re
import unicodedata
from pathlib import Path
from typing import List, Optional, Tuple

from PIL import Image, ImageDraw, ImageFont

import config

# Patrón para separar emojis (incluyendo secuencias con FE0F) del texto normal
_EMOJI_RUN_RE = re.compile(
    "("
    "[\U0001F1E0-\U0001F1FF]{2}|"
    "[\U0001F300-\U0001FAFF\U00002300-\U000023FF\U00002600-\U000027BF]"
    "(?:\uFE0F|\u200D[\U0001F300-\U0001FAFF\U00002300-\U000023FF\U00002600-\U000027BF])*"
    ")",
    flags=re.UNICODE,
)

_MONEY_KEYWORDS = {
    "dolar", "dolares", "dinero", "millon", "millones", "reales", "real", "premio",
    "premios", "gana", "gano", "ganancia", "ganancias", "boveda", "oro", "joya",
    "joyas", "efectivo", "botin", "pago", "roba", "robe", "robo", "robar",
    "robaria", "robarias", "victoria", "rico", "fortuna", "cash", "bank", "banco",
}
_DANGER_KEYWORDS = {
    "explota", "explosion", "vuela", "peligro", "muerte", "policia", "ultimo",
    "ultima", "segundo", "segundos", "reloj", "alarma", "fuego", "disparo",
    "disparos", "cuidado", "error", "errores", "pierde", "limite", "urgente",
    "extremo", "caos", "despega", "despegue",
}
_GAMING_KEYWORDS = {
    "gta", "gtavi", "minecraft", "fortnite", "nivel", "truco", "fps", "gamer",
    "gaming", "juego", "secreto", "modo", "hud", "mapa", "gameplay", "clips",
}
_IMPACT_KEYWORDS = {
    "mama", "hora", "horas", "todo", "toda", "perfecto", "perfecta", "imposible",
    "locura", "historia", "epico", "epica", "increible", "nunca", "siempre",
    "reto", "brutal", "viral", "verdad", "final", "comenta", "guarda", "sigue",
}


def _normalize_word(word: str) -> str:
    """Quita tildes y puntuación para clasificar la palabra por contexto."""
    nfkd = unicodedata.normalize("NFD", word.lower())
    no_accents = "".join(ch for ch in nfkd if unicodedata.category(ch) != "Mn")
    return re.sub(r"[^a-z0-9$:]", "", no_accents)


def classify_word_color(word: str, default_color: str = "#FFFFFF") -> str:
    """Asigna color dinámico según la temática de la palabra clave."""
    norm = _normalize_word(word)
    if not norm:
        return default_color

    # Dinero / cifras con $
    if "$" in word or norm in _MONEY_KEYWORDS:
        return config.COLOR_MONEY
    # Urgencia / reloj tipo 00:01 / peligro
    if re.match(r"^\d{2}:\d{2}$", norm) or norm in _DANGER_KEYWORDS:
        return config.COLOR_DANGER
    # Gaming / tecnología (incluye '6' si acompaña a GTA, pero aquí palabras clave)
    if norm in _GAMING_KEYWORDS:
        return config.COLOR_GAMING
    # Impacto general / revelaciones / números destacados
    if norm in _IMPACT_KEYWORDS:
        return config.COLOR_IMPACT

    return default_color


def is_money_word(word: str) -> bool:
    """Detecta si una palabra de subtítulo trata sobre dinero/premios/victoria."""
    norm = _normalize_word(word)
    return "$" in word or norm in _MONEY_KEYWORDS


def _hex_to_rgba(hex_color: str, alpha: int = 255) -> Tuple[int, int, int, int]:
    c = hex_color.strip().lstrip("#")
    return int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16), alpha


def _render_emoji_bitmap(emoji_str: str, target_px: int, emoji_font: Optional[ImageFont.FreeTypeFont]) -> Optional[Image.Image]:
    """Renderiza un emoji a color real usando AppleColorEmoji.ttf (strike 137) y lo escala suavemente."""
    if emoji_font is None:
        return None
    try:
        canvas = Image.new("RGBA", (220, 220), (0, 0, 0, 0))
        draw = ImageDraw.Draw(canvas)
        draw.text((20, 20), emoji_str, font=emoji_font, embedded_color=True)
        bbox = canvas.getbbox()
        if not bbox:
            return None
        cropped = canvas.crop(bbox)
        w, h = cropped.size
        scale = target_px / max(w, h)
        new_size = (max(1, int(round(w * scale))), max(1, int(round(h * scale))))
        return cropped.resize(new_size, Image.Resampling.LANCZOS)
    except Exception:
        return None


def _tokenize_with_emojis(text: str) -> List[Tuple[str, str]]:
    """Devuelve lista de tuplas (kind, value) donde kind es 'emoji' o 'word'."""
    tokens: List[Tuple[str, str]] = []
    parts = _EMOJI_RUN_RE.split(text)
    for part in parts:
        if not part:
            continue
        if _EMOJI_RUN_RE.fullmatch(part):
            tokens.append(("emoji", part))
        else:
            for w in part.split():
                if w:
                    tokens.append(("word", w))
    return tokens


def render_styled_text_png(
    output_path: Path,
    text: str,
    center_y: int,
    font_size: int = config.HOOK_FONT_SIZE,
    max_width: int = config.HOOK_MAX_WIDTH,
    stroke_width: int = config.HOOK_STROKE_WIDTH,
    uppercase: bool = True,
    dynamic_colors: bool = True,
    base_color: str = "#FFFFFF",
    font_file: Optional[Path] = None,
) -> Optional[Path]:
    """Renderiza texto con fuente configurable (Montserrat Black / Bebas Neue) + colores dinámicos + AppleColorEmoji a color."""
    if not text or not text.strip():
        return None

    font_path = Path(font_file) if font_file else config.HOOK_FONT_FILE
    if not font_path.exists():
        raise FileNotFoundError(f"Fuente no encontrada: {font_path}")

    # Bebas Neue es condensada: compensar +22% de altura para mantener presencia visual potente
    eff_font_size = int(round(font_size * 1.22)) if "bebas" in font_path.name.lower() else font_size
    font = ImageFont.truetype(str(font_path), eff_font_size)
    emoji_font: Optional[ImageFont.FreeTypeFont] = None
    if config.EMOJI_FONT_PATH.exists():
        try:
            emoji_font = ImageFont.truetype(str(config.EMOJI_FONT_PATH), 137)
        except Exception:
            emoji_font = None

    tokens = _tokenize_with_emojis(text.strip())
    if not tokens:
        return None

    dummy = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
    d_measure = ImageDraw.Draw(dummy)
    space_w = int(round(d_measure.textlength(" ", font=font)))
    emoji_target_px = int(round(font_size * 1.05))

    # Preparar ítems medidos (palabra o bitmap emoji)
    measured: List[dict] = []
    any_colored = False
    for idx, (kind, val) in enumerate(tokens):
        if kind == "emoji":
            bmp = _render_emoji_bitmap(val, emoji_target_px, emoji_font)
            if bmp is not None:
                measured.append({"kind": "emoji", "img": bmp, "w": bmp.width, "h": bmp.height})
        else:
            display = val.upper() if uppercase else val
            color = classify_word_color(val, default_color=base_color) if dynamic_colors else base_color
            # Resaltar número '6' en cian si sigue a 'GTA'
            if dynamic_colors and display in {"6", "VI", "6:"} and idx > 0 and _normalize_word(tokens[idx - 1][1]) == "gta":
                color = config.COLOR_GAMING
            if color != base_color:
                any_colored = True
            w = int(round(d_measure.textlength(display, font=font)))
            measured.append({"kind": "word", "text": display, "color": color, "w": w})

    if not measured:
        return None

    # Garantizar que nunca quede todo en blanco si dynamic_colors está activo
    if dynamic_colors and not any_colored:
        word_items = [m for m in measured if m["kind"] == "word" and len(m["text"]) >= 4]
        if word_items:
            longest = max(word_items, key=lambda m: len(m["text"]))
            longest["color"] = config.COLOR_IMPACT

    # Envolver en líneas respetando max_width (820-880 px)
    lines: List[List[dict]] = []
    current_line: List[dict] = []
    current_w = 0

    for item in measured:
        add_w = item["w"] + (space_w if current_line else 0)
        if current_line and (current_w + add_w > max_width):
            lines.append(current_line)
            current_line = [item]
            current_w = item["w"]
        else:
            current_line.append(item)
            current_w += add_w
    if current_line:
        lines.append(current_line)

    # Si tiene 4+ líneas y estamos usando HOOK_FONT_SIZE, reducir suavemente para no tocar el vídeo central
    if len(lines) >= 4 and font_size >= config.HOOK_FONT_SIZE:
        return render_styled_text_png(
            output_path=output_path,
            text=text,
            center_y=center_y,
            font_size=config.HOOK_LONG_FONT_SIZE,
            max_width=max_width,
            stroke_width=max(7, stroke_width - 1),
            uppercase=uppercase,
            dynamic_colors=dynamic_colors,
            base_color=base_color,
            font_file=font_path,
        )

    line_height = int(round(eff_font_size * 1.18))
    total_h = line_height * len(lines)
    start_y = int(round(center_y - total_h / 2))

    canvas = Image.new("RGBA", (config.VIDEO_WIDTH, config.VIDEO_HEIGHT), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)

    shadow_offset_y = 8
    shadow_color = (0, 0, 0, 215)
    stroke_rgba = (0, 0, 0, 255)

    for line_idx, line in enumerate(lines):
        line_w = sum(it["w"] for it in line) + space_w * max(0, len(line) - 1)
        x = int(round((config.VIDEO_WIDTH - line_w) / 2))
        y = start_y + line_idx * line_height

        for item in line:
            if item["kind"] == "word":
                txt = item["text"]
                fill_rgba = _hex_to_rgba(item["color"])
                # Sombra paralela marcada
                draw.text(
                    (x, y + shadow_offset_y),
                    txt,
                    font=font,
                    fill=shadow_color,
                    stroke_width=stroke_width,
                    stroke_fill=shadow_color,
                )
                # Texto principal con trazo negro grueso (7-9 px)
                draw.text(
                    (x, y),
                    txt,
                    font=font,
                    fill=fill_rgba,
                    stroke_width=stroke_width,
                    stroke_fill=stroke_rgba,
                )
                x += item["w"] + space_w
            else:
                bmp: Image.Image = item["img"]
                ey = y + int(round((font_size - bmp.height) / 2)) + 4
                canvas.alpha_composite(bmp, (x, ey))
                x += item["w"] + space_w

    output_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(output_path, format="PNG")
    return output_path


def render_speedup_overlay_png(
    output_path: Path,
    top_title: str,
    mid_title: str,
    bottom_question: str,
) -> Path:
    """Combina título grande arriba, subtítulo emotivo y pregunta grande abajo en un único PNG 1080x1920 con emojis Apple."""
    canvas = Image.new("RGBA", (config.VIDEO_WIDTH, config.VIDEO_HEIGHT), (0, 0, 0, 0))
    tmp_dir = output_path.parent

    blocks = [
        (top_title, 360, 62, 860, "#FFFFFF"),
        (mid_title, 565, 76, 860, config.COLOR_MONEY),
        (bottom_question, 1420, 58, 860, config.COLOR_IMPACT),
    ]
    for idx, (txt, cy, fsize, maxw, base_col) in enumerate(blocks):
        if not txt or not txt.strip():
            continue
        part_path = tmp_dir / f"_spd_part_{idx}.png"
        rendered = render_styled_text_png(
            output_path=part_path,
            text=txt,
            center_y=cy,
            font_size=fsize,
            max_width=maxw,
            stroke_width=8,
            uppercase=True,
            dynamic_colors=True,
            base_color=base_col,
        )
        if rendered and rendered.exists():
            with Image.open(rendered) as im:
                canvas.alpha_composite(im.convert("RGBA"), (0, 0))
            rendered.unlink(missing_ok=True)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(output_path, format="PNG")
    return output_path


def render_callout_png(
    output_path: Path,
    callout_type: str,
    label: Optional[str],
    x_pct: float,
    y_pct: float,
    width_pct: float = 24.0,
    height_pct: float = 10.0,
    color: str = "#FFE600",
    reaction: Optional[object] = None,
    font_file: Optional[Path] = None,
) -> Optional[Path]:
    """Renderiza un callout en Pillow (PNG 1080x1920) con paridad exacta al píxel entre preview y render final.
    - `circle` está desactivado por defecto (se renderiza únicamente el `label` comercial).
    - `arrow` se mantiene como excepción opcional para objetos pequeños/aislados.
    - `label` se dibuja en una píldora oscura de alto contraste con borde dorado/color, stroke + sombra,
      soporte de AppleColorEmoji a color y clamping estricto (margen lateral >= 6%, sin solapar Hook ni subtítulos).
    """
    canvas = Image.new("RGBA", (config.VIDEO_WIDTH, config.VIDEO_HEIGHT), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)

    cx = int(round((x_pct / 100.0) * config.VIDEO_WIDTH))
    cy = int(round((y_pct / 100.0) * config.VIDEO_HEIGHT))
    bw = max(40, int(round((width_pct / 100.0) * config.VIDEO_WIDTH)))
    bh = max(40, int(round((height_pct / 100.0) * config.VIDEO_HEIGHT)))
    border_rgba = _hex_to_rgba(color, 255)
    eff_type = callout_type.lower().strip()

    # Desactivar circle por defecto -> solo label comercial
    if eff_type == "circle" and config.DISABLE_CIRCLE_CALLOUT:
        eff_type = "label"

    drew_anything = False

    # Flecha opcional únicamente para objetos pequeños/aislados (dibujada en Pillow con sombra y borde negro)
    if eff_type == "arrow":
        arrow_pts_shadow = [
            (cx - 16, cy - 92), (cx + 16, cy - 92), (cx + 16, cy - 30),
            (cx + 38, cy - 30), (cx, cy + 6), (cx - 38, cy - 30), (cx - 16, cy - 30),
        ]
        arrow_pts = [
            (cx - 16, cy - 98), (cx + 16, cy - 98), (cx + 16, cy - 36),
            (cx + 38, cy - 36), (cx, cy), (cx - 38, cy - 36), (cx - 16, cy - 36),
        ]
        draw.polygon(arrow_pts_shadow, fill=(0, 0, 0, 180))
        draw.polygon(arrow_pts, fill=border_rgba, outline=(0, 0, 0, 255), width=5)
        drew_anything = True

    # Label comercial en píldora oscura de alto contraste con borde amarillo/dorado + AppleColorEmoji
    if label and label.strip():
        active_font_path = Path(font_file) if font_file else config.HOOK_FONT_FILE
        is_bebas = "bebas" in active_font_path.name.lower()
        font_size = int(round(config.CALLOUT_FONT_SIZE * 1.24)) if is_bebas else config.CALLOUT_FONT_SIZE
        font = ImageFont.truetype(str(active_font_path), font_size)
        emoji_font: Optional[ImageFont.FreeTypeFont] = None
        if config.EMOJI_FONT_PATH.exists():
            try:
                emoji_font = ImageFont.truetype(str(config.EMOJI_FONT_PATH), 137)
            except Exception:
                emoji_font = None

        tokens = _tokenize_with_emojis(label.strip())
        if tokens:
            dummy = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
            d_m = ImageDraw.Draw(dummy)
            space_w = int(round(d_m.textlength(" ", font=font)))
            emoji_px = int(round(font_size * 1.02))

            margin_x = int(round(config.VIDEO_WIDTH * config.CALLOUT_SAFE_MARGIN_X_PCT))  # >= 65 px
            pad_x = 30
            pad_y = 18
            max_content_w = config.VIDEO_WIDTH - (margin_x * 2) - (pad_x * 2)

            measured: List[dict] = []
            for kind, val in tokens:
                if kind == "emoji":
                    bmp = _render_emoji_bitmap(val, emoji_px, emoji_font)
                    if bmp is not None:
                        measured.append({"kind": "emoji", "img": bmp, "w": bmp.width, "h": bmp.height})
                else:
                    disp = val.upper()
                    w_txt = int(round(d_m.textlength(disp, font=font)))
                    measured.append({"kind": "word", "text": disp, "w": w_txt})

            # Si la etiqueta excede el ancho seguro, reducir fuente ligeramente para mantener 1 línea limpia
            content_w = sum(m["w"] for m in measured) + space_w * max(0, len(measured) - 1)
            if content_w > max_content_w and content_w > 0:
                scale_down = max(0.72, max_content_w / content_w)
                font_size = max(44, int(round(font_size * scale_down)))
                font = ImageFont.truetype(str(active_font_path), font_size)
                space_w = int(round(d_m.textlength(" ", font=font)))
                emoji_px = int(round(font_size * 1.02))
                measured = []
                for kind, val in tokens:
                    if kind == "emoji":
                        bmp = _render_emoji_bitmap(val, emoji_px, emoji_font)
                        if bmp is not None:
                            measured.append({"kind": "emoji", "img": bmp, "w": bmp.width, "h": bmp.height})
                    else:
                        disp = val.upper()
                        measured.append({"kind": "word", "text": disp, "w": int(round(d_m.textlength(disp, font=font)))})
                content_w = sum(m["w"] for m in measured) + space_w * max(0, len(measured) - 1)

            pill_w = content_w + pad_x * 2
            pill_h = int(round(font_size * 1.18)) + pad_y * 2

            # Calcular Y objetivo sin tapar el objeto señalado ni solapar Hook/Subtítulos
            if eff_type == "arrow":
                target_cy = cy - 115 - (pill_h // 2)
            elif eff_type in {"box", "highlight"}:
                # Si el box está en la parte superior del HUD (y_pct <= 40%), poner la píldora debajo o al lado; si no, arriba
                if y_pct <= 40.0:
                    target_cy = cy + (bh // 2) + (pill_h // 2) + 18
                else:
                    target_cy = cy - (bh // 2) - (pill_h // 2) - 18
            else:
                # Callout tipo label (incluye los antiguos circle): ubicar arriba del objeto/cifra central
                target_cy = cy - (bh // 2) - (pill_h // 2) - 16

            # Clamping estricto en X (margen lateral >= 6%) e Y (sin invadir Hook ni Subtítulos)
            min_cx = margin_x + (pill_w // 2)
            max_cx = config.VIDEO_WIDTH - margin_x - (pill_w // 2)
            clamped_cx = max(min_cx, min(max_cx, cx))

            min_cy = config.CALLOUT_SAFE_Y_MIN + (pill_h // 2)
            max_cy = config.CALLOUT_SAFE_Y_MAX - (pill_h // 2)
            clamped_cy = max(min_cy, min(max_cy, target_cy))

            px0 = clamped_cx - (pill_w // 2)
            py0 = clamped_cy - (pill_h // 2)
            px1 = px0 + pill_w
            py1 = py0 + pill_h
            radius = min(26, pill_h // 2)

            # Sombra paralela de la píldora
            draw.rounded_rectangle(
                [px0 + 4, py0 + 10, px1 + 4, py1 + 10],
                radius=radius,
                fill=(0, 0, 0, 185),
            )
            # Píldora oscura de alto contraste con borde dorado/color del callout
            pill_border = border_rgba if color else _hex_to_rgba(config.COLOR_IMPACT, 255)
            draw.rounded_rectangle(
                [px0, py0, px1, py1],
                radius=radius,
                fill=(14, 14, 20, 232),
                outline=pill_border,
                width=5,
            )

            # Dibujar texto + emoji centrados dentro de la píldora
            tx = px0 + pad_x
            ty = py0 + pad_y - 2
            for item in measured:
                if item["kind"] == "word":
                    txt = item["text"]
                    draw.text(
                        (tx, ty + 4),
                        txt,
                        font=font,
                        fill=(0, 0, 0, 210),
                        stroke_width=6,
                        stroke_fill=(0, 0, 0, 210),
                    )
                    draw.text(
                        (tx, ty),
                        txt,
                        font=font,
                        fill=(255, 255, 255, 255),
                        stroke_width=6,
                        stroke_fill=(0, 0, 0, 255),
                    )
                    tx += item["w"] + space_w
                else:
                    bmp: Image.Image = item["img"]
                    ey = py0 + int(round((pill_h - bmp.height) / 2))
                    canvas.alpha_composite(bmp, (tx, ey))
                    tx += item["w"] + space_w

            drew_anything = True

            # Sticker de reacción opcional (ej. skull_panico.png) pegado al borde/esquina del label como sticker real
            if reaction is not None and getattr(reaction, "image_path", None):
                rpath = Path(str(reaction.image_path))
                if rpath.exists():
                    try:
                        with Image.open(rpath) as rim:
                            sticker = rim.convert("RGBA")
                            bbox = sticker.getbbox()
                            if bbox:
                                sticker = sticker.crop(bbox)
                            target_sz = int(getattr(reaction, "size_px", config.REACTION_STICKER_SIZE_PX))
                            sw, sh = sticker.size
                            sc = target_sz / max(sw, sh)
                            sticker = sticker.resize(
                                (max(1, int(round(sw * sc))), max(1, int(round(sh * sc)))),
                                Image.Resampling.LANCZOS,
                            )

                            rpos = str(getattr(reaction, "position", "right")).lower().strip()
                            # Inclinación sutil estilo sticker pegado según el lado
                            tilt_deg = 7 if "left" in rpos else -7
                            sticker = sticker.rotate(tilt_deg, resample=Image.Resampling.BICUBIC, expand=True)
                            sw, sh = sticker.size

                            # Pegado directamente al borde/esquina de la píldora sin tapar nunca las letras
                            if rpos == "left":
                                rx = px0 - sw + 22
                                ry = clamped_cy - (sh // 2)
                            elif rpos == "right":
                                rx = px1 - 22
                                ry = clamped_cy - (sh // 2)
                            elif rpos == "top_left":
                                rx = px0 - (sw * 3 // 4)
                                ry = py0 - sh + 26
                            elif rpos == "top_right":
                                rx = px1 - (sw // 4)
                                ry = py0 - sh + 26
                            elif rpos == "bottom_left":
                                rx = px0 - (sw * 3 // 4)
                                ry = py1 - 22
                            else:  # bottom_right
                                rx = px1 - (sw // 4)
                                ry = py1 - 22

                            # Clamping seguro dentro del lienzo (margen lateral y banda vertical segura)
                            rx = max(margin_x - 16, min(config.VIDEO_WIDTH - margin_x + 16 - sw, rx))
                            ry = max(config.CALLOUT_SAFE_Y_MIN - 25, min(config.CALLOUT_SAFE_Y_MAX + 25 - sh, ry))

                            # Sombra suave detrás del sticker para dar relieve sobre el label
                            alpha_ch = sticker.split()[3]
                            shadow = Image.new("RGBA", sticker.size, (0, 0, 0, 0))
                            shadow_fill = Image.new("RGBA", sticker.size, (0, 0, 0, 150))
                            shadow.paste(shadow_fill, (0, 0), mask=alpha_ch)
                            canvas.alpha_composite(shadow, (rx + 5, ry + 8))
                            canvas.alpha_composite(sticker, (rx, ry))
                    except Exception:
                        pass

    if not drew_anything:
        return None

    output_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(output_path, format="PNG")
    return output_path


def render_branding_png(
    output_path: Path,
    bottom_logo: Optional[object] = None,
    credits: Optional[object] = None,
    brand_watermark: bool = config.BRAND_WATERMARK_ENABLED,
) -> Optional[Path]:
    """Renderiza marca de agua del logo de la marca (circular) + logo inferior (`bottom_logo`) + créditos (`credits`)."""
    canvas = Image.new("RGBA", (config.VIDEO_WIDTH, config.VIDEO_HEIGHT), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)
    drew = False

    # 1. Marca de agua permanente del logo de la marca (badge circular en esquina superior derecha)
    if brand_watermark and config.BRAND_LOGO_PATH.exists():
        try:
            with Image.open(config.BRAND_LOGO_PATH) as wim:
                sz = config.BRAND_WATERMARK_SIZE_PX
                wm = wim.convert("RGBA").resize((sz, sz), Image.Resampling.LANCZOS)
                # Máscara circular suave
                mask = Image.new("L", (sz, sz), 0)
                mdraw = ImageDraw.Draw(mask)
                mdraw.ellipse([2, 2, sz - 3, sz - 3], fill=255)
                circ = Image.new("RGBA", (sz, sz), (0, 0, 0, 0))
                circ.paste(wm, (0, 0), mask=mask)
                # Borde sutil blanco
                cdraw = ImageDraw.Draw(circ)
                cdraw.ellipse([2, 2, sz - 3, sz - 3], outline=(255, 255, 255, 220), width=3)
                # Aplicar opacidad de marca de agua
                op = config.BRAND_WATERMARK_OPACITY
                a_ch = circ.split()[3].point(lambda p: int(round(p * op)))
                circ.putalpha(a_ch)
                wx = config.BRAND_WATERMARK_X_PX - (sz // 2)
                wy = config.BRAND_WATERMARK_Y_PX - (sz // 2)
                # Sombra sutil
                sh_im = Image.new("RGBA", (sz, sz), (0, 0, 0, 0))
                sh_fill = Image.new("RGBA", (sz, sz), (0, 0, 0, 120))
                sh_im.paste(sh_fill, (0, 0), mask=mask)
                canvas.alpha_composite(sh_im, (wx + 3, wy + 5))
                canvas.alpha_composite(circ, (wx, wy))
                drew = True
        except Exception:
            pass

    if bottom_logo is not None and getattr(bottom_logo, "image_path", None):
        lpath = Path(str(bottom_logo.image_path))
        if lpath.exists():
            try:
                with Image.open(lpath) as lim:
                    logo = lim.convert("RGBA")
                    bbox = logo.getbbox()
                    if bbox:
                        logo = logo.crop(bbox)
                    max_w = int(getattr(bottom_logo, "max_width_px", 360))
                    lw, lh = logo.size
                    if lw > 0:
                        sc = max_w / lw
                        logo = logo.resize(
                            (max(1, int(round(lw * sc))), max(1, int(round(lh * sc)))),
                            Image.Resampling.LANCZOS,
                        )
                    opacity = float(getattr(bottom_logo, "opacity", 1.0))
                    if opacity < 1.0:
                        a = logo.split()[3].point(lambda p: int(round(p * opacity)))
                        logo.putalpha(a)
                    lw, lh = logo.size
                    lx = int(getattr(bottom_logo, "x_px", 540)) - (lw // 2)
                    ly = int(getattr(bottom_logo, "y_px", 1620)) - (lh // 2)
                    # Sombra sutil debajo del logo
                    alpha_ch = logo.split()[3]
                    sh_im = Image.new("RGBA", logo.size, (0, 0, 0, 0))
                    sh_fill = Image.new("RGBA", logo.size, (0, 0, 0, 140))
                    sh_im.paste(sh_fill, (0, 0), mask=alpha_ch)
                    canvas.alpha_composite(sh_im, (lx + 3, ly + 6))
                    canvas.alpha_composite(logo, (lx, ly))
                    drew = True
            except Exception:
                pass

    if credits is not None and getattr(credits, "text", None):
        ctext = str(credits.text).strip()
        if ctext:
            fsize = max(16, int(getattr(credits, "font_size_px", 18)))
            cfont = ImageFont.truetype(str(config.FONTS_DIR / "Montserrat-Bold.ttf"), fsize)
            opacity = float(getattr(credits, "opacity", 0.75))
            alpha_val = max(25, min(255, int(round(opacity * 255))))
            col_rgba = _hex_to_rgba(str(getattr(credits, "color", "#FFFFFF")), alpha_val)
            stroke_rgba = (0, 0, 0, alpha_val)
            tw = int(round(draw.textlength(ctext, font=cfont)))
            cx = int(round((float(getattr(credits, "x_pct", 94.0)) / 100.0) * config.VIDEO_WIDTH))
            cy = int(round((float(getattr(credits, "y_pct", 76.0)) / 100.0) * config.VIDEO_HEIGHT))
            # Alinear a la derecha si x_pct > 70 para que nunca se salga del borde derecho
            if float(getattr(credits, "x_pct", 94.0)) > 70.0:
                tx = min(config.VIDEO_WIDTH - 28 - tw, cx - tw)
            else:
                tx = max(28, cx)
            ty = max(28, min(config.VIDEO_HEIGHT - fsize - 28, cy))
            draw.text((tx, ty), ctext, font=cfont, fill=col_rgba, stroke_width=3, stroke_fill=stroke_rgba)
            drew = True

    if not drew:
        return None

    output_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(output_path, format="PNG")
    return output_path
