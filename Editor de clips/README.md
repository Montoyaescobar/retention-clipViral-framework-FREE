# Editor de Clips (Python + Whisper + FFmpeg + Pillow)

Pipeline automatizado de edición vertical (`1080×1920`, `9:16`) para **Instagram Reels** y **TikTok**, conectado a los JSON técnicos de [`Generador Clips/output`](../Generador%20Clips/output).

## Características Clave
- **Marca de agua permanente del logo:** incluye automáticamente [`Logo de la marca.png`](../Generador%20Clips/src/logo/Logo%20de%20la%20marca.png) como badge circular semitransparente en la esquina superior derecha segura de todos los clips (más `bottom_logo` y `credits` cuando estén definidos en el JSON).
- **Fuentes configurables:** `Montserrat Black` por defecto o cualquier `.ttf` en `fonts/` (ej. `fonts/Bebas_Neue/BebasNeue-Regular.ttf` mediante `font_file` en el JSON).
- **Calibración visual de callouts (`--preview-callouts`):** extrae frames con cuadrícula porcentual (`0%–100%`) y el callout actual dibujado para ajustar coordenadas con precisión de píxel antes del render.
- **Hook superior (`overlay_text`):** `Montserrat Black` (`74 px`, ancho máx. `840 px`, `Y = 485 px`), trazo negro `8 px` + sombra paralela, **colores dinámicos según contexto** (`#00FF66` dinero, `#FFE600` impacto, `#FF3B30` peligro, `#00E5FF` gaming) y **emojis a color reales** desde `AppleColorEmoji.ttf`.
- **Subtítulos dinámicos suaves con flotado:** `Montserrat Black` (`84 px`, y `96 px` en bloques de 1–2 palabras), ancho máx. `820 px` (`Y = 1375 px`), palabra activa resaltada en amarillo `#FFE600` (o verde `#00FF66` en dinero/victoria) con **microanimación `100% → 112%`**. Español por defecto o traducción automática **EN → ES**.
- **Callouts + Zooms sincronizados:** soporta `box`, `circle`, `arrow`, `highlight` y `label`, aplicando `drawbox` antes del `zoom` para evitar desfases.
- **CTA final difuminado:** últimos `cta_duration` segundos (`3.0s`) difuminando todo el vídeo de fondo con el mensaje centrado encima (también con colores dinámicos y emojis a color).
- **Verificación automática `ffprobe`:** valida resolución `1080×1920` y duración en cada `.mp4` generado en `output/<proyecto>/(instagram|tiktok)/`.

## Uso rápido

```powershell
# Verificar entorno
.\.venv\Scripts\python.exe main.py --check

# Ver proyectos y JSONs detectados
.\.venv\Scripts\python.exe main.py --scan

# Generar previews con cuadrícula para calibrar callouts
.\.venv\Scripts\python.exe main.py --project "Whatever_You_Steal_in_GTA_6_You_Keep" --preview-callouts

# Renderizar proyecto completo
.\.venv\Scripts\python.exe main.py --project "Whatever_You_Steal_in_GTA_6_You_Keep"
```
