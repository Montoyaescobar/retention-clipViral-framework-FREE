# Reglas Obligatorias de Retención, Gancho de Duda y Respiración de Locución

Estas reglas aplican siempre al crear guiones (`PROMPT_GUIONISTA.md`), generar locuciones (`PROMPT_LOCUTOR.md` / `locutor.py`) y diseñar la edición (`PROMPT_SOCIAL_MANAGER.md`):

1. **Impacto en `0:00` + Aire inicial de voz (`0.20–0.25 s`):**
   - En `fase_1_premisa`, selecciona siempre el corte directo al plano más impactante o expresivo desde el primer segundo (ej. zoom a la cara de pánico o el frame exacto de choque en `0:00–0:01`).
   - En la edición y locución, deja `0.20–0.25 s` de aire antes de la primera palabra hablada, golpeando en `0:00` con un SFX fuerte (`BOOM`, `WHOOSH`, impacto u ola) para frenar el scroll antes de que empiece la voz.

2. **Gancho de Duda Real (PROHIBIDO el gancho narrativamente descriptivo):**
   - En `fase_1_premisa`, está **PROHIBIDO** describir literalmente lo que el espectador ya está viendo en pantalla.
   - La frase de audio del gancho debe plantear una **duda magnética, contradicción, anomalía o sospecha** que obligue al cerebro a quedarse para entender el porqué.

3. **Contraste entre Hook Visual (`overlay_text`) y Audio:**
   - El texto superior en pantalla (`overlay_text`) **NUNCA** debe repetir la misma frase del audio de `fase_1_premisa`. Debe funcionar como contrapunto visual que refuerce la duda o el contraste.

4. **Respiración humana entre fases y giros (`pause_sec: 0.40–0.55 s`):**
   - Usa una pausa `pause_sec` de **`0.40` a `0.55` segundos** en `locucion.json` entre fases y justo después de los bucles abiertos (antes de giros como *"Hasta que..."*, *"Pero..."*, *"Aunque..."* o antes del cierre *"Si quieres aprender..."*) para que la narración respire y suene 100 % humana.
