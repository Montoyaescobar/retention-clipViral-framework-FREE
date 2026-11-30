# Guía de Instalación de Programas y Entornos

Para ejecutar toda esta orquestación en tu computadora necesitas estos **3 programas base**:
- **Python 3.12** *(motor de extracción, locución y orquestación)*
- **Node.js LTS** *(v20 o v22, motor de renderizado Remotion)*
- **FFmpeg** *(procesamiento de video y audio)*

Si deseas instalarlos manualmente, más abajo tienes los comandos exactos para pegar en PowerShell. **Pero no necesitas hacerlo tú mismo**: si usas cualquier programa agéntico (Antigravity, Cursor, Claude Code, Codex o Windsurf), abre esta carpeta y pégale el mensaje de la **Opción 1**.

---

## Opción 1 (Recomendada): Deja que tu IA instale todo por ti

Abre la carpeta `Fabrica_Clips_Definitiva` en tu herramienta agéntica y pégale exactamente este mensaje *(también lo tienes limpio en [PROMPT_INSTALADOR_IA.txt](./PROMPT_INSTALADOR_IA.txt))*:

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

---

## Opción 2 (Manual): Comandos exactos para pegar en PowerShell (Windows)

### 1. Instalar los 3 programas base en tu PC
Abre **PowerShell** y ejecuta uno por uno *(luego cierra y vuelve a abrir PowerShell para que reconozca el `PATH`)*:

```powershell
winget install Python.Python.3.12
winget install OpenJS.NodeJS.LTS
winget install Gyan.FFmpeg
```

Verifica que respondan:
```powershell
python --version
node --version
ffmpeg -version
```

### 2. Preparar `.env`, `.venv` y `node_modules` del proyecto
Sitúate dentro de la carpeta raíz `Fabrica_Clips_Definitiva` y ejecuta:

```powershell
# 1) Configurar .env e instalar Python de Generador Clips
cd "Generador Clips"
Copy-Item .env.example .env
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt

# 2) Instalar dependencias Node de Remotion
cd remotion-editor
npm.cmd install
cd ..

# 3) Instalar entorno Python de Editor de clips
cd "..\Editor de clips"
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
```

### 3. Elegir tu motor de voz (Gemini TTS vs Kokoro-82M)
- **Si eliges Gemini TTS (en la nube, 0 MB extra):**
  Abre `Generador Clips\.env`, pega tu clave en `GEMINI_API_KEY=` y cuando ejecutes el Locutor añade `--engine gemini`.
- **Si eliges Kokoro-82M local (gratis y sin límites):**
  Descarga `kokoro-v1.0.onnx` (~326 MB) y `voices-v1.0.bin` (~28 MB) desde:
  `https://github.com/thewh1teagle/kokoro-onnx/releases` *(release `model-files-v1.0`)*
  y colócalos dentro de `Generador Clips\models\kokoro\`.

### 4. Validación final
```powershell
cd "..\Generador Clips"
.\.venv\Scripts\python.exe main.py --check
.\.venv\Scripts\python.exe locutor.py --check
```
