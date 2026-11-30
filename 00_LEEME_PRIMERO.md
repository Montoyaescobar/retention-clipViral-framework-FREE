# 00 — LÉEME PRIMERO: Fábrica Portable de Reels y Shorts (6 Agentes + Remotion)

Esta carpeta contiene toda la orquestación completa de creación de clips verticales (`1080×1920`, `9:16`), **independiente de cualquier entorno de IA específico**: puedes operarla desde **Antigravity, Cursor, Claude Code, Codex, Windsurf o combinando Gemini Web + terminal**.

---

## Estructura de esta carpeta

```text
Fabrica_Clips_Definitiva/
├── README.md                    <-- Portada principal lista para GitHub
├── 00_LEEME_PRIMERO.md          <-- Estás aquí (manual completo de arranque y flujo)
├── 01_INSTALACION/              <-- Programas requeridos, comandos PowerShell y prompt para IA
│   ├── LEEME_INSTALACION.md
│   └── PROMPT_INSTALADOR_IA.txt
├── prompts/                     <-- LOS 6 PROMPTS NUMERADOS DEL 00 AL 05 (para cualquier IA)
│   ├── 00_INVESTIGADOR.md
│   ├── 01_GUIONISTA.md
│   ├── 02_EXTRACTOR.md
│   ├── 03_LOCUTOR.md
│   ├── 04_PRE_EDITOR_SOCIAL.md
│   └── 05_EDITOR_FINAL.md
├── Generador Clips/             <-- Extractor (yt-dlp + FFmpeg), Locutor (Kokoro / Gemini TTS),
│   │                                recursos (logo, reacciones, música, SFX) y motor Remotion
└── Editor de clips/             <-- Whisper + calibración visual + renderizador final Remotion
```

---

## Paso 1 — Requisitos del sistema e instalación automática con IA

Para ejecutar toda esta orquestación necesitas **Python 3.12**, **Node.js LTS** y **FFmpeg**.  
Tienes toda la guía (comandos manuales `winget` + instalación guiada por IA) dentro de **`01_INSTALACION/LEEME_INSTALACION.md`**.

---

## Paso 2 — Adaptar rutas e instalar entornos (`.venv` y `node_modules`)

Todas las rutas de ejemplo en los prompts y fichas JSON usan el marcador:
`C:\\Users\\TU_NOMBRE_DE_USUARIO\\Desktop\\Fabrica_Clips_Definitiva\\...`

### Opción rápida (con tu asistente de IA favorito)
Abre esta carpeta en Antigravity, Cursor, Claude Code, Codex o Windsurf, copia todo el texto de **`01_INSTALACION/PROMPT_INSTALADOR_IA.txt`** y pégaselo en el chat. La IA instalará programas faltantes, ajustará tus rutas reales y creará los entornos por ti.

### Opción manual (en PowerShell)
Si prefieres instalarlo tú mismo paso a paso:

1. **Configurar `.env` en `Generador Clips`:**
   ```powershell
   cd "Generador Clips"
   Copy-Item .env.example .env
   ```
   Abre `.env` y pega tu clave en `GEMINI_API_KEY=` *(obligatoria si usas Gemini TTS o análisis directo por API; opcional si usas Gemini Web + Kokoro local)*.

2. **Instalar entorno Python de `Generador Clips`:**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\pip install -r requirements.txt
   ```

3. **Instalar dependencias Node.js de Remotion:**
   ```powershell
   cd remotion-editor
   npm.cmd install
   cd ..
   ```

4. **Instalar entorno Python de `Editor de clips`:**
   ```powershell
   cd "..\Editor de clips"
   python -m venv .venv
   .\.venv\Scripts\pip install -r requirements.txt
   ```

*(Nota: `.venv` son entornos virtuales privados de Python y `node_modules` son librerías de Node; nunca se copian entre computadoras, siempre se crean con estos comandos).*

---

## Paso 3 — Elegir tu motor de voz (`Kokoro-82M` vs `Gemini TTS`)

Antes de correr el **Locutor (`locutor.py`)**, decide cuál de los dos motores usarás (detalles completos en `Generador Clips/models/kokoro/LEEME.txt`):

- **Opción A — Gemini TTS (0 MB de descarga, en la nube):**
  1. No descargues ningún modelo en `models/kokoro/`.
  2. Asegúrate de tener `GEMINI_API_KEY` configurada en `Generador Clips\.env`.
  3. Ejecuta el Locutor agregando `--engine gemini` *(y si quieres cambiar el flujo por defecto, indícalo en `prompts/03_LOCUTOR.md`)*.

- **Opción B — Kokoro-82M local (100 % gratis y sin límites de cuota):**
  1. Descarga `kokoro-v1.0.onnx` (~326 MB) y `voices-v1.0.bin` (~28 MB) desde:
     `https://github.com/thewh1teagle/kokoro-onnx/releases` *(release `model-files-v1.0`)*.
  2. Colócalos dentro de `Generador Clips/models/kokoro/`.
  3. Valida todo con:
     ```powershell
     cd "Generador Clips"
     .\.venv\Scripts\python.exe main.py --check
     .\.venv\Scripts\python.exe locutor.py --check
     ```

---

## Paso 4 — Personalización obligatoria de tu marca (antes del primer video)

Lee el archivo `LEEME.txt` que está dentro de cada carpeta de recursos para dejar el sistema con tu propia identidad:

1. **Tu logo (`Generador Clips/src/logo/LEEME.txt`):**
   - Sube aquí tu logo llamado exactamente `Logo de la marca.jpg` *(o `.png` / `.jpeg` / `.webp`)*.
   - Se usa como marca de agua circular y en el cierre visual CTA.
2. **Tu frase de cierre y nicho (`prompts/01_GUIONISTA.md` y `Generador Clips/PROMPT_GUIONISTA.md`):**
   - Busca `[TU_DESPEDIDA_PERSONALIZADA]` en la **FASE 5** y escribe la despedida fija o fórmula variable de tu marca (y si tu canal no es de GTA/gaming, adapta los 3 ejemplos Golden y `prompts/00_INVESTIGADOR.md` a tu nicho).
3. **Stickers de reacción (`Generador Clips/src/reactions/LEEME.txt`):**
   - Incluye los stickers de ejemplo (`skull_*.png`) listos para probar, **pero cámbialos por stickers propios de tu marca**.
4. **Música y SFX (`Generador Clips/src/musica/LEEME.txt` y `src/Efectos de sonido/LEEME.txt`):**
   - Incluye pistas y efectos de ejemplo con sus fichas `.json` listas. Revísalos o reemplázalos por los tuyos actualizando sus `.json` si agregas nuevos archivos.
5. **Tipografías (`Editor de clips/fonts/LEEME.txt`):**
   - Trae `Montserrat` y `Bebas Neue` listas para usar.

---

## Paso 5 — Flujo diario para crear un video (Pasos `00` → `05`)

Usa los archivos de la carpeta `prompts/` en estricto orden dentro de tu herramienta de IA o terminal:

| Orden | Agente | Prompt a usar | Entrada → Salida |
| :---: | :--- | :--- | :--- |
| **0** | **Investigador** | `prompts/00_INVESTIGADOR.md` | Pides ideas de tu nicho → te entrega **links verificados de YouTube + ángulo**. |
| **1** | **Guionista** | `prompts/01_GUIONISTA.md` | Le pasas el link → eliges 1 de los 3 ganchos → te da el **JSON del plan** (guárdalo en `Generador Clips/plans/<nombre>.json`). |
| **2** | **Extractor** | `prompts/02_EXTRACTOR.md` | Ejecuta `main.py --from-plan plans/<nombre>.json --platforms instagram --layout square` → crea `instagram/`, `proxies/` y `metadata.json`. |
| **3** | **Locutor** | `prompts/03_LOCUTOR.md` | Ejecuta `locutor.py` sobre el plan (con Kokoro o `--engine gemini`) → crea los `.wav` y `locucion/locucion.json`. |
| **4** | **Pre-editor Social** | `prompts/04_PRE_EDITOR_SOCIAL.md` | Lee guion + `locucion.json` + `metadata.json` + `proxies/` → crea `edicion/historia_instagram_edicion.json` y `publicaciones/`. |
| **5** | **Editor Final** | `prompts/05_EDITOR_FINAL.md` | En `Editor de clips`, calibra con `--preview-callouts` si hay callouts/lupas y luego ejecuta `main.py --project "<nombre>"` → entrega el `.mp4` final en `Editor de clips/output/<nombre>/instagram/`. |
