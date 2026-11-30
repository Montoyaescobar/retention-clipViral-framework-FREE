---
name: clip-generator
description: >-
  Extrae y recorta escenas verticales base (1080x1920) para Instagram Reels y TikTok a partir
  de un plan JSON generado por el Guionista (PROMPT_GUIONISTA.md) o desde una URL directa usando
  yt-dlp + FFmpeg, generando archivos HD, proxies ligeros y metadata.json.
  Actívala siempre que el usuario pegue un JSON de guion/escenas o envíe un link pidiendo extraer cortes.
---

# Extractor de Clips de Gameplay (`main.py` — FFmpeg + yt-dlp)

Usa esta skill cuando el usuario:
- **Modo principal (Sin API Key):** Pegue un JSON (o envíe un archivo `.json`) generado por su **Guionista (`Gemini 4 Argon` con `PROMPT_GUIONISTA.md`)** con las escenas y el link del gameplay.
- **Modo directo (Opcional con API Key):** Envíe solo una URL y pida analizar + cortar directamente con la API de Gemini.

## Flujo principal (cuando el usuario pega un JSON de guion/escenas)

1. **Guarda el JSON** exactamente como llegó en `plans/<nombre_corto>.json` usando `write_file` (sin alterar sus textos ni timestamps; si el usuario dio la URL fuera del JSON, pásala con `--url`).
2. **Ejecuta únicamente el Extractor (`main.py`)** (requiere `BypassSandbox: true` porque `yt-dlp` descarga únicamente los segundos exactos de cada escena desde internet):
   ```powershell
   .\.venv\Scripts\python.exe main.py `
     --from-plan "plans/<nombre_corto>.json" `
     --platforms instagram `
     --layout square
   ```
   *(Genera los `.mp4` `1080x1920` con gameplay `1:1` centrado en `output/<video>/instagram/`, sus proxies ligeros en `output/<video>/proxies/`, `metadata.json` con `channel_name` automático y `copy_redes.txt`. Si el JSON no incluía `"source"`, agrega `--url "<URL_DEL_GAMEPLAY>"`).*

## Flujo alternativo (solo URL + API Key en `.env`)
```powershell
.\.venv\Scripts\python.exe main.py `
  --url "<URL_DEL_GAMEPLAY>" `
  --prompt "<MOMENTOS_QUE_PIDIO_EL_USUARIO>" `
  --platforms instagram `
  --layout square
```

## Opciones útiles según lo que pida el usuario
- `--layout square` *(por defecto)*: Gameplay `1:1` (`1080x1080`) centrado en lienzo `1080x1920` + fondo difuminado arriba y abajo (`420 px` por banda).
- `--layout blur`: Gameplay 16:9 completo centrado (conserva HUD, minimapa y estrellas) + fondo difuminado 9:16.
- `--layout crop`: Zoom vertical 9:16 a pantalla completa.
- `--platforms instagram` o `--platforms tiktok`: Si solo pidió una red social.
- `--min-score 6` *(por defecto `7`)*: Ajusta el umbral para incluir más o menos clips del JSON.
- `--pad-before 2 --pad-after 2`: Margen de segundos antes y después de cada tramo.

## Límites estrictos del Extractor
- **Tu única función es ejecutar `main.py`** para producir los cortes base (`instagram/`), `proxies/`, `metadata.json` y `copy_redes.txt`.
- **PROHIBIDO modificar el guion, reescribir `narration` o alterar timestamps del JSON del Guionista.**
- **PROHIBIDO ejecutar `locutor.py`** (de eso se encarga exclusivamente el agente Locutor en el paso siguiente).
- **PROHIBIDO generar JSONs de `edicion/` o `publicaciones/`**, elegir música/SFX o definir `callouts` / reacciones `skull_*.png`.

## Al terminar
Muestra al usuario:
1. Un resumen de las escenas cortadas (tramo, duración, score) y el canal detectado (`channel_name`).
2. Enlaces clicables a `plans/<nombre_corto>.json`, `output/<video>/instagram/`, `output/<video>/proxies/`, `output/<video>/metadata.json` y `output/<video>/copy_redes.txt` para pasar al agente **Locutor (`PROMPT_LOCUTOR.md`)**.
