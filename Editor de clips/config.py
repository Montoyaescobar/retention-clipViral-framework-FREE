from pathlib import Path

# Directorios principales
BASE_DIR = Path(__file__).resolve().parent
GENERATOR_BASE_DIR = BASE_DIR.parent / "Generador Clips"
GENERATOR_OUTPUT_DIR = GENERATOR_BASE_DIR / "output"
NODE_EXE = Path(r"C:\Program Files\nodejs\node.exe")
REMOTION_DIR = GENERATOR_BASE_DIR / "remotion-editor"
REMOTION_RENDER_SCRIPT = REMOTION_DIR / "render-clip.mjs"
DEFAULT_RENDER_ENGINE = "remotion"  # "remotion" (por defecto) o "ffmpeg" (respaldo)
FONTS_DIR = BASE_DIR / "fonts" / "montserrat"
HOOK_FONT_FILE = FONTS_DIR / "Montserrat-Black.ttf"
BEBAS_FONT_DIR = BASE_DIR / "fonts" / "Bebas_Neue"
BEBAS_FONT_FILE = BEBAS_FONT_DIR / "BebasNeue-Regular.ttf"
EMOJI_FONT_PATH = GENERATOR_BASE_DIR / "src" / "Emoji" / "AppleColorEmoji.ttf"
def _resolve_brand_logo() -> Path:
    logo_dir = GENERATOR_BASE_DIR / "src" / "logo"
    for ext in (".jpg", ".png", ".jpeg", ".webp"):
        candidate = logo_dir / f"Logo de la marca{ext}"
        if candidate.exists():
            return candidate
    return logo_dir / "Logo de la marca.jpg"


BRAND_LOGO_PATH = _resolve_brand_logo()
BRAND_WATERMARK_ENABLED = True
BRAND_WATERMARK_SIZE_PX = 132
BRAND_WATERMARK_X_PX = 965
BRAND_WATERMARK_Y_PX = 175
BRAND_WATERMARK_OPACITY = 0.78
OUTPUT_DIR = BASE_DIR / "output"
CACHE_DIR = BASE_DIR / "cache"
PREVIEWS_DIR = BASE_DIR / "previews"

# Asegurar carpetas de trabajo
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
CACHE_DIR.mkdir(parents=True, exist_ok=True)
PREVIEWS_DIR.mkdir(parents=True, exist_ok=True)

# Configuración por defecto de Whisper y traducción
DEFAULT_WHISPER_MODEL = "small"
DEFAULT_SOURCE_LANG = "es"   # Por defecto español; usar "en" para gameplays en inglés
DEFAULT_TARGET_LANG = "es"

# Dimensiones del lienzo 9:16 (video central 16:9 = 1080x608 en y=656..1264; zonas blur = 656px c/u)
VIDEO_WIDTH = 1080
VIDEO_HEIGHT = 1920

DEFAULT_FONT_NAME = "Montserrat Black"
DEFAULT_PRIMARY_COLOR = "#FFFFFF"
DEFAULT_HIGHLIGHT_COLOR = "#FFE600"
DEFAULT_OUTLINE_COLOR = "#000000"

# Paleta dinámica según contexto
COLOR_MONEY = "#00FF66"    # Dinero, premios, retos económicos, victorias
COLOR_IMPACT = "#FFE600"   # Impacto general, humor, curiosidad, revelaciones
COLOR_DANGER = "#FF3B30"   # Peligro, tensión, errores graves, urgencia
COLOR_GAMING = "#00E5FF"   # Gaming, tecnología, datos sorprendentes

# Hook / overlay_text (zona superior difuminada: Y entre 360 y 580 px, ancho max 820-880 px, fuente 70-82 px)
HOOK_FONT_SIZE = 74
HOOK_LONG_FONT_SIZE = 64       # Auto-ajuste suave si el hook supera las 3 líneas para no rozar el vídeo central
HOOK_MAX_WIDTH = 870
HOOK_Y_POS = 445
HOOK_STROKE_WIDTH = 8

# Callouts comerciales en Pillow (PNG 100% idéntico entre --preview-callouts y render final)
CALLOUT_FONT_SIZE = 58         # ~1.8x-2.0x respecto al antiguo 44px ASS, legible en móvil sin competir con el Hook
CALLOUT_SAFE_MARGIN_X_PCT = 0.06   # Mínimo 6% de margen lateral por lado (65 px)
CALLOUT_SAFE_Y_MIN = 670           # Debajo del borde del Hook (656 px)
CALLOUT_SAFE_Y_MAX = 1235          # Encima de la zona de subtítulos inferiores (1310 px)
DISABLE_CIRCLE_CALLOUT = True      # Círculos/óvalos desactivados por defecto
REACTION_STICKER_SIZE_PX = 265     # Tamaño sticker grande y pegado al label comercial

# Subtítulos dinámicos (zona inferior difuminada: Y entre 1310 y 1440 px, ancho max 800-850 px, fuente 78-92 px / hasta 100 px)
SUBTITLE_FONT_SIZE = 84
SUBTITLE_SHORT_FONT_SIZE = 96  # Para bloques de 1 a 2 palabras
SUBTITLE_MARGIN_X = 130        # > 120 px por lado => ancho máximo 820 px
SUBTITLE_Y_POS = 1375
SUBTITLE_FLOAT_PX = 10         # Desplazamiento vertical suave (efecto flotado)
SUBTITLE_FADE_MS = 110         # Fundido suave de entrada/salida en ms
WORDS_PER_CHUNK = 3            # Bloques cortos de 2 a 4 palabras

# CTA final (últimos segundos con fondo difuminado completo)
DEFAULT_CTA_DURATION = 3.0
CTA_FONT_SIZE = 70
CTA_MAX_WIDTH = 840
CTA_FADE_IN_SEC = 0.35
CTA_BLUR_RADIUS = 22
