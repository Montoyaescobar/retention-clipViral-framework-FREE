# Generador de Clips Narrados (Investigador + Guionista + Extractor + Locutor + Pre-editor + Remotion)

Extrae y ensambla historias verticales de alta retención para **Instagram Reels** y **TikTok** (`1080x1920`, encuadre `square` con gameplay `1:1` centrado + fondo difuminado) siguiendo la estructura narrativa en **5 fases** (*Gancho de Misterio → Inicio → Nudo → Desenlace disfrutando la recompensa → Despedida personalizada*), con locución en español (**Kokoro-82M** local / Gemini TTS), música estratégica, SFX y renderizado en **Remotion**.

## Flujo completo (Pasos 0 al 5)

0. **Investigador / Scout de Contenido (`Gemini 4 Hydrogen` — [`PROMPT_INVESTIGADOR.md`](./PROMPT_INVESTIGADOR.md)):**
   - Busca en internet y YouTube videos reales e ideas de alto potencial que cumplan nuestras 5 fases (con recompensa disfrutable en acción para la Fase 4).
   - Te entrega 3 a 5 opciones con link verificado y el mensaje listo para copiarle al Guionista.
1. **Guionista y Director de Escenas (`Gemini 4 Argon` — [`PROMPT_GUIONISTA.md`](./PROMPT_GUIONISTA.md)):**
   - Pásale el link de YouTube (con o sin tu idea previa).
   - Te propone **3 Ganchos Narrativos** (`[Misterio]`, `[Desafío/Imposible]`, `[Curiosidad]`), la tabla de guion en 5 fases y la etiqueta `story_mood`.
   - Eliges tu gancho favorito y te entrega el JSON de producción (guárdalo en `plans/<nombre>_guion.json`).
2. **Extractor (`main.py`):**
   - Descarga únicamente los tramos exactos de cada escena, genera los `.mp4` HD (`instagram/`), sus copias ultraligeras (`proxies/`) y `metadata.json` (con `channel_name` automático):
   ```powershell
   .\.venv\Scripts\python.exe main.py --from-plan plans/mi_guion.json --platforms instagram --layout square
   ```
3. **Locutor (`locutor.py` — [`PROMPT_LOCUTOR.md`](./PROMPT_LOCUTOR.md)):**
   - Genera un `.wav` por cada fase + `locucion_completa.wav` + `locucion.json` (con duraciones reales exactas) dentro de `output/<video>/locucion/`:
   ```powershell
   .\.venv\Scripts\python.exe locutor.py --plan plans/mi_guion.json --output-dir "output/<video>"
   ```
   *(Voces en español en Kokoro: `em_alex` por defecto, `em_santa`, `ef_dora`. También soporta `--engine gemini` si quieres comparar).*
4. **Pre-editor Social (`Gemini 4 Hydrogen` — [`PROMPT_SOCIAL_MANAGER.md`](./PROMPT_SOCIAL_MANAGER.md)):**
   - Lee el guion + `locucion.json` + `metadata.json` + `proxies/` y genera `edicion/historia_instagram_edicion.json` (sincronizado con la voz, música de `src/musica/`, SFX de `src/Efectos de sonido/`, PiP, callouts y reacciones `skull_*.png`) + los copies en `publicaciones/`.
5. **Editor Final (`Remotion` en `remotion-editor/`):**
   - Ensambla `scenes[]` sobre `voiceover_track`, genera subtítulos desde la locución, aplica efectos/música/SFX, watermark, créditos (`channel_name`) y el logo circular de tu marca con texto CTA al cierre.

## Verificación del entorno

```powershell
.\.venv\Scripts\python.exe main.py --check
.\.venv\Scripts\python.exe locutor.py --check
```

## Opciones útiles del Extractor (`main.py`)
- `--layout square` *(por defecto)*: Gameplay `1:1` (`1080x1080`) centrado dentro del lienzo `1080x1920` + fondo difuminado arriba y abajo (`420 px` por banda).
- `--layout blur`: Gameplay `16:9` completo centrado + fondo difuminado `9:16`.
- `--layout crop`: Zoom vertical `9:16` a pantalla completa.
- `--min-score 6`: Cambia el puntaje mínimo del JSON (por defecto `7`; el Guionista envía `10`).
- `--url "<URL>"`: Opcional si tu JSON no trajo el campo `"source"`.
