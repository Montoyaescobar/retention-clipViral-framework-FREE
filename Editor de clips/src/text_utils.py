import re
import textwrap
from typing import Union

# Patrón completo para eliminar emojis y selectores de variación (Montserrat no tiene glifos de emoji)
_EMOJI_PATTERN = re.compile(
    "["
    "\U0001F1E0-\U0001F1FF"  # banderas
    "\U0001F300-\U0001F5FF"  # símbolos y pictogramas
    "\U0001F600-\U0001F64F"  # emoticonos
    "\U0001F680-\U0001F6FF"  # transporte y mapas
    "\U0001F700-\U0001F77F"
    "\U0001F780-\U0001F7FF"
    "\U0001F800-\U0001F8FF"
    "\U0001F900-\U0001F9FF"  # símbolos suplementarios
    "\U0001FA00-\U0001FA6F"
    "\U0001FA70-\U0001FAFF"
    "\U00002702-\U000027B0"
    "\U000024C2-\U0001F251"
    "\U00002600-\U000026FF"
    "\U0000200D"             # ZWJ
    "\U0000FE0E-\U0000FE0F"  # variation selectors
    "]+",
    flags=re.UNICODE,
)


def strip_emojis(text: str) -> str:
    """Elimina emojis y espacios redundantes para renderizar limpio con Montserrat."""
    if not text:
        return ""
    cleaned = _EMOJI_PATTERN.sub("", text)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def escape_ass_text(text: str) -> str:
    """Escapa caracteres reservados de etiquetas ASS."""
    return (
        text.replace("\\", r"\\")
        .replace("{", r"\{")
        .replace("}", r"\}")
    )


def wrap_ass_text(text: str, max_chars: int = 24, max_lines: int = 3) -> str:
    """Divide texto largo en líneas balanceadas separadas por \\N para ASS."""
    cleaned = strip_emojis(text)
    if not cleaned:
        return ""
    lines = textwrap.wrap(cleaned, width=max_chars, break_long_words=False)
    if len(lines) > max_lines:
        lines = lines[: max_lines - 1] + [" ".join(lines[max_lines - 1 :])]
    return r"\N".join(escape_ass_text(line) for line in lines)


def hex_to_ass_color(hex_color: str, alpha: int = 0) -> str:
    """Convierte '#RRGGBB' al formato ASS '&HAABBGGRR&' (alpha 00=opaco, FF=transparente)."""
    color = hex_color.strip().lstrip("#")
    if len(color) != 6:
        raise ValueError(f"Color hexadecimal inválido: {hex_color}")
    r = color[0:2].upper()
    g = color[2:4].upper()
    b = color[4:6].upper()
    a = f"{max(0, min(255, alpha)):02X}"
    return f"&H{a}{b}{g}{r}&"


def format_ass_time(seconds: float) -> str:
    """Convierte segundos a formato de tiempo ASS 'H:MM:SS.cs'."""
    seconds = max(0.0, float(seconds))
    total_cs = int(round(seconds * 100))
    cs = total_cs % 100
    total_sec = total_cs // 100
    s = total_sec % 60
    total_min = total_sec // 60
    m = total_min % 60
    h = total_min // 60
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def parse_timestamp(value: Union[int, float, str]) -> float:
    """Acepta segundos (float/int) o 'MM:SS' / 'HH:MM:SS' y devuelve float en segundos."""
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip()
    if ":" not in text:
        return float(text)
    parts = [float(p) for p in text.split(":")]
    if len(parts) == 2:
        return parts[0] * 60.0 + parts[1]
    if len(parts) == 3:
        return parts[0] * 3600.0 + parts[1] * 60.0 + parts[2]
    raise ValueError(f"Timestamp inválido: {value}")
