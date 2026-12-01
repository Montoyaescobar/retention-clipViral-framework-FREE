# Guía de Personalización Asistida por IA (`PERSONALIZACION.md`)

Esta guía está pensada para que **puedas transformar esta fábrica de clips a cualquier nicho o estilo visual (noticias, gaming, poemas/amor, finanzas, motivación o curiosidades) sin tocar ni entender código**, simplemente **hablando con los agentes de IA** del proyecto.

> **Cómo usar este documento:**  
> 1. Decide qué quieres cambiar en tus videos (voz, estilo de subtítulos, nicho, música, encuadre, logo, despedida o redes).  
> 2. Copia el mensaje listo de esa ficha, rellena lo que está entre corchetes `[...]` y pégaselo al agente indicado.  
> *(Las rutas entre paréntesis aparecen solo como referencia interna para que el agente sepa qué archivo o recurso ajustar por detrás).*

---

## 1. Qué es Fijo vs. Qué es Intercambiable

```text
================================================================================
                        LO QUE NUNCA CAMBIA (MOTOR FIJO)
================================================================================
  [00 Investigador] -> [01 Guionista] -> [02 Extractor] -> [03 Locutor]
         -> [04 Pre-editor Social] -> [05 Editor Final (Whisper + Remotion)]
  • El formato vertical 9:16 (1080×1920), los cortes automáticos y la
    sincronización milimétrica entre audio, subtítulos y efectos.
================================================================================

================================================================================
                  BLOQUES 100% INTERCAMBIABLES (TU ESTILO PROPIO)
================================================================================
  1. Nicho, tema y fuentes de video         (PROMPT_INVESTIGADOR.md / PROMPT_GUIONISTA.md)
  2. Estructura del guion, ganchos y tono   (PROMPT_GUIONISTA.md)
  3. Encuadre visual del video de fondo     (square 1:1 / blur 16:9 / crop 9:16)
  4. Voz, idioma, motor TTS y pausas        (PROMPT_LOCUTOR.md + Kokoro / Gemini TTS)
  5. Titular superior (Hook), stickers y callouts (PROMPT_SOCIAL_MANAGER.md + src/reactions/)
  6. Subtítulos, colores y tipografía       (PROMPT_SOCIAL_MANAGER.md + Editor de clips/fonts/)
  7. Música, energía, SFX y audio original  (src/musica/ + src/Efectos de sonido/)
  8. Logo de marca, despedida, CTA y copy   (src/logo/ + PROMPT_GUIONISTA.md + PROMPT_SOCIAL_MANAGER.md)
================================================================================
```

---

## 2. Tabla Maestra de Personalización Rápida

| Bloque | Qué cambia en el video final | Agente(s) que lo controlan |
| :--- | :--- | :--- |
| **1. Nicho y fuentes** | De qué hablan tus clips y qué canales/videos se buscan | **Investigador** (`PROMPT_INVESTIGADOR.md`) + **Guionista** (`PROMPT_GUIONISTA.md`) |
| **2. Guion, gancho y tono** | Cómo atrapa al inicio, emoción, ironía y duración | **Guionista** (`PROMPT_GUIONISTA.md`) |
| **3. Encuadre de fondo** | Cuadro `1:1` centrado, `16:9` con blur o pantalla llena `9:16` | **Extractor** (`.agents/skills/clip-generator/SKILL.md`, `.env`, `config.py`) |
| **4. Voz, motor y ritmo** | Timbre de voz, velocidad, pausas y Kokoro vs. Gemini TTS | **Locutor** (`PROMPT_LOCUTOR.md`, `locutor.py`, `src/locutor_engine.py`) |
| **5. Hook, stickers y callouts** | Título arriba, personaje de reacción y carteles emergentes | **Pre-editor Social** (`PROMPT_SOCIAL_MANAGER.md`, `src/reactions/`) |
| **6. Subtítulos y fuentes** | Letra, tamaño, color de palabra activa y mayúsculas/minúsculas | **Pre-editor Social** (`PROMPT_SOCIAL_MANAGER.md`) + **Editor Final** (`Editor de clips/.agents/skills/clip-editor/SKILL.md`) |
| **7. Música, SFX y audio base** | Canción de fondo, volumen, efectos sonoros y audio original | **Pre-editor Social** (`PROMPT_SOCIAL_MANAGER.md`, `src/musica/`, `src/Efectos de sonido/`) |
| **8. Logo, despedida, CTA y redes** | Logo flotante/final, cierre hablado, texto CTA y hashtags | **Guionista** + **Pre-editor Social** + **Editor Final** (`Editor de clips/config.py`, `remotion-editor/src/ClipComposition.tsx`) |

---

## 3. Fichas de Personalización Asistida por IA

### Bloque 1 — Nicho, Temas y Fuentes de Videos
- **Qué cambia en el clip:** el tipo de historias que llegan al arranque (en lugar de trucos o gameplays de GTA, pasa a buscar noticias, frases literarias, casos financieros, historia o curiosidades).
- **Qué agente(s) se encargan:** **Investigador** (`PROMPT_INVESTIGADOR.md`) y **Guionista** (`PROMPT_GUIONISTA.md`).
- **Qué decirle al agente para modificarlo:**
  ```text
  Quiero cambiar el nicho de mi canal. A partir de ahora dejamos [nicho anterior, ej. gaming/GTA] y nos enfocamos exclusivamente en [nuevo nicho, ej. finanzas personales / noticias de tecnología / poemas románticos].
  Actualiza mis instrucciones y criterios en `PROMPT_INVESTIGADOR.md` (y adapta los ejemplos Golden de `PROMPT_GUIONISTA.md`) para buscar únicamente videos e ideas de [nuevo nicho], con duración de [ej. 35 a 55 segundos] y un tono [ej. serio / cercano / poético / informativo].
  ```
- **Recursos que debes cambiar (solo si aplica):** ninguno; si quieres usar tus propios clips grabados en vez de YouTube, indícale al Investigador y al Extractor qué carpeta local o enlaces propios usar.

---

### Bloque 2 — Estructura del Guion, Ganchos, Curiosidad y Tono
- **Qué cambia en el clip:** la forma en que habla el narrador (callejero e irónico vs. noticiero directo, documental, poético o motivacional), los tipos de gancho inicial y la duración objetivo.
- **Qué agente(s) se encargan:** **Guionista** (`PROMPT_GUIONISTA.md`).
- **Qué decirle al agente para modificarlo:**
  ```text
  Actualiza mi prompt de guionista en `PROMPT_GUIONISTA.md` manteniendo exactamente el mismo formato JSON compatible con el Extractor y el Locutor, pero cambia:
  - Tono de escritura: pasa a un tono [ej. emotivo y pausado / periodístico directo / curioso y elegante].
  - Duración objetivo: [ej. 30 a 45 segundos] en total.
  - Estilo de ganchos y ejemplos Golden: adapta los 3 guiones Golden y las reglas de retención al estilo de [nuevo nicho].
  ```
- **Recursos que debes cambiar (solo si aplica):** ninguno.

---

### Bloque 3 — Encuadre Visual del Video Base (`square`, `blur`, `crop`)
- **Qué cambia en el clip:** cómo se recorta el video horizontal dentro de la pantalla vertical del teléfono:
  - **`square` (1:1 centrado):** cuadro limpio al centro con bordes superior e inferior difuminados (ideal para titulares arriba y subtítulos abajo).
  - **`blur` (16:9 completo):** conserva toda la imagen panorámica sin cortar los bordes laterales.
  - **`crop` (9:16 pantalla completa):** llena toda la pantalla vertical con zoom directo sin franjas borrosas (muy bueno para paisajes, caras centradas o videos estéticos de poemas/motivación).
- **Qué agente(s) se encargan:** **Extractor** (`.agents/skills/clip-generator/SKILL.md`, `.env`, `config.py`).
- **Qué decirle al agente para modificarlo:**
  ```text
  Quiero que el formato visual por defecto de todos mis nuevos videos sea `[square / blur / crop]`.
  Actualiza `DEFAULT_LAYOUT` en `.env` (y en `.env.example`, `config.py` y `.agents/skills/clip-generator/SKILL.md`), y ajusta también las posiciones de título y subtítulos en `PROMPT_SOCIAL_MANAGER.md` si hace falta para que nada tape el centro de la pantalla.
  ```
- **Recursos que debes cambiar (solo si aplica):** si usas `crop` con subtítulos más centrados, pide también al **Pre-editor Social** (`PROMPT_SOCIAL_MANAGER.md`) que suba o baje `y_px` en `overlay_style` y `subtitle_style`.

---

### Bloque 4 — Voz en Off, Motor TTS, Velocidad y Pausas
- **Qué cambia en el clip:** quién habla (voz masculina, femenina, más grave o más suave), si corre 100 % local gratis (**Kokoro-82M**) o en la nube (**Gemini TTS**), qué tan rápido lee y cuánto silencio hay entre frases.
- **Qué agente(s) se encargan:** **Locutor** (`PROMPT_LOCUTOR.md`, `locutor.py`, `src/locutor_engine.py`).
- **Qué decirle al agente para modificarlo:**
  ```text
  Quiero cambiar la configuración de voz de mis clips en `PROMPT_LOCUTOR.md` y `src/locutor_engine.py`:
  - Motor por defecto: `[kokoro / gemini]`.
  - Voz preferida: `[ej. em_alex / em_santa / ef_dora en Kokoro, o Charon / Aoede / Kore en Gemini TTS]`.
  - Velocidad de lectura (`--speed`): `[ej. 0.90 para poemas o calma / 1.0 normal / 1.12 para noticias rápidas]`.
  - Pausa entre escenas (`--pause`): `[ej. 0.20 s para ritmo rápido / 0.55 s para pausas emotivas]`.
  Aplica estos valores como predeterminados para los próximos videos.
  ```
- **Recursos que debes cambiar (solo si aplica):**
  - Si eliges **Kokoro-82M local**, asegúrate de tener `kokoro-v1.0.onnx` y `voices-v1.0.bin` dentro de `Generador Clips/models/kokoro/`.
  - Si eliges **Gemini TTS**, pon tu clave en `GEMINI_API_KEY=` dentro de `Generador Clips/.env` (no necesitas descargar pesos locales).

---

### Bloque 5 — Titular Superior (Hook), Stickers de Reacción y Callouts
- **Qué cambia en el clip:** el titular fijo de arriba, si aparece o no un sticker animado al lado (`skull_*.png` o tu propio personaje), y si el video lleva etiquetas flotantes (`callouts`) o va limpio sin carteles encima.
- **Qué agente(s) se encargan:** **Pre-editor Social** (`PROMPT_SOCIAL_MANAGER.md`) usando imágenes de `Generador Clips/src/reactions/`.
- **Qué decirle al agente para modificarlo:**
  ```text
  Ajusta las reglas visuales de `PROMPT_SOCIAL_MANAGER.md` según mi nuevo estilo:
  - Titular superior (`overlay_text`): [mantenerlo siempre visible / ocultarlo / hacerlo corto de 4 a 6 palabras con estilo serio].
  - Stickers de reacción (`reactions`): [desactivar stickers para mantener estética limpia / usar mis nuevos stickers en `src/reactions/` llamados `...`].
  - Callouts y lupas (`callouts` / `pip_zooms`): [usar máximo 0 callouts para video minimalista / mantener 1-2 callouts con tono informativo].
  ```
- **Recursos que debes cambiar (solo si aplica):** si quieres otro personaje o iconos propios (ej. íconos de micrófono, alerta o corazón), coloca tus `.png` con fondo transparente en `Generador Clips/src/reactions/` antes de darle la orden al agente.

---

### Bloque 6 — Subtítulos, Colores de Énfasis y Tipografía
- **Qué cambia en el clip:** la letra del video (`Montserrat Black` impactante vs. `Bebas Neue` condensada vs. otra fuente elegante), el tamaño, si van en mayúsculas o minúsculas, cuántas palabras salen por golpe (`1`, `2-4`, `4-6`) y qué color resalta cada palabra hablada.
- **Qué agente(s) se encargan:** **Pre-editor Social** (`PROMPT_SOCIAL_MANAGER.md`), **Editor Final** (`Editor de clips/.agents/skills/clip-editor/SKILL.md`, `Editor de clips/config.py`) y `remotion-editor/src/ClipComposition.tsx`.
- **Qué decirle al agente para modificarlo:**
  ```text
  Quiero cambiar el diseño de subtítulos y tipografía para mis próximos clips:
  - Fuente principal: `[Montserrat Black / Bebas Neue / nombre de mi nueva fuente .ttf en Editor de clips/fonts/]`.
  - Palabras por bloque: `[ej. 1 palabra grande de alto impacto / 2-4 palabras / frase de 4-5 palabras]`.
  - Color de palabra activa: `[ej. #FFE600 amarillo / #00E5FF cian / #FF4D6D rosa cálido / #FFFFFF limpio]`.
  - Posición vertical (`y_px`) y tamaño: `[ej. subirlos al centro si uso crop / mantenerlos abajo en 1560 px]`.
  Actualiza `PROMPT_SOCIAL_MANAGER.md`, `Editor de clips/config.py` y `Editor de clips/.agents/skills/clip-editor/SKILL.md` para respetar este diseño.
  ```
- **Recursos que debes cambiar (solo si aplica):** si quieres una fuente nueva (por ejemplo *Playfair Display*, *Lora* o *Poppins*), descarga el archivo `.ttf` o `.otf` y colócalo dentro de `Editor de clips/fonts/` antes de pedir el cambio.

---

### Bloque 7 — Música de Fondo, Efectos de Sonido (SFX) y Audio Original
- **Qué cambia en el clip:** la energía sonora (epic/hiphop/funk vs. piano melancólico, lo-fi o tensión informativa), qué tan fuerte suena la música, cuántos efectos de sonido usa y si se escucha el audio original del video base.
- **Qué agente(s) se encargan:** **Pre-editor Social** (`PROMPT_SOCIAL_MANAGER.md`) consultando `Generador Clips/src/musica/` y `Generador Clips/src/Efectos de sonido/catalogo_sfx.json`.
- **Qué decirle al agente para modificarlo:**
  ```text
  Reorganiza mi identidad sonora en `PROMPT_SOCIAL_MANAGER.md`:
  - Estilo musical preferido y volumen (`bgm_volume`): [ej. piano/lofi suave entre 0.08 y 0.12 / tensión de noticias en 0.05].
  - Uso de SFX (`sfx[]`): [ej. 0 a 2 efectos muy sutiles (nada de sonidos cómicos) / 8 a 12 golpes dinámicos para entretenimiento].
  - Audio del video original (`gameplay_audio_volume`): [siempre 0.0 / 0.15 si no hay voces].
  Si acabo de añadir canciones nuevas en `src/musica/` o nuevos efectos en `src/Efectos de sonido/`, genera sus fichas `.json` y regenera `catalogo_sfx.json` con mis rutas reales.
  ```
- **Recursos que debes cambiar (solo si aplica):**
  - Coloca tus nuevas canciones `.mp3` dentro de carpetas por estilo en `Generador Clips/src/musica/` (el agente puede crear las fichas `.json` de cada canción por ti).
  - Coloca nuevos efectos `.wav`/`.mp3` en `Generador Clips/src/Efectos de sonido/` y pide al agente regenerar `catalogo_sfx.json`.

---

### Bloque 8 — Logo de Marca, Despedida Hablada, CTA Final y Estrategia de Publicación
- **Qué cambia en el clip:** qué logo se ve en la esquina y al cierre del video, qué frase dice el Locutor al final, qué texto aparece en la pantalla borrosa de cierre (`cta_overlay`) y cómo se redactan captions/hashtags para Instagram y TikTok.
- **Qué agente(s) se encargan:** **Guionista** (`PROMPT_GUIONISTA.md`), **Pre-editor Social** (`PROMPT_SOCIAL_MANAGER.md`) y **Editor Final** (`Editor de clips/config.py`, `remotion-editor/src/ClipComposition.tsx`, `Editor de clips/.agents/skills/clip-editor/SKILL.md`).
- **Qué decirle al agente para modificarlo:**
  ```text
  Actualiza el cierre y la identidad de marca de toda la orquestación:
  1. En `PROMPT_GUIONISTA.md` (Fase 5 y ejemplos Golden): cambia la despedida hablada por variaciones de esta frase: "[tu despedida exacta, ej. Si estas palabras tocaron tu corazón, guárdalas para leerlas cuando lo necesites y síguenos para más versos. Hasta pronto.]".
  2. En `PROMPT_SOCIAL_MANAGER.md` (sección 5 y `cta_overlay`): adapta el estilo de `caption`, `hashtags` y los textos cortos de `cta_overlay` al público de [nuevo nicho].
  3. En `Editor de clips/config.py`: confirma si el nuevo logo en `Generador Clips/src/logo/Logo de la marca.jpg` (o `.png`) ya está detectado correctamente y ajusta su opacidad/tamaño si hace falta.
  ```
- **Recursos que debes cambiar (solo si aplica):** sube la imagen de tu logo a `Generador Clips/src/logo/` con el nombre exacto **`Logo de la marca.jpg`** (también acepta `.png`, `.jpeg` o `.webp`).

---

## 4. Perfiles Completos de Transformación Rápida ("Modo Transformación")

¿Quieres convertir toda la orquestación de un solo golpe a otro formato? Abre tu herramienta agéntica en la raíz del proyecto, asegúrate de haber subido tu logo (y si quieres, música/fuente nueva) y pégale **uno de estos 4 bloques completos**:

### Perfil 1 — Noticias Rápidas / Actualidad (estilo directo y urgente)
```text
MODO TRANSFORMACIÓN -> PERFIL: NOTICIAS RÁPIDAS / ACTUALIDAD
Adapta la orquestación completa (`PROMPT_INVESTIGADOR.md`, `PROMPT_GUIONISTA.md`, `PROMPT_LOCUTOR.md`, `PROMPT_SOCIAL_MANAGER.md`, `.env`, `config.py` y `Editor de clips/config.py`) a un canal de Noticias Rápidas e Impacto Actual:

1. Investigación y Guion: busca clips recientes de noticias, anuncios o sucesos virales (30-45 s totales). Cambia el tono del Guionista a informativo directo, urgente y claro (cero bromas gamer), manteniendo ganchos de pregunta o dato chocante y 1-2 bucles de intriga antes del dato final. Despedida Fase 5 derivada de: "Si quieres enterarte antes que nadie de lo que está pasando hoy, síguenos y dime en comentarios qué opinas de esta noticia."
2. Voz y Ritmo: usa voz firme y ágil (`--speed 1.08`, `--pause 0.25`) en Locutor.
3. Visual y Encuadre: usa layout `blur` o `square` para mostrar noticias/declaraciones sin cortar sujetos laterales; desactiva los stickers `skull` en `PROMPT_SOCIAL_MANAGER.md` (o reemplázalos por íconos sobrios si subí nuevos a `src/reactions/`), cero callouts cómicos y máximo `1` lupa PiP solo para resaltar un titular o fecha en pantalla.
4. Subtítulos, Sonido y Cierre: usa `Montserrat Black`, bloques de `2-3` palabras con resaltado en `#FFE600` o `#FF3B30` para urgencia; `gameplay_audio_volume: 0.0` si alguien habla en el video fuente; música tensa/informativa suave (`0.04`) con únicamente `whoosh` sutiles en transiciones; `cta_overlay` tipo `"Comenta tu postura abajo"` y hashtags informativos.
```

### Perfil 2 — Gaming / Highlights / Secretos (el estándar de alto impacto)
```text
MODO TRANSFORMACIÓN -> PERFIL: GAMING / HIGHLIGHTS / SECRETOS
Configura toda la orquestación (`PROMPT_INVESTIGADOR.md`, `PROMPT_GUIONISTA.md`, `PROMPT_LOCUTOR.md`, `PROMPT_SOCIAL_MANAGER.md`, `.env` y `Editor de clips/config.py`) para contenido Gaming de alto ritmo:

1. Investigación y Guion: prioriza secretos, físicas, retos, glitches y trucos con disfrute real del resultado en Fase 4 (45-60 s). Tono cómplice, ágil e irónico usando los 5 arquetipos de gancho, 2 bucles abiertos y regla anti-repetición. Despedida Fase 5 personalizada: "[escribe aquí el cierre de tu canal gamer]".
2. Voz y Ritmo: Locutor dinámico (`--speed 1.0` a `1.04`, `--pause 0.35`).
3. Visual y Encuadre: layout `square` (`1:1` centrado) con `overlay_text` superior de 7-12 palabras sin emojis + sticker `skull_*.png` en `overlay_style.reaction`; `0` a `2` callouts en primera persona con sticker pegado; lupas PiP en zona inferior (`80%-86%`) para HUD o minimapa.
4. Subtítulos, Sonido y Cierre: `Montserrat Black` abajo (`y_px: 1575`) en bloques de `2-4` palabras (`#FFE600` / `#00FF66` en dinero); `gameplay_audio_volume: 0.0` si hay voz del creador original o `0.15` si es gameplay limpio; `6` a `12` SFX dinámicos + música de `src/musica/` entre `0.04` y `0.06`; `cta_overlay` corto para comentarios o DMs.
```

### Perfil 3 — Poemas / Amor / Reflexión Emotiva (estética limpia y pausada)
```text
MODO TRANSFORMACIÓN -> PERFIL: POEMAS / AMOR / REFLEXIÓN EMOTIVA
Transforma la orquestación completa (`PROMPT_INVESTIGADOR.md`, `PROMPT_GUIONISTA.md`, `PROMPT_LOCUTOR.md`, `PROMPT_SOCIAL_MANAGER.md`, `.env`, `config.py` y `Editor de clips/config.py`) a un canal de Poemas, Amor y Reflexiones Cortas:

1. Investigación y Guion: busca clips estéticos verticales o cinematográficos sin diálogos (paisajes, lluvia, atardeceres, ciudad nocturna, café) o usa mis videos base; escribe versos o reflexiones íntimas de 30-45 s con ritmo pausado, frase inicial emotiva que conecte con una herida o sentimiento universal y remate memorable. Despedida Fase 5 suave: "Si estas palabras te recordaron a alguien especial, compárteselo en silencio y quédate cerca para el próximo verso."
2. Voz y Ritmo: configura el Locutor con voz cálida (`ef_dora` en Kokoro o voz serena de Gemini TTS), `--speed 0.88` y pausas largas (`--pause 0.65`) entre estrofas.
3. Visual y Encuadre: usa layout `crop` (9:16 pantalla completa sin bordes borrosos), desactiva `overlay_text` superior (o déjalo mínimo y sin borde agresivo), CERO stickers `skull`, CERO callouts, CERO lupas y CERO `screen_shake`, usando únicamente transiciones `fade`.
4. Subtítulos, Sonido y Cierre: si subí una fuente elegante/editorial a `Editor de clips/fonts/` úsala (si no, usa `Montserrat Black` más pequeña ~58 px), bloques de `3-5` palabras, color suave (`#FFE600` o `#FFFFFF`) sin exceso de contraste agresivo; `gameplay_audio_volume: 0.0` (o lluvia suave `0.12`); cero SFX cómicos/explosiones; música emotiva/piano/chill (`0.08–0.12`); `cta_overlay` tipo `"Envíaselo a quien pensaste al oírlo"`.
```

### Perfil 4 — Curiosidades / Historia / Datos Sorprendentes
```text
MODO TRANSFORMACIÓN -> PERFIL: CURIOSIDADES / HISTORIA / DATOS
Adapta toda la orquestación (`PROMPT_INVESTIGADOR.md`, `PROMPT_GUIONISTA.md`, `PROMPT_LOCUTOR.md`, `PROMPT_SOCIAL_MANAGER.md`, `.env` y `Editor de clips/config.py`) a un canal de Curiosidades, Misterios Históricos y Datos Fascinantes:

1. Investigación y Guion: busca material visual documental/3D/archivos históricos sin marcas invasivas (45-60 s). Usa principalmente los motores `Doble Capa (Mito vs. Realidad)` y `Caballo de Troya (Giro Final)`: abre con una pregunta contraintuitiva que rompa un mito conocido, retén la explicación 15-25 segundos con datos reales y remata con un dato final sorprendente + pregunta de debate. Despedida Fase 5: "[tu despedida de canal de curiosidades]".
2. Voz y Ritmo: voz narrativa clara e intrigante (`--speed 1.0`, `--pause 0.40`).
3. Visual y Encuadre: layout `square` o `blur` según el metraje; titular superior de curiosidad en blanco + `#00E5FF` / `#FFE600`; desactiva stickers cómicos `skull` si prefieres tono documental (o sustitúyelos en `src/reactions/`); permite `counters[]` cuando menciones años o cifras y máximo `1` lupa PiP para detalles históricos o mapas.
4. Subtítulos, Sonido y Cierre: `Montserrat Black` (`2-4` palabras por bloque) con `#00E5FF` para datos y `#FFE600` para revelaciones; `gameplay_audio_volume: 0.0`; música atmosférica de suspenso o documental (`0.05`) + `riser` y `whoosh` limpios; `cta_overlay` con pregunta corta para comentarios y hashtags de búsqueda.
```

---

## 5. Sugerencias para hacer el motor 100% configurable

Al inspeccionar el código actual del motor (sin haberlo modificado todavía), detecté **7 valores fijos en el código** que hoy obligan a editar archivos técnicos si quieres una estética muy distinta (como poemas, noticias minimalistas o logos rectangulares):

1. **Forma del logo en marca de agua y CTA final (`remotion-editor/src/ClipComposition.tsx`):**  
   Hoy tanto la marca de agua superior como el logo del CTA final fuerzan un recorte circular (`borderRadius: "50%"`, `260×260 px` en el cierre) con borde blanco fijo. Si un nicho usa un logo horizontal o cuadrado, sería ideal parametrizar `shape: "circle" | "rounded" | "none"` desde el JSON o `Editor de clips/config.py`.
2. **Mayúsculas forzadas y contorno negro grueso en el titular Hook/CTA (`remotion-editor/src/ClipComposition.tsx`):**  
   Aunque los subtítulos ya tienen `subtitleUppercase`, el bloque `StyledTokensBlock` (usado para el Hook superior y el texto del CTA final) tiene fijo `textTransform: "uppercase"`, `WebkitTextStroke: "3px #000000"` y `THICK_STROKE_SHADOW`. Para estilos suaves (poemas, bienestar, lujo) conviene poder desactivar las mayúsculas y elegir contorno fino o solo sombra suave desde `overlay_style`.
3. **Color de palabras inactivas y escala de subtítulos (`remotion-editor/src/ClipComposition.tsx`):**  
   El color de las palabras que no están sonando está fijo en `#FFFFFF` y la animación de la palabra activa escala siempre `[1.0, 1.12]`. Hacer configurables `base_color` y `active_word_scale_anim` en `subtitle_style` evitaría tocar React al cambiar de estética.
4. **Valores iniciales del Locutor (`src/locutor_engine.py` y `locutor.py`):**  
   `speed` (`1.0`), `pause_sec` (`0.25`) y el arranque inmediato en `0.0 s` están fijos por defecto en `locutor_engine.py` (sin aire inicial `lead_in_sec` ni lectura por perfil desde `.env`). Sería muy útil guardar `KOKORO_SPEED`, `LOCUTOR_PAUSE_SEC` y `LOCUTOR_LEAD_IN_SEC` en `.env` o en `plans/<guion>.json`.
5. **Posición/tamaño del logo y fuente por defecto (`Editor de clips/config.py`):**  
   `BRAND_WATERMARK_SIZE_PX = 132`, `BRAND_WATERMARK_X_PX = 965`, `BRAND_WATERMARK_Y_PX = 175`, `BRAND_WATERMARK_OPACITY = 0.78` y `DEFAULT_FONT_NAME = "Montserrat Black"` están fijos en `Editor de clips/config.py` y no pueden sobrescribirse por video desde `historia_instagram_edicion.json`.
6. **Duración acotada y color base del CTA en historias narradas (`Editor de clips/src/remotion_renderer.py`):**  
   En modo `narrative_story`, el renderizador limita automáticamente `eff_cta_duration` entre `2.0` y `4.0 s` sobre el silencio final y toma `COLOR_IMPACT` (`#FFE600`) como color base del texto CTA. Permitir color configurable y respetar duraciones mayores ayudaría a cierres más pausados.
7. **Dependencia de links de YouTube para clips de fondo (`main.py` / `config.py`):**  
   El Extractor (`main.py`) espera una URL descargable con `yt-dlp`. Agregar una opción oficial `--local-video` o `--broll-dir` permitiría que nichos como poemas, motivación o finanzas usen carpetas locales de clips estéticos sin pasar por YouTube.

**¿Quieres que implementemos algunas o todas estas mejoras en el motor para que todo quede configurable directo desde tus prompts y `.env`?**
