# Fábrica de Reels y Shorts Narrados Por Locutor Con Tecnicas De Ganchos Para Retencion de Views (Orquestación de 6 Agentes + Remotion)

Pipeline modular e independiente de plataforma para investigar tendencias en YouTube, escribir guiones de alta retención con la estructura de **8 piezas (montaña rusa de curiosidad)**, recortar gameplay vertical (`1080×1920`, `1:1` centrado), generar locución en español (**Kokoro-82M local** o **Gemini TTS**), diseñar edición audiovisual sincronizada y renderizar el video final en **Remotion** con subtítulos palabra por palabra alineados con **Whisper**.

> Compatible con **Antigravity, Cursor, Claude Code, Codex, Windsurf** o combinando **Gemini Web + PowerShell**.

---

## Arquitectura del Pipeline (`00 → 05`)

```text
[00 Investigador] ──► [01 Guionista 8 Piezas] ──► [02 Extractor (yt-dlp + FFmpeg)]
                                                            │
[05 Editor Final (Whisper + Remotion)] ◄── [04 Pre-editor Social] ◄── [03 Locutor TTS]
```

| Paso | Agente / Motor | Archivo de Prompt | Qué hace |
| :---: | :--- | :--- | :--- |
| **00** | **Investigador / Scout** | [`prompts/00_INVESTIGADOR.md`](./prompts/00_INVESTIGADOR.md) | Busca ideas virales y links reales de YouTube aptos para narrativa con recompensa disfrutable. |
| **01** | **Guionista (8 Piezas)** | [`prompts/01_GUIONISTA.md`](./prompts/01_GUIONISTA.md) | Propone motor de curiosidad, 3 arquetipos de gancho, tabla de guion con 2 bucles abiertos y JSON de escenas. |
| **02** | **Extractor** | [`prompts/02_EXTRACTOR.md`](./prompts/02_EXTRACTOR.md) | Ejecuta `Generador Clips/main.py`: descarga tramos exactos, recorta a `1080×1920` (`square`), crea `proxies/` y `metadata.json`. |
| **03** | **Locutor TTS** | [`prompts/03_LOCUTOR.md`](./prompts/03_LOCUTOR.md) | Ejecuta `Generador Clips/locutor.py`: genera voces `.wav` por escena + `locucion_completa.wav` + `locucion.json`. |
| **04** | **Pre-editor Social** | [`prompts/04_PRE_EDITOR_SOCIAL.md`](./prompts/04_PRE_EDITOR_SOCIAL.md) | Lee guion, `locucion.json`, `metadata.json` y `proxies/` para elegir música, SFX, callouts, lupas PiP y copies de redes. |
| **05** | **Editor Final** | [`prompts/05_EDITOR_FINAL.md`](./prompts/05_EDITOR_FINAL.md) | Calibra callouts/lupas (`--preview-callouts`), transcribe con `faster-whisper` y renderiza el `.mp4` final con Remotion. |

---

## Estructura del Repositorio

```text
Fabrica_Clips_Definitiva/
├── 00_LEEME_PRIMERO.md              # Manual completo de arranque, personalización y flujo diario
├── 01_INSTALACION/
│   ├── LEEME_INSTALACION.md         # Programas necesarios, comandos PowerShell y guía paso a paso
│   └── PROMPT_INSTALADOR_IA.txt     # Prompt listo para copiar y pegar en cualquier agente IA
├── prompts/                         # Los 6 prompts maestros numerados (00 a 05)
├── Generador Clips/
│   ├── main.py                      # Extractor CLI (yt-dlp + FFmpeg)
│   ├── locutor.py                   # Locutor CLI (Kokoro-82M / Gemini TTS)
│   ├── remotion-editor/             # Composición React/Remotion (ClipComposition.tsx)
│   ├── models/kokoro/LEEME.txt      # Guía para descargar Kokoro u optar por Gemini TTS
│   └── src/
│       ├── logo/LEEME.txt           # Donde subir tu Logo de la marca.jpg/.png
│       ├── reactions/               # Stickers PNG de reacción + LEEME.txt
│       ├── musica/                  # Pistas de fondo + fichas .json + LEEME.txt
│       └── Efectos de sonido/       # SFX por categoría + catalogo_sfx.json + LEEME.txt
└── Editor de clips/
    ├── main.py                      # Pipeline Whisper + Pillow + Remotion
    ├── config.py                    # Resolución automática de logo, fuentes y zonas seguras
    └── fonts/                       # Montserrat Black & Bebas Neue + LEEME.txt
```

---

## Instalación Rápida

Para ejecutar esta orquestación necesitas **Python 3.12**, **Node.js LTS** y **FFmpeg**.

### Opción 1 (Recomendada): Que tu agente de IA instale todo por ti
Abre esta carpeta en tu entorno agéntico favorito (**Antigravity, Cursor, Claude Code, Codex o Windsurf**) y pégale el contenido de [`01_INSTALACION/PROMPT_INSTALADOR_IA.txt`](./01_INSTALACION/PROMPT_INSTALADOR_IA.txt):

```text
Lee completo `01_INSTALACION/LEEME_INSTALACION.md` y `00_LEEME_PRIMERO.md`. Quiero dejar instalada y funcionando toda esta orquestación en mi computadora paso a paso:

1. Verifica si ya tengo instalados Python 3.12, Node.js LTS y FFmpeg (`--version`). Si falta alguno en Windows, instálalo con `winget`.
2. Detecta la ruta real donde tengo abierta esta carpeta `Fabrica_Clips_Definitiva` y reemplaza todas las referencias de ejemplo `C:\Users\TU_NOMBRE_DE_USUARIO\Desktop\Fabrica_Clips_Definitiva` (incluyendo formato con doble barra `\\` en los `.json`) por mi ruta real actual.
3. Dentro de `Generador Clips`, si no existe `.env`, créalo copiando `.env.example`.
4. Crea los entornos limpios sin tocar nada fuera del proyecto:
   - En `Generador Clips`: `python -m venv .venv` e instala `requirements.txt`.
   - En `Generador Clips\remotion-editor`: ejecuta `npm.cmd install`.
   - En `Editor de clips`: `python -m venv .venv` e instala `requirements.txt`.
5. Pregúntame qué motor de voz prefiero antes de descargar modelos pesados:
   - Opción A: Gemini TTS (en la nube, 0 MB de descarga; indícame dónde pegar mi `GEMINI_API_KEY` en `Generador Clips\.env` y ajusta `prompts/03_LOCUTOR.md` si lo quiero por defecto).
   - Opción B: Kokoro-82M local (gratis y sin límites; descarga `kokoro-v1.0.onnx` y `voices-v1.0.bin` del release `model-files-v1.0` de `thewh1teagle/kokoro-onnx` dentro de `Generador Clips\models\kokoro\`).
6. Al finalizar, ejecuta `main.py --check` y `locutor.py --check` dentro de `Generador Clips`, y recuérdame qué archivos de mi marca debo personalizar (logo en `src/logo/`, stickers en `src/reactions/` y mi despedida en `prompts/01_GUIONISTA.md`).
```

### Opción 2 (Manual en PowerShell)

```powershell
# 1. Programas base (reinicia la terminal después de instalar)
winget install Python.Python.3.12
winget install OpenJS.NodeJS.LTS
winget install Gyan.FFmpeg

# 2. Entorno de Generador Clips + Remotion
cd "Generador Clips"
Copy-Item .env.example .env
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
cd remotion-editor
npm.cmd install
cd ..\..

# 3. Entorno de Editor de clips
cd "Editor de clips"
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
```

Consulta [`01_INSTALACION/LEEME_INSTALACION.md`](./01_INSTALACION/LEEME_INSTALACION.md) para más detalles.

---

## Motor de Voz: Kokoro-82M vs Gemini TTS

Este repositorio no incluye los pesos binarios (~354 MB) de Kokoro para mantenerse liviano. Elige una opción:

- **Opción A — Gemini TTS (en la nube, 0 MB extra):** agrega tu `GEMINI_API_KEY` en `Generador Clips/.env` y corre `locutor.py` con `--engine gemini`.
- **Opción B — Kokoro-82M local (100 % gratis y sin límites):** descarga `kokoro-v1.0.onnx` y `voices-v1.0.bin` desde [thewh1teagle/kokoro-onnx Releases](https://github.com/thewh1teagle/kokoro-onnx/releases) (`model-files-v1.0`) dentro de `Generador Clips/models/kokoro/`.

---

## Personalización de Marca (Antes de Publicar)

Cada carpeta de recursos incluye su propio archivo `LEEME.txt` indicando exactamente qué colocar y qué archivo actualizar si cambias nombres:

| Recurso | Ubicación | Qué debes hacer |
| :--- | :--- | :--- |
| **Logo de marca** | [`Generador Clips/src/logo/LEEME.txt`](./Generador%20Clips/src/logo/LEEME.txt) | Sube tu logo llamado `Logo de la marca.jpg` *(o `.png`/`.jpeg`/`.webp`)*. |
| **Despedida y nicho** | [`prompts/01_GUIONISTA.md`](./prompts/01_GUIONISTA.md) | Personaliza `[TU_DESPEDIDA_PERSONALIZADA]` en Fase 5 (y adapta nicho/ejemplos si no haces gaming). |
| **Stickers de reacción** | [`Generador Clips/src/reactions/LEEME.txt`](./Generador%20Clips/src/reactions/LEEME.txt) | Reemplaza los `skull_*.png` de ejemplo por los stickers propios de tu marca. |
| **Música y SFX** | [`src/musica/LEEME.txt`](./Generador%20Clips/src/musica/LEEME.txt) · [`src/Efectos de sonido/LEEME.txt`](./Generador%20Clips/src/Efectos%20de%20sonido/LEEME.txt) | Reemplaza o verifica licencias según tu canal y actualiza las fichas `.json` si cambias pistas. |
| **Tipografías** | [`Editor de clips/fonts/LEEME.txt`](./Editor%20de%20clips/fonts/LEEME.txt) | Usa `Montserrat Black` / `Bebas Neue` o sustitúyelas ajustando `Editor de clips/config.py`. |

---

## Flujo de Trabajo Diario

1. **Investigador (`prompts/00_INVESTIGADOR.md`):** elige tema y link verificado de YouTube.
2. **Guionista (`prompts/01_GUIONISTA.md`):** aprueba uno de los 3 ganchos y guarda el JSON en `Generador Clips/plans/<nombre>.json`.
3. **Extractor (`prompts/02_EXTRACTOR.md`):**
   ```powershell
   .\.venv\Scripts\python.exe main.py --from-plan "plans\<nombre>.json" --platforms instagram --layout square
   ```
4. **Locutor (`prompts/03_LOCUTOR.md`):**
   ```powershell
   .\.venv\Scripts\python.exe locutor.py --plan "plans\<nombre>.json" --output-dir "output\<video>"
   ```
5. **Pre-editor Social (`prompts/04_PRE_EDITOR_SOCIAL.md`):** genera `edicion/historia_instagram_edicion.json` y `publicaciones/`.
6. **Editor Final (`prompts/05_EDITOR_FINAL.md`):** desde `Editor de clips/`, calibra con `--preview-callouts` si hay callouts/lupas y luego renderiza con `.\.venv\Scripts\python.exe main.py --project "<video>"`.

---

## Notas para Subir a GitHub

- El archivo `.gitignore` incluido excluye automáticamente `.env`, `.venv/`, `node_modules/`, `output/`, `plans/*.json`, `cache/`, `previews/`, modelos `.onnx`/`.bin` y videos `.mp4`.
- **Importante sobre música/SFX:** antes de hacer público el repositorio, verifica si prefieres incluir o excluir tus `.mp3`/`.wav` personales de `Generador Clips/src/musica/` y `src/Efectos de sonido/` según sus licencias.
